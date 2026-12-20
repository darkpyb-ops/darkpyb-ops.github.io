"""하네스 엔지니어링(Harness Engineering) 코어 모듈.

Agent = Model + Harness 원칙에 따라 다음 계층을 제공합니다:
1. 결정론적 브리핑 계약·숫자 환각 센서 (Deterministic Briefing Sensor)
2. 정적 웹사이트 빌드·SEO 무결성 센서 (Site Integrity Gate Sensor)
3. 지수 백오프 재시도 및 실행 관측성 텔레메트리 (Retry & Observability Telemetry)
"""

from __future__ import annotations

import json
import logging
import re
import time
import urllib.error
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, TypeVar

from src.config import DATA_DIR
from src.models import RawPolicyItem, infer_policy_region

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))
HARNESS_HISTORY_PATH = DATA_DIR / "harness_history.json"
VALID_CATEGORIES = {
    "세금·절세",
    "지원금·혜택",
    "소상공인·창업",
    "무료강좌·교육",
    "국내거주 외국인",
    "해외진출·체류",
    "법규·제도",
    "금융·생활",
}

# 세금·지원금·법규에서 환각 시 치명적인 핵심 수치 단위 (퍼센트, 금액, 연령)
CRITICAL_NUMBER_PATTERN = re.compile(
    r"(\d[\d,*(?:\.\d+)?]*)\s*(%|퍼센트|만\s*원|억\s*원|천만\s*원|백만\s*원|세)"
)

# 반말 종결어미 탐지 (뉴스레터 존댓말 계약 강제)
INFORMAL_ENDING_PATTERN = re.compile(r"(?:해|야|지|거든|잖아|란다)[.!?]?\s*$")

T = TypeVar("T")


@dataclass
class SensorReport:
    """결정론적 센서의 검수 결과 객체."""

    passed: bool
    violations: list[str] = field(default_factory=list)

    def format_feedback_for_llm(self) -> str:
        """검증 실패 시 다음 재시도 프롬프트에 주입할 구조화된 에러 피드백."""
        bullet_lines = "\n".join(f"- {v}" for v in self.violations)
        return (
            "[HARNESS SENSOR VIOLATIONS - 반드시 모두 수정하세요]\n"
            f"{bullet_lines}\n\n"
            "위 위반 사항을 모두 해결하여 원문 데이터에 100% 부합하는 수정된 JSON을 반환하세요."
        )


@dataclass
class HarnessRunTelemetry:
    """단일 실행 파이프라인의 관측성(Observability) 기록."""

    run_at_kst: str
    target_date: str
    mode: str  # "gemini_verified" | "gemini_self_healed" | "degraded_fallback" | "demo" | "build_only"
    status: str  # "healthy" | "healed" | "fallback"
    candidates_count: int
    published_cards_count: int
    resolved_model: str = ""
    llm_attempts: int = 0
    prompt_tokens_saved_pct: float = 0.0
    violations_caught: list[str] = field(default_factory=list)
    site_integrity_passed: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _extract_normalized_numbers(text: str) -> set[str]:
    """원문 텍스트에서 쉼표를 제거한 모든 숫자 토큰 집합을 추출합니다."""
    cleaned = text.replace(",", "")
    return set(re.findall(r"\d+(?:\.\d+)?", cleaned))


def validate_briefing_contract(
    draft_dict: dict[str, Any],
    raw_items: list[RawPolicyItem],
    max_items: int = 6,
) -> SensorReport:
    """LLM이 생성한 브리핑 JSON을 원문과 대조하여 결정론적으로 검증합니다."""
    violations: list[str] = []

    if not isinstance(draft_dict, dict):
        return SensorReport(passed=False, violations=["응답 최상위 구조가 JSON 객체가 아닙니다."])

    issue_title = str(draft_dict.get("issue_title", "")).strip()
    opening_note = str(draft_dict.get("opening_note", "")).strip()
    cards = draft_dict.get("cards")

    if len(issue_title) < 6 or len(issue_title) > 100:
        violations.append(f"issue_title 길이 위반 ({len(issue_title)}자): 6~100자 이내여야 합니다.")

    if len(opening_note) < 10:
        violations.append("opening_note가 비어 있거나 너무 짧습니다 (최소 10자 이상 존댓말).")
    elif INFORMAL_ENDING_PATTERN.search(opening_note):
        violations.append("opening_note에 반말 어미가 감지되었습니다. 정중한 존댓말로 작성하세요.")

    if not isinstance(cards, list) or len(cards) == 0:
        violations.append("cards 배열이 비어 있습니다. 최소 1개 이상의 브리핑 카드가 필요합니다.")
        return SensorReport(passed=False, violations=violations)

    if len(cards) > max_items:
        violations.append(f"cards 개수 초과 ({len(cards)}개): 최대 {max_items}개까지만 허용됩니다.")

    lookup = {item.item_id: item for item in raw_items}
    used_ids: set[str] = set()

    for idx, card in enumerate(cards, start=1):
        prefix = f"Card #{idx}"
        if not isinstance(card, dict):
            violations.append(f"{prefix}: 카드 데이터가 객체 형식이 아닙니다.")
            continue

        src_id = str(card.get("source_item_id", "")).strip()
        if src_id not in lookup:
            violations.append(
                f"{prefix}: 존재하지 않는 source_item_id '{src_id}'입니다. "
                f"허용된 ID 목록 중 하나를 정확히 기입하세요: {list(lookup.keys())}"
            )
            continue

        if src_id in used_ids:
            violations.append(f"{prefix}: 동일한 source_item_id '{src_id}'가 중복 선택되었습니다.")
        used_ids.add(src_id)

        raw_item = lookup[src_id]
        cat = str(card.get("category", "")).strip()
        if cat not in VALID_CATEGORIES:
            violations.append(f"{prefix}: 허용되지 않은 category '{cat}' (허용값: {sorted(VALID_CATEGORIES)})")

        headline = str(card.get("headline", "")).strip()
        if len(headline) < 6 or len(headline) > 95:
            violations.append(f"{prefix}: headline 길이 위반 ({len(headline)}자, 6~95자 필요)")

        one_liner = str(card.get("one_line_summary", "")).strip()
        if len(one_liner) < 10:
            violations.append(f"{prefix}: one_line_summary가 너무 짧습니다.")
        elif INFORMAL_ENDING_PATTERN.search(one_liner):
            violations.append(f"{prefix}: one_line_summary에 반말 어미가 감지되었습니다.")

        editor_comment = str(card.get("editor_comment", "")).strip()
        if editor_comment and INFORMAL_ENDING_PATTERN.search(editor_comment):
            violations.append(f"{prefix}: editor_comment에 반말 어미가 감지되었습니다.")

        points = card.get("key_points", [])
        if not isinstance(points, list) or len(points) == 0 or len(points) > 5:
            violations.append(f"{prefix}: key_points는 1~5개 사이의 배열이어야 합니다.")

        tags = card.get("target_tags", [])
        if not isinstance(tags, list) or len(tags) == 0:
            violations.append(f"{prefix}: target_tags에 최소 1개 이상의 대상 태그가 필요합니다.")

        # 숫자 환각 정밀 센서: 원문에 없는 금액·세율·연령 숫자가 생성되었는지 검사
        raw_corpus = " ".join(
            [
                raw_item.title,
                raw_item.summary_raw,
                raw_item.target_raw,
                raw_item.period_raw,
                raw_item.published_at,
            ]
        )
        allowed_numbers = _extract_normalized_numbers(raw_corpus) | {"0", "100"}

        generated_text = " ".join(
            [
                headline,
                one_liner,
                str(card.get("eligibility", "")),
                " ".join(str(p) for p in points) if isinstance(points, list) else "",
                str(card.get("action_guide", "")),
                editor_comment,
            ]
        )
        for match in CRITICAL_NUMBER_PATTERN.finditer(generated_text):
            raw_num_token, unit = match.group(1), match.group(2)
            norm_num = raw_num_token.replace(",", "").strip()
            if norm_num and norm_num not in allowed_numbers:
                violations.append(
                    f"{prefix} ({src_id}): 원문에 존재하지 않는 수치 '{raw_num_token}{unit}'이(가) 감지되었습니다. "
                    "원문에 명시된 숫자만 사용하거나 수치 추측을 제거하세요."
                )

    return SensorReport(passed=len(violations) == 0, violations=violations)


def validate_site_integrity(site_dir: Path) -> SensorReport:
    """정적 사이트 배포 직전 필수 파일·XML 문법·SEO 소유권 메타태그 무결성을 검증합니다."""
    violations: list[str] = []
    required_files = [
        "index.html",
        "toolkit.html",
        "foreigners.html",
        "about.html",
        "privacy.html",
        "contact.html",
        "grants/grants.json",
        "grants/index.html",
        "finance/index.html",
        "feed.xml",
        "sitemap.xml",
        "robots.txt",
        "issues.json",
        "status.json",
        ".nojekyll",
        "assets/style.css",
        "assets/app.js",
        "assets/horses-logo.png",
        "assets/horses-mascot.png",
        "assets/travel-seoul.jpg",
        "assets/travel-gangwon.jpg",
        "assets/travel-ganghwa.jpg",
        "assets/travel-transit.jpg",
    ]

    for rel in required_files:
        fp = site_dir / rel
        if not fp.exists():
            violations.append(f"필수 빌드 산출물 누락: {rel}")
        elif rel != ".nojekyll" and fp.stat().st_size == 0:
            violations.append(f"빌드 산출물이 비어 있습니다 (0 bytes): {rel}")

    index_path = site_dir / "index.html"
    if index_path.exists():
        index_html = index_path.read_text(encoding="utf-8")
        if 'name="google-site-verification"' not in index_html:
            violations.append("index.html에 Google Search Console 소유권 메타태그가 누락되었습니다.")
        if 'name="naver-site-verification"' not in index_html:
            violations.append("index.html에 네이버 서치어드바이저 소유권 메타태그가 누락되었습니다.")

    for xml_name in ("feed.xml", "sitemap.xml"):
        xml_path = site_dir / xml_name
        if xml_path.exists() and xml_path.stat().st_size > 0:
            try:
                ET.fromstring(xml_path.read_text(encoding="utf-8"))
            except ET.ParseError as exc:
                violations.append(f"{xml_name} XML 문법 파싱 오류: {exc}")

    return SensorReport(passed=len(violations) == 0, violations=violations)


def call_with_exponential_backoff(
    fn: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay_sec: float = 1.5,
    operation_name: str = "API call",
) -> T:
    """일시적인 네트워크·레이트리밋(429/5xx) 오류에 대해 지수 백오프로 재시도합니다."""
    last_exc: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except urllib.error.HTTPError as exc:
            last_exc = exc
            # 400/401/403 등 영구적 클라이언트 오류는 즉시 중단 (단, 429 Too Many Requests는 재시도)
            if 400 <= exc.code < 500 and exc.code != 429:
                raise
            if attempt == max_attempts:
                break
            wait = base_delay_sec * (2 ** (attempt - 1))
            logger.warning(
                "[Harness Retry] %s HTTP %d 발생 (%d/%d회) -> %.1f초 후 재시도",
                operation_name,
                exc.code,
                attempt,
                max_attempts,
                wait,
            )
            time.sleep(wait)
        except Exception as exc:
            last_exc = exc
            if attempt == max_attempts:
                break
            wait = base_delay_sec * (2 ** (attempt - 1))
            logger.warning(
                "[Harness Retry] %s 일시 오류 (%d/%d회: %s) -> %.1f초 후 재시도",
                operation_name,
                attempt,
                max_attempts,
                exc,
                wait,
            )
            time.sleep(wait)

    assert last_exc is not None
    raise last_exc


def record_harness_telemetry(
    telemetry: HarnessRunTelemetry,
    history_path: Path = HARNESS_HISTORY_PATH,
    max_entries: int = 30,
) -> list[dict[str, Any]]:
    """최근 30회 하네스 실행 이력을 저장하고 전체 목록을 반환합니다."""
    history_path.parent.mkdir(parents=True, exist_ok=True)
    existing: list[dict[str, Any]] = []
    if history_path.exists():
        try:
            loaded = json.loads(history_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing = loaded
        except Exception:
            existing = []

    updated = (existing + [telemetry.to_dict()])[-max_entries:]
    history_path.write_text(
        json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return updated


BOILERPLATE_TAIL_PATTERN = re.compile(
    r"(?:담당\s*부서|자료\s*문의|문의처)\s*[:：].*$"
)


def compact_raw_items_for_llm(raw_items: list[RawPolicyItem]) -> tuple[str, float]:
    """RTK(Token Killer) 원칙을 런타임 프롬프트에 적용해 불필요한 공백·빈 키·담당자 연락처 노이즈·URL을 압축합니다.

    Returns:
        (압축된 JSON 문자열, 절감 비율 %)
    """
    verbose_json = json.dumps(
        [item.to_dict() for item in raw_items], ensure_ascii=False, indent=2
    )
    compact_list: list[dict[str, str]] = []
    for item in raw_items:
        summary_clean = BOILERPLATE_TAIL_PATTERN.sub("", item.summary_raw)
        summary_clean = re.sub(r"\s+", " ", summary_clean).strip()[:900]
        entry: dict[str, str] = {
            "item_id": item.item_id,
            "scope": infer_policy_region(item.source_name, item.title, item.target_raw),
            "src": item.source_name,
            "title": item.title,
            "body": summary_clean,
        }
        if item.target_raw:
            entry["target"] = re.sub(r"\s+", " ", item.target_raw).strip()[:300]
        if item.period_raw:
            entry["period"] = re.sub(r"\s+", " ", item.period_raw).strip()[:150]
        compact_list.append(entry)

    compact_json = json.dumps(
        compact_list, ensure_ascii=False, separators=(",", ":")
    )
    saved_pct = (
        round((1.0 - len(compact_json) / len(verbose_json)) * 100.0, 1)
        if verbose_json
        else 0.0
    )
    return compact_json, max(0.0, saved_pct)


def now_kst_iso() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")
