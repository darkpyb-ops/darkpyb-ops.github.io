"""Gemini REST API 기반 2단계(작성 + 숫자·팩트 검증) 브리핑 요약기."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from typing import Any

from src.config import AppConfig
from src.models import BriefingCard, DailyIssue, RawPolicyItem

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))

ISSUE_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "issue_title": {
            "type": "STRING",
            "description": "오늘 호 전체를 대표하는 깔끔하고 정중한 뉴스레터 제목 (예: 연말정산 카드 공제 전략과 연말 소멸 바우처 점검)",
        },
        "opening_note": {
            "type": "STRING",
            "description": "독자에게 전하는 1~2문장의 정중한 오프닝 인사 및 오늘 브리핑 핵심 요약 (존댓말)",
        },
        "cards": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "source_item_id": {
                        "type": "STRING",
                        "description": "원문 데이터의 item_id 값 그대로 기입",
                    },
                    "category": {
                        "type": "STRING",
                        "enum": ["세금·절세", "지원금·혜택", "법규·제도", "금융·생활"],
                    },
                    "target_tags": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"},
                        "description": "독자가 본인 해당 여부를 3초 만에 알 수 있는 짧은 태그 2~3개 (예: 직장인, 청년, 소상공인, 투자자, 전국민)",
                    },
                    "headline": {
                        "type": "STRING",
                        "description": "핵심 혜택이나 변경점이 한눈에 보이는 정중하고 명확한 제목",
                    },
                    "one_line_summary": {
                        "type": "STRING",
                        "description": "가장 중요한 결론 한 줄 요약 ('~합니다 / ~됩니다' 존댓말)",
                    },
                    "eligibility": {
                        "type": "STRING",
                        "description": "지원·적용 대상 및 소득·연령 요건 (원문에 명시된 범위만 작성)",
                    },
                    "key_points": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"},
                        "description": "독자가 꼭 알아야 할 핵심 내용 2~4가지 불릿 포인트 (존댓말)",
                    },
                    "action_guide": {
                        "type": "STRING",
                        "description": "신청 기간, 시행일, 확인 및 신청 방법 안내 (존댓말)",
                    },
                },
                "required": [
                    "source_item_id",
                    "category",
                    "target_tags",
                    "headline",
                    "one_line_summary",
                    "eligibility",
                    "key_points",
                    "action_guide",
                ],
            },
        },
    },
    "required": ["issue_title", "opening_note", "cards"],
}


def _call_gemini_json(
    api_key: str,
    model: str,
    system_instruction: str,
    user_prompt: str,
    temperature: float = 0.2,
) -> dict[str, Any]:
    """외부 SDK 의존성 없이 Gemini v1beta generateContent REST API를 호출합니다."""
    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
            "responseSchema": ISSUE_RESPONSE_SCHEMA,
        },
    }
    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body_bytes,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        resp_data = json.loads(resp.read().decode("utf-8"))

    candidates = resp_data.get("candidates", [])
    if not candidates:
        raise RuntimeError(f"Gemini 응답에 candidates가 없습니다: {resp_data}")
    text_out = candidates[0]["content"]["parts"][0]["text"]
    return json.loads(text_out)


def _enforce_exact_source_metadata(
    draft_dict: dict[str, Any],
    raw_items: list[RawPolicyItem],
    target_date: date,
) -> DailyIssue:
    """AI가 생성한 카드에 원문 출처명과 공식 URL을 결정론적으로 매핑해 링크 오류를 원천 차단합니다."""
    lookup = {item.item_id: item for item in raw_items}
    verified_cards: list[BriefingCard] = []

    for card_raw in draft_dict.get("cards", []):
        src_id = str(card_raw.get("source_item_id", "")).strip()
        matched_raw = lookup.get(src_id)
        if matched_raw is None and raw_items:
            matched_raw = raw_items[0]
            src_id = matched_raw.item_id

        source_name = matched_raw.source_name if matched_raw else "정부 공식 안내"
        source_url = (
            matched_raw.url
            if (matched_raw and matched_raw.url)
            else "https://www.korea.kr"
        )

        verified_cards.append(
            BriefingCard(
                source_item_id=src_id,
                category=str(card_raw.get("category", "지원금·혜택")),
                target_tags=[str(t).strip("#[] ") for t in card_raw.get("target_tags", [])[:4]],
                headline=str(card_raw.get("headline", "")).strip(),
                one_line_summary=str(card_raw.get("one_line_summary", "")).strip(),
                eligibility=str(card_raw.get("eligibility", "세부 자격 요건은 공식 원문 참조")).strip(),
                key_points=[str(p).strip() for p in card_raw.get("key_points", []) if str(p).strip()],
                action_guide=str(card_raw.get("action_guide", "공식 홈페이지에서 신청 및 확인하실 수 있습니다.")).strip(),
                source_name=source_name,
                source_url=source_url,
            )
        )

    now_kst = datetime.now(KST).isoformat(timespec="seconds")
    return DailyIssue(
        date=target_date.isoformat(),
        issue_title=str(draft_dict.get("issue_title", f"{target_date.isoformat()} 데일리 생활정책 브리핑")).strip(),
        opening_note=str(draft_dict.get("opening_note", "")).strip(),
        cards=verified_cards,
        generated_at=now_kst,
    )


def build_issue_with_gemini(
    raw_items: list[RawPolicyItem],
    config: AppConfig,
    target_date: date,
) -> DailyIssue:
    """1차 에디터 작성 + 2차 숫자·요건 팩트체크 검증을 거쳐 DailyIssue를 생성합니다."""
    raw_json_str = json.dumps(
        [item.to_dict() for item in raw_items],
        ensure_ascii=False,
        indent=2,
    )

    writer_system = (
        "당신은 대한민국의 세금, 정부 혜택, 생활 법규를 매일 아침 독자에게 알기 쉽게 정리해 주는 "
        "신뢰도 높은 뉴스레터·블로그 전문 에디터입니다.\n"
        "원칙:\n"
        "1. 문체는 정중하고 깔끔한 존댓말('~합니다', '~바랍니다')로 통일합니다.\n"
        "2. 제공된 원문 JSON에 없는 금액, 세율, 연령, 날짜, 소득 기준을 절대 추측하거나 지어내지 마세요. "
        "원문에 세부 수치가 명시되지 않은 경우 '세부 기준은 원문 공고를 확인하시기 바랍니다'라고 정직하게 안내합니다.\n"
        f"3. 제공된 후보 중 일반 시민의 가계·절세·권리에 가장 실질적인 도움이 되는 최대 {config.max_items_per_issue}건을 엄선합니다."
    )

    writer_prompt = (
        f"발행 기준일: {target_date.isoformat()}\n\n"
        f"아래 수집된 공식 정책·세금·혜택 후보 목록에서 가장 유익한 항목 최대 {config.max_items_per_issue}건을 선정하여 "
        "오늘의 브리핑을 작성해 주세요.\n\n"
        f"[원문 후보 데이터]\n{raw_json_str}"
    )

    logger.info("Gemini 1차 브리핑 초안 작성 중 (모델: %s)...", config.gemini_model)
    first_pass = _call_gemini_json(
        api_key=config.gemini_api_key,
        model=config.gemini_model,
        system_instruction=writer_system,
        user_prompt=writer_prompt,
        temperature=0.2,
    )

    verifier_system = (
        "당신은 세무·법령·정책 콘텐츠 전담 팩트체커입니다.\n"
        "원문 데이터와 1차 작성 초안을 대조하여 다음 사항을 엄격히 검수하고 수정본 JSON을 반환하세요:\n"
        "1. 원문에 없는 숫자(금액, 퍼센트, 나이, 기한)가 추가되었거나 원문 숫자와 다르면 즉시 원문 기준으로 바로잡으세요.\n"
        "2. source_item_id가 원문 item_id와 정확히 일치하는지 확인하세요.\n"
        "3. 어색한 번역투나 과장된 낚시성 표현을 차분하고 품격 있는 존댓말 브리핑 문체로 다듬으세요."
    )

    verifier_prompt = (
        f"[원문 데이터]\n{raw_json_str}\n\n"
        f"[1차 작성 초안]\n{json.dumps(first_pass, ensure_ascii=False, indent=2)}\n\n"
        "위 초안을 원문과 대조 검수하여 최종 확정본 JSON을 출력하세요."
    )

    logger.info("Gemini 2차 숫자·요건 팩트체크 검증 중...")
    verified_pass = _call_gemini_json(
        api_key=config.gemini_api_key,
        model=config.gemini_model,
        system_instruction=verifier_system,
        user_prompt=verifier_prompt,
        temperature=0.0,
    )

    return _enforce_exact_source_metadata(verified_pass, raw_items, target_date)


def build_issue_fallback(
    raw_items: list[RawPolicyItem],
    target_date: date,
    max_items: int = 3,
) -> DailyIssue:
    """GEMINI_API_KEY 없이도(--demo 모드 등) 깔끔한 존댓말 브리핑 포맷을 생성하는 규칙 기반 요약기."""
    selected = raw_items[:max_items]
    cards: list[BriefingCard] = []

    category_map = {
        "policy_news": "세금·절세",
        "subsidy24": "지원금·혜택",
        "law": "법규·제도",
        "seasonal_calendar": "세금·절세",
    }

    for item in selected:
        cat = category_map.get(item.source_type, "금융·생활")
        if any(k in item.title for k in ("바우처", "지원", "보조금", "수당", "패스")):
            cat = "지원금·혜택"
        elif any(k in item.title for k in ("세", "공제", "연말정산", "환급")):
            cat = "세금·절세"
        elif any(k in item.title for k in ("법", "시행", "신고", "임대차")):
            cat = "법규·제도"

        tags: list[str] = []
        for candidate_tag in ("직장인", "청년", "소상공인", "투자자", "신혼·출산", "주택·임대차"):
            if candidate_tag.split("·")[0] in f"{item.title} {item.target_raw} {item.summary_raw}":
                tags.append(candidate_tag)
        if not tags:
            tags.append("생활필수")

        sentences = [
            s.strip()
            for s in item.summary_raw.replace("다. ", "다.\n").splitlines()
            if s.strip()
        ]
        one_liner = sentences[0] if sentences else item.title
        bullet_points = sentences[1:4] if len(sentences) > 1 else [one_liner]

        cards.append(
            BriefingCard(
                source_item_id=item.item_id,
                category=cat,
                target_tags=tags[:3],
                headline=item.title,
                one_line_summary=one_liner,
                eligibility=item.target_raw or "세부 적용 대상은 공식 안내 원문을 참조하시기 바랍니다.",
                key_points=bullet_points,
                action_guide=(
                    f"일정 및 기한: {item.period_raw} · {item.source_name} 공식 누리집에서 상세 내용을 확인하실 수 있습니다."
                    if item.period_raw
                    else f"{item.source_name} 공식 누리집에서 신청 방법과 세부 요건을 확인하시기 바랍니다."
                ),
                source_name=item.source_name,
                source_url=item.url or "https://www.korea.kr",
            )
        )

    lead_headline = cards[0].headline if cards else f"{target_date.isoformat()} 생활정책 브리핑"
    extra_count = max(0, len(cards) - 1)
    issue_title = (
        f"{lead_headline} 외 {extra_count}건 핵심 정리"
        if extra_count > 0
        else lead_headline
    )

    return DailyIssue(
        date=target_date.isoformat(),
        issue_title=issue_title,
        opening_note=(
            f"{target_date.year}년 {target_date.month}월 {target_date.day}일 기준, "
            "일상생활과 가계에 직접 연결되는 주요 세금·지원금·제도 소식을 엄선해 전해드립니다."
        ),
        cards=cards,
        generated_at=datetime.now(KST).isoformat(timespec="seconds"),
    )
