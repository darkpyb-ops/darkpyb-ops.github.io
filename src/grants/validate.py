"""맞춤 지원사업 공고 계약 검증(URL·마감일·중복 제거) 및 부분 실패 복원 오케스트레이터."""

from __future__ import annotations

import json
import logging
import re
import urllib.parse
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from src.config import DATA_DIR, ROOT_DIR, SITE_OUTPUT_DIR, AppConfig
from src.grants.model import GrantItem
from src.grants.sources import (
    GrantsSourceError,
    fetch_bizinfo_grants,
    fetch_kstartup_grants,
    parse_bizinfo_payload,
    parse_kstartup_payload,
)

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))
GRANTS_CACHE_PATH = DATA_DIR / "grants_cache.json"
DEFAULT_BIZINFO_FIXTURE = ROOT_DIR / "tests" / "fixtures" / "grants_bizinfo_sample.json"
DEFAULT_KSTARTUP_FIXTURE = ROOT_DIR / "tests" / "fixtures" / "grants_kstartup_sample.json"


def is_allowed_grant_url(url: str) -> bool:
    """https 이면서 공식 허용 도메인(bizinfo.go.kr, k-startup.go.kr, *.go.kr, *.or.kr)인지 검증합니다."""
    if not url:
        return False
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        return False
    host = (parsed.hostname or "").lower()
    if not host:
        return False
    if host == "bizinfo.go.kr" or host.endswith(".bizinfo.go.kr"):
        return True
    if host == "k-startup.go.kr" or host.endswith(".k-startup.go.kr"):
        return True
    if host.endswith(".go.kr") or host.endswith(".or.kr"):
        return True
    return False


def _normalize_title_for_dedup(title: str) -> str:
    cleaned = re.sub(r"[\s\[\]\(\)\-·.,!?\"'「」『』<>]+", "", title or "")
    return cleaned.lower()


def validate_grants_contract(
    items: list[GrantItem],
    today_kst: date | None = None,
) -> tuple[list[GrantItem], dict[str, int]]:
    """지원사업 공고의 URL·마감일·중복을 검증하고 탈락 건수를 사유별로 반환합니다."""
    ref_today = today_kst or datetime.now(KST).date()
    drop_counts = {"invalid_url": 0, "invalid_date": 0, "expired": 0, "duplicate": 0}
    seen_keys: set[tuple[str, str | None]] = set()
    valid: list[GrantItem] = []

    for item in items:
        if not item.title or not is_allowed_grant_url(item.url):
            drop_counts["invalid_url"] += 1
            continue

        if item.end_date is not None:
            try:
                end_dt = date.fromisoformat(item.end_date)
            except ValueError:
                drop_counts["invalid_date"] += 1
                continue
            if end_dt < ref_today:
                drop_counts["expired"] += 1
                continue

        dedup_key = (_normalize_title_for_dedup(item.title), item.end_date)
        if dedup_key in seen_keys:
            drop_counts["duplicate"] += 1
            continue
        seen_keys.add(dedup_key)
        valid.append(item)

    return valid, drop_counts


def _load_previous_grants(prev_grants_path: Path | None) -> tuple[list[GrantItem], str | None]:
    if not prev_grants_path or not prev_grants_path.exists():
        return [], None
    try:
        raw = json.loads(prev_grants_path.read_text(encoding="utf-8"))
        prev_items = [GrantItem.from_dict(x) for x in raw.get("items", []) if isinstance(x, dict)]
        prev_ts = str(raw.get("generated_at", "")).strip() or None
        return prev_items, prev_ts
    except Exception:
        return [], None


def collect_and_update_grants(
    config: AppConfig,
    prev_grants_path: Path | None = None,
    *,
    demo: bool = False,
    today_kst: date | None = None,
    bizinfo_fixture: Path = DEFAULT_BIZINFO_FIXTURE,
    kstartup_fixture: Path = DEFAULT_KSTARTUP_FIXTURE,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """지원사업 공고를 수집·검증하고 부분 실패 시 직전 데이터를 보존합니다."""
    now_iso = datetime.now(KST).isoformat(timespec="seconds")
    ref_today = today_kst or datetime.now(KST).date()
    effective_prev_path = prev_grants_path
    if (
        (effective_prev_path is None or not effective_prev_path.exists())
        and not demo
        and (prev_grants_path is None or prev_grants_path == SITE_OUTPUT_DIR / "grants" / "grants.json")
        and GRANTS_CACHE_PATH.exists()
    ):
        effective_prev_path = GRANTS_CACHE_PATH
    prev_items, prev_success_ts = _load_previous_grants(effective_prev_path)
    failed_records: list[dict[str, Any]] = []

    raw_items: list[GrantItem] = []

    if demo:
        if bizinfo_fixture.exists():
            b_items, _ = parse_bizinfo_payload(bizinfo_fixture.read_text(encoding="utf-8"), now_iso)
            raw_items.extend(b_items)
        if kstartup_fixture.exists():
            k_items, _ = parse_kstartup_payload(kstartup_fixture.read_text(encoding="utf-8"), now_iso)
            raw_items.extend(k_items)
        grants_last_success = now_iso
    elif not config.data_go_kr_api_key:
        logger.warning("DATA_GO_KR_API_KEY가 설정되지 않아 직전 grants.json을 유지합니다.")
        failed_records.append({"source": "all", "http_code": None, "at": now_iso})
        raw_items = list(prev_items)
        grants_last_success = prev_success_ts
    else:
        any_success = False
        for src_name, fetcher in (
            ("bizinfo", fetch_bizinfo_grants),
            ("kstartup", fetch_kstartup_grants),
        ):
            try:
                fetched = fetcher(config.data_go_kr_api_key, fetched_at=now_iso)
                raw_items.extend(fetched)
                any_success = True
            except GrantsSourceError as exc:
                logger.warning("지원사업 수집 실패(%s): %s", src_name, exc.message)
                failed_records.append(
                    {"source": src_name, "http_code": exc.http_code, "at": now_iso}
                )
                raw_items.extend([it for it in prev_items if it.source == src_name])
            except Exception as exc:
                logger.warning("지원사업 수집 예외(%s): %s", src_name, type(exc).__name__)
                failed_records.append({"source": src_name, "http_code": None, "at": now_iso})
                raw_items.extend([it for it in prev_items if it.source == src_name])

        grants_last_success = now_iso if any_success else prev_success_ts

    valid_items, drop_counts = validate_grants_contract(raw_items, today_kst=ref_today)
    counts_by_source = {
        "bizinfo": sum(1 for it in valid_items if it.source == "bizinfo"),
        "kstartup": sum(1 for it in valid_items if it.source == "kstartup"),
    }

    payload: dict[str, Any] = {
        "generated_at": now_iso,
        "counts_by_source": counts_by_source,
        "total_count": len(valid_items),
        "items": [it.to_dict() for it in valid_items],
    }
    if (
        not demo
        and valid_items
        and not failed_records
        and (prev_grants_path is None or prev_grants_path == SITE_OUTPUT_DIR / "grants" / "grants.json")
    ):
        GRANTS_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        GRANTS_CACHE_PATH.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    diagnostics: dict[str, Any] = {
        "grants_validation_dropped": drop_counts,
        "grants_source_failed": failed_records,
        "grants_last_success": grants_last_success,
        "grants_count": len(valid_items),
    }
    return payload, diagnostics
