"""공공데이터포털(기업마당 · K-Startup) 지원사업 공고 API 수집기."""

from __future__ import annotations

import html
import json
import logging
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from src.collectors import USER_AGENT, encode_service_key
from src.grants.model import GrantItem
from src.grants.tagging import parse_date_range, tag_grant_item
from src.harness import call_with_exponential_backoff

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))

TIMEOUT_SECONDS = 20
PAGE_SIZE = 100
MAX_PAGES = 10
REQUEST_DELAY_SEC = 0.3

BIZINFO_ENDPOINT = "https://apis.data.go.kr/1421000/bizinfo/pblancBsnsService"
KSTARTUP_ENDPOINT = (
    "https://apis.data.go.kr/B552735/kisedKstartupService02/getAnnouncementInformation02"
)


class GrantsSourceError(RuntimeError):
    """공공 지원사업 API 호출 실패 정보 (인증키 미포함)."""

    def __init__(self, source: str, http_code: int | None, message: str) -> None:
        super().__init__(message)
        self.source = source
        self.http_code = http_code
        self.message = message


def _clean_text(raw: Any) -> str:
    if raw is None:
        return ""
    unescaped = html.unescape(str(raw))
    no_tags = re.sub(r"<[^>]+>", " ", unescaped)
    return re.sub(r"\s+", " ", no_tags).strip()


def _redact_secret(text: str) -> str:
    """에러 메시지·로그에서 serviceKey/crtfcKey 등 인증키 노출을 차단합니다."""
    text = re.sub(r"(serviceKey|crtfcKey)=[^&\s]+", r"\1=[REDACTED]", text, flags=re.IGNORECASE)
    return text


def _ssl_context() -> ssl.SSLContext:
    cafile = "/etc/ssl/cert.pem"
    if Path(cafile).exists():
        return ssl.create_default_context(cafile=cafile)
    return ssl.create_default_context()


def _fetch_url_text(source: str, url: str) -> str:
    def _do_get() -> str:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS, context=_ssl_context()) as resp:
            raw_bytes = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            return raw_bytes.decode(charset, errors="replace")

    try:
        return call_with_exponential_backoff(
            _do_get,
            max_attempts=2,
            base_delay_sec=2.0,
            operation_name=f"grants:{source}",
        )
    except urllib.error.HTTPError as exc:
        raise GrantsSourceError(
            source=source,
            http_code=exc.code,
            message=_redact_secret(f"{source} HTTP {exc.code}"),
        ) from None
    except Exception as exc:
        raise GrantsSourceError(
            source=source,
            http_code=None,
            message=_redact_secret(f"{source} network error: {type(exc).__name__}"),
        ) from None


def _extract_json_rows(data: Any) -> tuple[list[dict[str, Any]], int | None]:
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)], len(data)
    if not isinstance(data, dict):
        return [], None

    # K-Startup / data.go.kr v2 스타일: {"data": [...], "matchCount": N, "totalCount": N}
    if isinstance(data.get("data"), list):
        total = data.get("matchCount") or data.get("totalCount")
        return [r for r in data["data"] if isinstance(r, dict)], (int(total) if total else None)

    # 기업마당 스타일: {"jsonArray": [...]}
    if isinstance(data.get("jsonArray"), list):
        rows = [r for r in data["jsonArray"] if isinstance(r, dict)]
        return rows, len(rows)

    # 표준 공공데이터포털 스타일: {"response": {"body": {"items": {"item": [...] or [...]}}}}
    body = data.get("response", {}).get("body", {})
    if isinstance(body, dict):
        total_raw = body.get("totalCount")
        total_cnt = int(total_raw) if str(total_raw or "").isdigit() else None
        items = body.get("items")
        if isinstance(items, list):
            return [r for r in items if isinstance(r, dict)], total_cnt
        if isinstance(items, dict):
            raw_list = items.get("item", [])
            if isinstance(raw_list, dict):
                return [raw_list], total_cnt
            if isinstance(raw_list, list):
                return [r for r in raw_list if isinstance(r, dict)], total_cnt
    return [], None


def parse_bizinfo_payload(payload: str, fetched_at: str) -> tuple[list[GrantItem], int | None]:
    """기업마당(15157820) JSON 또는 XML 응답을 GrantItem 리스트로 파싱합니다."""
    stripped = payload.lstrip()
    if not stripped:
        return [], 0

    rows: list[dict[str, Any]] = []
    total_count: int | None = None

    if stripped.startswith("{") or stripped.startswith("["):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise GrantsSourceError("bizinfo", None, f"bizinfo JSON parse error: {exc}") from None
        if isinstance(data, dict):
            header = data.get("response", {}).get("header", {})
            code = str(header.get("resultCode", ""))
            if code and code not in ("00", "000", "INFO-000", ""):
                raise GrantsSourceError("bizinfo", None, f"bizinfo API resultCode={code}")
        rows, total_count = _extract_json_rows(data)
    else:
        try:
            root = ET.fromstring(stripped)
        except ET.ParseError as exc:
            raise GrantsSourceError("bizinfo", None, f"bizinfo XML parse error: {exc}") from None
        total_el = root.find(".//totalCount")
        if total_el is not None and (total_el.text or "").strip().isdigit():
            total_count = int((total_el.text or "").strip())
        for el in root.findall(".//item"):
            rows.append({child.tag: (child.text or "") for child in el})

    items: list[GrantItem] = []
    for row in rows:
        origin_id = _clean_text(row.get("pblancId") or row.get("seq") or row.get("id"))
        title = _clean_text(row.get("pblancNm") or row.get("title"))
        if not origin_id or not title:
            continue
        url = _clean_text(row.get("pblancUrl") or row.get("bizRceptUrl") or row.get("link"))
        ministry = _clean_text(row.get("jrsdInsttNm") or row.get("소관명"))
        executor = _clean_text(row.get("excInsttNm") or row.get("excInstt") or row.get("수행기관명"))
        agency = executor or ministry or "중소벤처기업부"
        field_raw = _clean_text(row.get("pldirSportRealmLclasCodeNm") or row.get("lclasNm") or row.get("lclas"))
        period_raw = _clean_text(row.get("reqstBeginEndDe") or row.get("reqstPrd"))
        target_raw = _clean_text(row.get("trgetNm") or row.get("trgt"))
        hashtags = _clean_text(row.get("hashTags") or row.get("hashtags"))
        summary = _clean_text(row.get("bsnsSumryCn"))

        start_date, end_date = parse_date_range(period_raw=period_raw)
        regions, industries, targets = tag_grant_item(
            title=title,
            hashtags=hashtags,
            ministry_or_agency=ministry,
            executor=executor,
            field_raw=field_raw,
            target_raw=target_raw,
            summary=summary,
        )
        items.append(
            GrantItem(
                grant_id=f"bizinfo:{origin_id}",
                source="bizinfo",
                title=title,
                agency=agency,
                regions=regions,
                industries=industries,
                targets=targets,
                start_date=start_date,
                end_date=end_date,
                url=url,
                fetched_at=fetched_at,
            )
        )
    return items, total_count


def parse_kstartup_payload(payload: str, fetched_at: str) -> tuple[list[GrantItem], int | None]:
    """K-Startup(15125364) JSON 응답을 GrantItem 리스트로 파싱합니다."""
    stripped = payload.lstrip()
    if not stripped:
        return [], 0
    try:
        data = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise GrantsSourceError("kstartup", None, f"kstartup JSON parse error: {exc}") from None

    if isinstance(data, dict):
        header = data.get("response", {}).get("header", {})
        code = str(header.get("resultCode", ""))
        if code and code not in ("00", "000", "INFO-000", ""):
            raise GrantsSourceError("kstartup", None, f"kstartup API resultCode={code}")

    rows, total_count = _extract_json_rows(data)
    items: list[GrantItem] = []
    for row in rows:
        # rcrt_prgs_yn=Y 파라미터가 서버에서 느슨할 수 있으므로 코드에서 재필터링
        rcrt_flag = _clean_text(row.get("rcrt_prgs_yn") or row.get("rcrtPrgsYn")).upper()
        if rcrt_flag == "N":
            continue

        origin_id = _clean_text(row.get("pbanc_sn") or row.get("pbancSn") or row.get("id"))
        title = _clean_text(row.get("biz_pbanc_nm") or row.get("pbancNm") or row.get("title"))
        if not origin_id or not title:
            continue

        url = _clean_text(row.get("detl_pg_url") or row.get("biz_gdnc_url") or row.get("url"))
        supt_regin = _clean_text(row.get("supt_regin") or row.get("suptRegin"))
        aply_trgt = _clean_text(
            " ".join(
                x
                for x in (
                    _clean_text(row.get("aply_trgt") or row.get("aplyTrgt")),
                    _clean_text(row.get("biz_enyy")),
                    _clean_text(row.get("aply_trgt_ctnt")),
                )
                if x
            )
        )
        sprv_inst = _clean_text(row.get("sprv_inst") or row.get("mngInst"))
        exc_inst = _clean_text(row.get("pbanc_ntrp_nm") or row.get("excInst"))
        agency = exc_inst or sprv_inst or "창업진흥원"
        field_raw = _clean_text(row.get("supt_biz_clsfc") or row.get("biz_category_cd"))
        summary = _clean_text(row.get("pbanc_ctnt"))

        start_raw = _clean_text(row.get("pbanc_rcpt_bgng_dt") or row.get("reqstBeginDt"))
        end_raw = _clean_text(row.get("pbanc_rcpt_end_dt") or row.get("reqstEndDt"))
        start_date, end_date = parse_date_range(start_raw=start_raw, end_raw=end_raw)

        regions, industries, targets = tag_grant_item(
            title=title,
            ministry_or_agency=sprv_inst,
            executor=exc_inst,
            supt_regin=supt_regin,
            field_raw=field_raw,
            target_raw=aply_trgt,
            summary=summary,
        )
        items.append(
            GrantItem(
                grant_id=f"kstartup:{origin_id}",
                source="kstartup",
                title=title,
                agency=agency,
                regions=regions,
                industries=industries,
                targets=targets,
                start_date=start_date,
                end_date=end_date,
                url=url,
                fetched_at=fetched_at,
            )
        )
    return items, total_count


def fetch_bizinfo_grants(api_key: str, fetched_at: str | None = None) -> list[GrantItem]:
    """기업마당 지원사업 공고를 최대 10페이지(페이지당 100건)까지 수집합니다."""
    ts = fetched_at or datetime.now(KST).isoformat(timespec="seconds")
    encoded_key = encode_service_key(api_key)
    collected: list[GrantItem] = []

    for page_no in range(1, MAX_PAGES + 1):
        query = urllib.parse.urlencode(
            {"pageNo": page_no, "numOfRows": PAGE_SIZE, "dataType": "json"}
        )
        url = f"{BIZINFO_ENDPOINT}?serviceKey={encoded_key}&{query}"
        payload = _fetch_url_text("bizinfo", url)
        page_items, total_count = parse_bizinfo_payload(payload, ts)
        if not page_items:
            break
        collected.extend(page_items)
        if len(page_items) < PAGE_SIZE:
            break
        if total_count is not None and page_no * PAGE_SIZE >= total_count:
            break
        if page_no < MAX_PAGES:
            time.sleep(REQUEST_DELAY_SEC)
    return collected


def fetch_kstartup_grants(api_key: str, fetched_at: str | None = None) -> list[GrantItem]:
    """K-Startup 지원사업 공고를 최대 10페이지(페이지당 100건)까지 수집합니다."""
    ts = fetched_at or datetime.now(KST).isoformat(timespec="seconds")
    encoded_key = encode_service_key(api_key)
    collected: list[GrantItem] = []

    for page_no in range(1, MAX_PAGES + 1):
        query = urllib.parse.urlencode(
            {
                "page": page_no,
                "perPage": PAGE_SIZE,
                "returnType": "json",
                "cond[rcrt_prgs_yn::EQ]": "Y",
            }
        )
        url = f"{KSTARTUP_ENDPOINT}?serviceKey={encoded_key}&{query}"
        payload = _fetch_url_text("kstartup", url)
        page_items, total_count = parse_kstartup_payload(payload, ts)
        if not page_items:
            break
        collected.extend(page_items)
        if len(page_items) < PAGE_SIZE:
            break
        if total_count is not None and page_no * PAGE_SIZE >= total_count:
            break
        if page_no < MAX_PAGES:
            time.sleep(REQUEST_DELAY_SEC)
    return collected
