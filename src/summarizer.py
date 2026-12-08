"""Gemini REST API 기반 2단계(작성 + 숫자·팩트 검증) 브리핑 요약기."""

from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from typing import Any

from src.config import AppConfig
from src.harness import (
    call_with_exponential_backoff,
    compact_raw_items_for_llm,
    validate_briefing_contract,
)
from src.models import BriefingCard, DailyIssue, RawPolicyItem, infer_policy_region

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
                        "enum": [
                            "세금·절세",
                            "지원금·혜택",
                            "소상공인·창업",
                            "무료강좌·교육",
                            "국내거주 외국인",
                            "해외진출·체류",
                            "법규·제도",
                            "금융·생활",
                        ],
                    },
                    "target_tags": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"},
                        "description": "독자가 본인 해당 여부를 3초 만에 알 수 있는 짧은 태그 2~3개 (예: 직장인, 청년, 무료강좌, 소상공인, 국내외국인, 해외취업·수출, 투자자)",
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
                    "editor_comment": {
                        "type": "STRING",
                        "description": "독자 입장에서 놓치기 쉬운 실전 포인트·유리한 활용법·주의사항을 에디터 시각으로 1~2문장 해설 (원문에 없는 숫자 추가 절대 금지, 정중한 존댓말)",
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
                    "editor_comment",
                ],
            },
        },
    },
    "required": ["issue_title", "opening_note", "cards"],
}


_EXCLUDED_MODEL_KEYWORDS = (
    "tts",
    "image",
    "imagen",
    "veo",
    "embedding",
    "audio",
    "live",
    "robotics",
    "computer-use",
    "aqa",
    "vision",
    "learnlm",
    "thinking",
    "gemma",
    "bison",
    "gecko",
    "lyria",
)

_RETIRED_MODEL_NAMES = {
    "gemini-1.5-flash",
    "gemini-1.5-pro",
    "gemini-2.0-flash-exp",
    "gemini-2.5-flash",
    "gemini-2.5-flash-preview",
}

STATIC_FALLBACK_MODELS = (
    "gemini-flash-latest",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3-flash-preview",
    "gemini-2.0-flash",
)

_LAST_RESOLVED_MODEL: str = ""


def get_last_resolved_model() -> str:
    """직전 하네스 요약 실행에서 최종 선택·성공한 Gemini 모델 ID를 반환합니다."""
    return _LAST_RESOLVED_MODEL


def list_supported_gemini_models(api_key: str, timeout: int = 15) -> list[str]:
    """Google AI Studio v1beta ListModels 엔드포인트를 조회해 현재 키에서 실제 호출 가능한 텍스트 생성 모델 목록을 가져옵니다."""
    endpoint = "https://generativelanguage.googleapis.com/v1beta/models?pageSize=100"
    req = urllib.request.Request(
        endpoint,
        headers={"x-goog-api-key": api_key},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    supported: list[str] = []
    for entry in data.get("models", []):
        methods = entry.get("supportedGenerationMethods", [])
        if "generateContent" not in methods:
            continue
        raw_name = str(entry.get("name", "")).strip()
        mid = raw_name.removeprefix("models/")
        if not mid.startswith("gemini-") or mid in _RETIRED_MODEL_NAMES:
            continue
        lower_mid = mid.lower()
        if any(skip in lower_mid for skip in _EXCLUDED_MODEL_KEYWORDS):
            continue
        supported.append(mid)
    return supported


def rank_gemini_models(available_models: list[str], preferred_model: str) -> list[str]:
    """사용 가능한 모델 목록을 최신 Flash 우선순위로 정렬합니다 (단종되어 목록에 없는 모델은 자동 제외)."""
    clean_pref = preferred_model.strip().removeprefix("models/")
    if clean_pref in _RETIRED_MODEL_NAMES:
        clean_pref = ""
    unique_models = [m for m in dict.fromkeys(available_models) if m not in _RETIRED_MODEL_NAMES]

    def _sort_key(mid: str) -> tuple[int, int, int, str]:
        ver_match = re.match(r"^gemini-(\d+)(?:\.(\d+))?", mid)
        major = int(ver_match.group(1)) if ver_match else 0
        minor = int(ver_match.group(2)) if (ver_match and ver_match.group(2)) else 0

        if mid == clean_pref:
            tier = 0
        elif (
            "flash" in mid
            and "lite" not in mid
            and "preview" not in mid
            and "exp" not in mid
            and mid != "gemini-flash-latest"
        ):
            tier = 1
        elif mid == "gemini-flash-latest":
            tier = 2
        elif "flash" in mid and "lite" not in mid and "exp" not in mid:
            tier = 3
        elif "flash" in mid and "lite" in mid and "exp" not in mid:
            tier = 4
        elif "pro" in mid and "exp" not in mid:
            tier = 5
        else:
            tier = 6

        return (tier, -major, -minor, mid)

    unique_models.sort(key=_sort_key)
    return unique_models


def resolve_candidate_models(api_key: str, preferred_model: str) -> list[str]:
    """실시간 ListModels 조회 결과와 정적 폴백 후보를 결합해 안전한 모델 후보 리스트를 반환합니다."""
    clean_pref = preferred_model.strip().removeprefix("models/")
    # 단위 테스트용 더미 키 환경에서는 네트워크 조회 없이 즉시 반환
    if not api_key or api_key == "dummy-key":
        return [clean_pref or "gemini-flash-latest"]

    try:
        live_models = list_supported_gemini_models(api_key)
        if live_models:
            ranked = rank_gemini_models(live_models, clean_pref)
            if clean_pref and clean_pref not in live_models:
                logger.warning(
                    "[Harness Model Resolver] 요청된 모델 '%s'이(가) 현재 v1beta 지원 목록에 없어 가용 최적 모델 '%s'(으)로 자동 교체합니다.",
                    clean_pref,
                    ranked[0],
                )
            else:
                logger.info(
                    "[Harness Model Resolver] 가용 Gemini 모델 확인 완료 (1순위: %s, 후보 %d개)",
                    ranked[0],
                    len(ranked),
                )
            return ranked[:8]
    except Exception as exc:
        logger.warning(
            "[Harness Model Resolver] ListModels 사전 조회 건너뜀(%s) -> 다중 모델 폴백 체인을 사용합니다.",
            exc,
        )

    valid_pref = [clean_pref] if (clean_pref and clean_pref not in _RETIRED_MODEL_NAMES) else []
    fallback_chain = valid_pref + list(STATIC_FALLBACK_MODELS)
    return list(dict.fromkeys(fallback_chain))[:8]


def _call_gemini_json(
    api_key: str,
    model: str,
    system_instruction: str,
    user_prompt: str,
    temperature: float = 0.2,
) -> dict[str, Any]:
    """외부 SDK 의존성 없이 Gemini v1beta generateContent REST API를 호출합니다."""
    clean_model = model.strip().removeprefix("models/")
    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent"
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
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            err_detail = exc.read().decode("utf-8", errors="replace").strip()[:240]
        except Exception:
            err_detail = ""
        exc.msg = f"{exc.msg} [model={clean_model}] {err_detail}".strip()
        raise

    candidates = resp_data.get("candidates", [])
    if not candidates:
        raise RuntimeError(f"Gemini 응답에 candidates가 없습니다 ({clean_model}): {resp_data}")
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
        raw_url = matched_raw.url.strip() if (matched_raw and matched_raw.url) else ""
        source_url = (
            raw_url
            if raw_url.startswith(("https://", "http://"))
            else "https://www.korea.kr"
        )
        region = (
            infer_policy_region(
                matched_raw.source_name,
                matched_raw.title,
                matched_raw.target_raw,
            )
            if matched_raw
            else "전국"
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
                region=region,
                editor_comment=str(card_raw.get("editor_comment", "")).strip(),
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


def run_harnessed_summarizer(
    raw_items: list[RawPolicyItem],
    config: AppConfig,
    target_date: date,
    max_repair_rounds: int = 3,
) -> tuple[DailyIssue, str, int, list[str]]:
    """하네스 피드백 루프(생성 -> 결정론적 센서 검증 -> 에러 주입 자가 복구 -> 안전 폴백)를 실행합니다.

    Returns:
        (DailyIssue, mode, llm_attempts, caught_violations)
    """
    raw_json_str, saved_pct = compact_raw_items_for_llm(raw_items)
    logger.info("[RTK Compactor] 입력 프롬프트 페이로드 %.1f%% 압축 완료", saved_pct)

    writer_system = (
        "당신은 대한민국의 세금, 정부 혜택, 소상공인 정책, 무료강좌·국비교육, 국내거주 외국인 제도, 해외진출·체류 정보를 "
        "매일 아침 독자에게 알기 쉽게 정리해 주는 신뢰도 높은 뉴스레터·블로그 전문 에디터입니다.\n"
        "하네스 계약(Contract) 원칙:\n"
        "1. 문체는 정중하고 깔끔한 존댓말('~합니다', '~됩니다', '~바랍니다')로 통일합니다.\n"
        "2. 제공된 원문 JSON에 없는 금액, 세율, 연령, 날짜, 소득 기준을 절대 추측하거나 지어내지 마세요. "
        "원문에 세부 수치가 명시되지 않은 경우 '세부 기준은 원문 공고를 확인하시기 바랍니다'라고 정직하게 안내합니다.\n"
        "3. source_item_id는 반드시 제공된 원문 후보의 item_id를 중복 없이 그대로 사용해야 합니다.\n"
        f"4. 최대 {config.max_items_per_issue}건을 엄선하되, 후보 중에 (A) 일반 가계·직장인 세금·혜택·법규, "
        "(B) 국비지원·AI·자격증·창업·세무·K-MOOC·평생학습 강좌('무료강좌·교육' 카테고리, 후보에 있을 경우 매일 최소 1건 우선 선정), "
        "(C) 소상공인·자영업·창업 지원('소상공인·창업' 카테고리), "
        "(D) 한국 거주 외국인을 위한 비자·체류·생활 정책('국내거주 외국인' 카테고리) 또는 "
        "외국에 진출·취업·수출·체류하려는 한국인/기업 정보('해외진출·체류' 카테고리)가 포함되어 있다면 "
        "특정 분야에 치우치지 않도록 고르게 배분하여 선정하세요.\n"
        "5. 각 후보의 scope('전국' vs 특정 지역명)를 확인해 전 국민이 혜택을 받을 수 있는 '전국' 공통 정책·강좌를 최우선 선정하세요. "
        "특정 지자체 한정 항목은 혜택 규모가 크거나 파급력이 높을 때만 최대 1건 이내로 포함하세요.\n"
        "6. 각 카드의 editor_comment에는 단순 요약 반복이 아니라, 독자가 실제로 혜택을 챙길 때 도움이 되는 실전 체크포인트(서류·선착순 여부·중복 적용·주의사항 등)를 에디터 해설로 1~2문장 작성하세요. 단, 원문에 없는 숫자는 절대 넣지 마세요."
    )

    writer_prompt = (
        f"발행 기준일: {target_date.isoformat()}\n\n"
        f"아래 수집된 공식 정책·세금·혜택 후보 목록에서 가장 유익한 항목 최대 {config.max_items_per_issue}건을 선정하여 "
        "오늘의 브리핑을 작성해 주세요.\n\n"
        f"[원문 후보 데이터]\n{raw_json_str}"
    )

    verifier_system = (
        "당신은 세무·법령·정책 콘텐츠 하네스 팩트체커 및 자가복구(Self-Healing) 검증기입니다.\n"
        "원문 데이터와 초안, 그리고 결정론적 센서(Sensor)가 적발한 위반 목록을 대조하여 수정본 JSON을 반환하세요:\n"
        "1. 센서 위반 목록에 지적된 항목(원문에 없는 숫자, 잘못된 ID, 반말 어미, 길이 위반 등)을 100% 해결하세요.\n"
        "2. 원문에 없는 숫자(금액, 퍼센트, 나이, 기한)가 추가되었거나 원문 숫자와 다르면 즉시 원문 기준으로 바로잡으세요.\n"
        "3. 어색한 번역투나 과장된 표현을 품격 있는 존댓말 브리핑 문체로 다듬으세요."
    )

    global _LAST_RESOLVED_MODEL
    llm_attempts = 0
    all_caught_violations: list[str] = []
    candidate_models = resolve_candidate_models(config.gemini_api_key, config.gemini_model)
    active_model_idx = 0
    _LAST_RESOLVED_MODEL = candidate_models[0]

    def _call_with_model_cascade(
        system_inst: str,
        prompt_text: str,
        temp: float,
        op_label: str,
    ) -> dict[str, Any]:
        nonlocal llm_attempts, active_model_idx
        global _LAST_RESOLVED_MODEL
        last_err: Exception | None = None

        while active_model_idx < len(candidate_models):
            chosen_model = candidate_models[active_model_idx]
            _LAST_RESOLVED_MODEL = chosen_model
            llm_attempts += 1
            per_model_attempts = 1 if active_model_idx + 1 < len(candidate_models) else 2
            try:
                result = call_with_exponential_backoff(
                    lambda cm=chosen_model: _call_gemini_json(
                        api_key=config.gemini_api_key,
                        model=cm,
                        system_instruction=system_inst,
                        user_prompt=prompt_text,
                        temperature=temp,
                    ),
                    max_attempts=per_model_attempts,
                    base_delay_sec=1.5,
                    operation_name=f"{op_label} ({chosen_model})",
                )
                return result
            except urllib.error.HTTPError as exc:
                last_err = exc
                if (
                    exc.code in (400, 404, 429, 500, 502, 503, 504)
                    and active_model_idx + 1 < len(candidate_models)
                ):
                    next_model = candidate_models[active_model_idx + 1]
                    logger.warning(
                        "[Harness Model Switch] '%s' 호출 실패(HTTP %d) -> 차순위 모델 '%s'(으)로 자동 전환합니다.",
                        chosen_model,
                        exc.code,
                        next_model,
                    )
                    active_model_idx += 1
                    continue
                raise
            except (TimeoutError, urllib.error.URLError, OSError) as exc:
                last_err = exc
                if active_model_idx + 1 < len(candidate_models):
                    next_model = candidate_models[active_model_idx + 1]
                    logger.warning(
                        "[Harness Model Switch] '%s' 응답 지연/타임아웃(%s) -> 더 빠른 차순위 모델 '%s'(으)로 자동 전환합니다.",
                        chosen_model,
                        exc,
                        next_model,
                    )
                    active_model_idx += 1
                    continue
                raise

        assert last_err is not None
        raise last_err

    try:
        logger.info(
            "[Harness] Gemini 1차 브리핑 초안 작성 중 (선택 모델: %s)...",
            candidate_models[active_model_idx],
        )
        current_draft = _call_with_model_cascade(
            writer_system, writer_prompt, 0.2, "Gemini Writer Pass"
        )

        # 1차 초안에 대한 결정론적 센서 검사
        sensor_report = validate_briefing_contract(
            current_draft, raw_items, max_items=config.max_items_per_issue
        )
        if not sensor_report.passed:
            logger.warning(
                "[Harness Sensor] 1차 초안에서 계약·수치 위반 %d건 감지 -> 자가 복구 루프 진입",
                len(sensor_report.violations),
            )
            all_caught_violations.extend(sensor_report.violations)

        # 2차 팩트체크 + 결정론적 센서 통과 시까지 최대 max_repair_rounds 자가 치유 루프 수행
        for repair_round in range(1, max_repair_rounds + 1):
            sensor_feedback_block = (
                f"\n\n{sensor_report.format_feedback_for_llm()}"
                if not sensor_report.passed
                else ""
            )
            verifier_prompt = (
                f"[원문 데이터]\n{raw_json_str}\n\n"
                f"[현재 초안]\n{json.dumps(current_draft, ensure_ascii=False, separators=(',', ':'))}"
                f"{sensor_feedback_block}\n\n"
                "위 초안을 원문과 대조 검수하여 모든 계약을 충족하는 최종 확정본 JSON을 출력하세요."
            )

            logger.info(
                "[Harness] Gemini 검증·자가복구 패스 실행 중 (라운드 %d/%d, 모델: %s)...",
                repair_round,
                max_repair_rounds,
                candidate_models[active_model_idx],
            )
            current_draft = _call_with_model_cascade(
                verifier_system,
                verifier_prompt,
                0.0,
                f"Gemini Verifier Round {repair_round}",
            )

            sensor_report = validate_briefing_contract(
                current_draft, raw_items, max_items=config.max_items_per_issue
            )
            if sensor_report.passed:
                mode = "gemini_self_healed" if all_caught_violations else "gemini_verified"
                logger.info(
                    "[Harness] 결정론적 센서 모든 검증 통과! (mode=%s, attempts=%d)",
                    mode,
                    llm_attempts,
                )
                return (
                    _enforce_exact_source_metadata(current_draft, raw_items, target_date),
                    mode,
                    llm_attempts,
                    all_caught_violations,
                )

            logger.warning(
                "[Harness Sensor] 라운드 %d 후에도 위반 %d건 잔존: %s",
                repair_round,
                len(sensor_report.violations),
                sensor_report.violations,
            )
            for v in sensor_report.violations:
                if v not in all_caught_violations:
                    all_caught_violations.append(v)

        logger.error(
            "[Harness Guardrail] 최대 자가복구 횟수(%d회) 초과 -> 미검증 AI 출력을 차단하고 안전한 규칙 기반 요약기로 폴백합니다.",
            max_repair_rounds,
        )
    except Exception as exc:
        logger.error(
            "[Harness Guardrail] Gemini 파이프라인 예외 발생(%s) -> 서비스 무중단을 위해 규칙 기반 요약기로 폴백합니다.",
            exc,
        )
        all_caught_violations.append(f"LLM runtime exception fallback: {exc}")

    fallback_issue = build_issue_fallback(
        raw_items, target_date=target_date, max_items=config.max_items_per_issue
    )
    return fallback_issue, "degraded_fallback", llm_attempts, all_caught_violations


def build_issue_with_gemini(
    raw_items: list[RawPolicyItem],
    config: AppConfig,
    target_date: date,
) -> DailyIssue:
    """하네스 요약기를 호출하여 DailyIssue만 반환하는 호환 래퍼."""
    issue, _, _, _ = run_harnessed_summarizer(raw_items, config, target_date)
    return issue


def _build_default_editor_comment(category: str, region: str, source_name: str) -> str:
    """카테고리·지역에 맞는 실전 체크포인트를 존댓말로 생성합니다 (규칙 폴백·과거 호 호환용)."""
    scope_prefix = (
        "전국 거주자 공통 적용 제도이므로"
        if region == "전국"
        else f"{region} 지역 거주자·사업자 대상 사업이므로 전입·사업장 소재지 기준을 먼저 확인한 뒤"
    )
    tips_by_category = {
        "세금·절세": (
            f"{scope_prefix} 연말정산·종합소득세 신고 시 공제 누락이 없도록 영수증·납입 증명 자료를 미리 챙겨 두시는 편이 좋습니다. "
            "별도 사설 대행 서비스 없이 공식 포털에서 직접 조회·신청하시면 수수료 부담이 없습니다."
        ),
        "지원금·혜택": (
            f"{scope_prefix} 정부·지자체 바우처나 현금성 지원은 예산 소진 시 조기 마감되거나 기존 수혜 이력과 중복 제한이 걸릴 수 있습니다. "
            f"{source_name} 공고문의 신청 기한과 구비서류를 확인한 후 서둘러 접수하시기 바랍니다."
        ),
        "소상공인·창업": (
            f"{scope_prefix} 정책자금·보증·교육 지원은 사업자등록 상태와 매출 증빙 요건을 사전에 충족해야 유리합니다. "
            "공고 초기 경쟁률이 높으므로 필요 서류를 미리 파일로 준비해 두시면 접수에 큰 도움이 됩니다."
        ),
        "무료강좌·교육": (
            f"{scope_prefix} 수강료 무료·국비지원 과정이라도 수료 기준(출석률·진도율)을 채우지 못하면 향후 수강 제한이나 자비 부담이 생길 수 있습니다. "
            "본인 일정에 맞는 기수와 온라인·오프라인 병행 여부를 먼저 확인하고 신청하시기 바랍니다."
        ),
        "국내거주 외국인": (
            f"{scope_prefix} 체류자격(비자 종류)과 외국인등록증(ARC) 체류지 신고 상태에 따라 실제 수혜 여부가 달라질 수 있습니다. "
            "신청 전 영문·다국어 상담 창구 또는 공식 포털에서 본인 비자 코드 적용 여부를 꼭 교차 확인하시기 바랍니다."
        ),
        "해외진출·체류": (
            f"{scope_prefix} 해외 출국이나 현지 계약 체결 이후에는 사후 신청이 제한되는 제도가 많습니다. "
            "반드시 출국·계약 전 사전 등록 여부와 해외소득·건강보험 정지 절차를 함께 점검하시기 바랍니다."
        ),
        "법규·제도": (
            f"{scope_prefix} 시행일 이후에는 몰라서 놓친 경우에도 과태료나 기한 도과 불이익이 발생할 수 있습니다. "
            "본인 또는 가족에게 해당되는 신고 의무와 면제 기준을 원문 공고에서 한 번 더 대조해 보시기 바랍니다."
        ),
        "금융·생활": (
            f"{scope_prefix} 금리·수수료·보장 한도는 개인 신용도와 기존 가입 상품에 따라 다르게 적용될 수 있습니다. "
            "공식 금융기관 안내를 통해 기존 계약과 유리·불리 조건을 비교해 보신 뒤 진행하시기 바랍니다."
        ),
    }
    return tips_by_category.get(
        category,
        f"{scope_prefix} 공식 안내 페이지에서 세부 신청 조건과 마감 일정을 반드시 재확인하시기 바랍니다.",
    )


def build_issue_fallback(
    raw_items: list[RawPolicyItem],
    target_date: date,
    max_items: int = 6,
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
        full_blob = f"{item.title} {item.target_raw} {item.source_name} {item.summary_raw}"
        cat = category_map.get(item.source_type, "금융·생활")
        if any(k in full_blob for k in ("외국인", "비자", "체류", "하이코리아", "유학생", "다문화", "출입국")):
            cat = "국내거주 외국인"
        elif any(k in full_blob for k in ("해외취업", "해외진출", "수출바우처", "월드잡", "워킹홀리데이", "재외국민", "해외주식")):
            cat = "해외진출·체류"
        elif any(
            k in full_blob
            for k in (
                "무료강좌",
                "무료교육",
                "국비지원",
                "내일배움카드",
                "K-MOOC",
                "케이무크",
                "평생학습",
                "디지털배움터",
                "지식배움터",
                "세금교실",
                "온라인강좌",
                "K-Digital",
            )
        ):
            cat = "무료강좌·교육"
        elif any(k in full_blob for k in ("소상공인", "노란우산", "자영업", "소기업", "정책자금", "희망리턴", "간이과세")):
            cat = "소상공인·창업"
        elif any(k in item.title for k in ("바우처", "지원", "보조금", "수당", "패스")):
            cat = "지원금·혜택"
        elif any(k in item.title for k in ("세", "공제", "연말정산", "환급")):
            cat = "세금·절세"
        elif any(k in item.title for k in ("법", "시행", "신고", "임대차")):
            cat = "법규·제도"

        tags: list[str] = []
        tag_rules = (
            ("무료강좌", ("무료강좌", "무료교육", "내일배움카드", "K-MOOC", "케이무크", "평생학습", "디지털배움터", "지식배움터", "세금교실")),
            ("소상공인", ("소상공인", "자영업", "노란우산", "간이과세")),
            ("국내외국인", ("외국인", "체류", "비자", "하이코리아", "유학생")),
            ("해외진출", ("해외취업", "해외진출", "수출바우처", "월드잡", "재외국민", "해외주식")),
            ("직장인", ("직장인", "근로자", "연말정산", "재직자")),
            ("청년", ("청년",)),
            ("투자자", ("투자자", "상장주식", "배당")),
            ("신혼·출산", ("신혼", "출산")),
            ("주택·임대차", ("주택", "임대차", "전세", "월세")),
        )
        for tag_label, keywords in tag_rules:
            if any(kw in full_blob for kw in keywords):
                tags.append(tag_label)
        if not tags:
            tags.append("생활필수")

        sentences = [
            s.strip()
            for s in item.summary_raw.replace("다. ", "다.\n").splitlines()
            if s.strip()
        ]
        one_liner = sentences[0] if sentences else item.title
        bullet_points = sentences[1:4] if len(sentences) > 1 else [one_liner]

        region_label = infer_policy_region(item.source_name, item.title, item.target_raw)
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
                region=region_label,
                editor_comment=_build_default_editor_comment(cat, region_label, item.source_name),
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
