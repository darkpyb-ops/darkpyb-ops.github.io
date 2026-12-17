"""지원사업 공고 키워드 사전 기반 태깅(지역·업종·대상) 및 날짜 파서 (LLM 미사용)."""

from __future__ import annotations

import re
from datetime import date

# 17개 시·도 지역 키워드 사전 (파일 상단 상수 — 수동 편집 가능)
REGION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "서울": ("서울특별시", "서울시", "서울"),
    "부산": ("부산광역시", "부산시", "부산"),
    "대구": ("대구광역시", "대구시", "대구"),
    "인천": ("인천광역시", "인천시", "인천"),
    "광주": ("광주광역시", "광주시", "광주"),
    "대전": ("대전광역시", "대전시", "대전"),
    "울산": ("울산광역시", "울산시", "울산"),
    "세종": ("세종특별자치시", "세종시", "세종"),
    "경기": ("경기도", "경기", "수원", "성남", "고양", "용인", "화성", "부천", "안산", "평택", "시흥", "파주", "안양"),
    "강원": ("강원특별자치도", "강원도", "강원", "춘천", "원주", "강릉", "속초", "인제", "동해", "삼척"),
    "충북": ("충청북도", "충북도", "충북", "청주", "충주", "제천"),
    "충남": ("충청남도", "충남도", "충남", "천안", "아산", "서산", "당진", "논산"),
    "전북": ("전북특별자치도", "전라북도", "전북도", "전북", "전주", "익산", "군산", "정읍"),
    "전남": ("전라남도", "전남도", "전남", "목포", "여수", "순천", "나주", "광양"),
    "경북": ("경상북도", "경북도", "경북", "포항", "구미", "경주", "안동", "김천", "영주"),
    "경남": ("경상남도", "경남도", "경남", "창원", "김해", "진주", "양산", "거제", "통영"),
    "제주": ("제주특별자치도", "제주도", "제주", "서귀포"),
}

# 업종 키워드 사전 (다중 매칭 가능, 미매칭 시 "업종 무관")
INDUSTRY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "제조": ("제조", "공장", "스마트공장", "소부장", "소재·부품", "생산설비", "금형", "가공", "뿌리산업"),
    "도소매·유통": ("도소매", "소매", "도매", "유통", "이커머스", "온라인몰", "오픈마켓", "라이브커머스", "판로", "전통시장"),
    "음식·숙박": ("음식", "외식", "식당", "카페", "숙박", "호텔", "펜션", "관광", "요식"),
    "IT·소프트웨어": ("소프트웨어", "SW", "IT", "AI", "인공지능", "데이터", "클라우드", "SaaS", "앱", "플랫폼", "디지털전환", "ICT"),
    "바이오·의료": ("바이오", "의료", "헬스케어", "제약", "의료기기", "디지털헬스", "생명"),
    "콘텐츠·문화": ("콘텐츠", "문화", "게임", "웹툰", "영상", "미디어", "디자인", "출판", "음악", "공연"),
    "농림수산": ("농업", "임업", "수산", "양식", "어업", "축산", "농림", "스마트팜", "귀농", "귀어"),
    "수출·해외진출": ("수출", "해외진출", "글로벌", "무역", "해외마케팅", "바이어", "수출바우처", "해외인증"),
    "기타": ("경영", "금융", "자금", "융자", "보증", "인력", "고용", "컨설팅"),
}

# 지원 대상 키워드 사전 (다중 매칭 가능, 미매칭 시 "기타")
TARGET_KEYWORDS: dict[str, tuple[str, ...]] = {
    "소상공인": ("소상공인", "자영업", "소기업", "영세", "점포", "골목상권", "전통시장 상인"),
    "중소기업": ("중소기업", "중견기업", "벤처기업", "이노비즈", "메인비즈", "기업부설연구소"),
    "예비창업자": ("예비창업", "예비 창업", "창업 준비", "예비창업자"),
    "창업기업(7년 이내)": ("창업기업", "스타트업", "창업자", "업력 7년", "7년 이내", "3년 이내", "초기창업", "창업도약", "청년창업"),
    "기타": ("1인 창조기업", "협동조합", "사회적기업", "여성기업", "장애인기업"),
}

_DATE_TOKEN_RE = re.compile(r"(20\d{2})[-./]?(0[1-9]|1[0-2])[-./]?(0[1-9]|[12]\d|3[01])")
_ONGOING_KEYWORDS = ("상시", "연중", "수시", "예산 소진", "예산소진", "별도 안내", "공고 확인")


def _normalize_date_token(raw: str) -> str | None:
    if not raw:
        return None
    m = _DATE_TOKEN_RE.search(raw.strip())
    if not m:
        return None
    try:
        parsed = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
    return parsed.isoformat()


def parse_date_range(
    period_raw: str = "",
    start_raw: str = "",
    end_raw: str = "",
) -> tuple[str, str | None]:
    """원문 접수기간 또는 시작/종료일 문자열에서 (start_date, end_date|None)을 추출합니다."""
    start_norm = _normalize_date_token(start_raw) or ""
    end_norm = _normalize_date_token(end_raw)

    if end_norm is not None or (end_raw and any(kw in end_raw for kw in _ONGOING_KEYWORDS)):
        return start_norm, end_norm

    cleaned = (period_raw or "").strip()
    if not cleaned:
        return start_norm, None

    # 명시적 상시/예산소진 문자열이면서 종료일 파싱이 안 되는 경우 None 처리
    matches = [
        _normalize_date_token(m.group(0))
        for m in _DATE_TOKEN_RE.finditer(cleaned)
    ]
    valid_dates = [d for d in matches if d is not None]

    if len(valid_dates) >= 2:
        return (start_norm or valid_dates[0]), valid_dates[-1]
    if len(valid_dates) == 1:
        if any(kw in cleaned for kw in _ONGOING_KEYWORDS):
            return (start_norm or valid_dates[0]), None
        if "~" in cleaned or "-" in cleaned.replace(valid_dates[0], ""):
            parts = re.split(r"\s*[~～]\s*", cleaned, maxsplit=1)
            if len(parts) == 2 and _normalize_date_token(parts[0]) and not _normalize_date_token(parts[1]):
                return valid_dates[0], None
        return (start_norm or valid_dates[0]), valid_dates[0]

    return start_norm, None


def tag_regions(
    hashtags: str = "",
    ministry_or_agency: str = "",
    executor: str = "",
    supt_regin: str = "",
) -> list[str]:
    """해시태그·소관명·수행기관명·supt_regin에서 17개 시·도를 추출하고, 없으면 ['전국']을 반환합니다."""
    blob = " ".join(x for x in (hashtags, ministry_or_agency, executor, supt_regin) if x)
    found: list[str] = []
    for region_label, keywords in REGION_KEYWORDS.items():
        if any(kw in blob for kw in keywords):
            found.append(region_label)
    if not found:
        return ["전국"]
    return found


def tag_industries(title: str = "", field_raw: str = "", hashtags: str = "", summary: str = "") -> list[str]:
    """분야·해시태그·제목·요약에서 업종 태그를 결정합니다 (없으면 ['업종 무관'])."""
    blob = " ".join(x for x in (field_raw, hashtags, title, summary) if x)
    matched: list[str] = []
    for label, keywords in INDUSTRY_KEYWORDS.items():
        if label == "기타":
            continue
        if any(kw.lower() in blob.lower() for kw in keywords):
            matched.append(label)
    if not matched and any(kw in blob for kw in INDUSTRY_KEYWORDS["기타"]):
        matched.append("기타")
    return matched or ["업종 무관"]


def tag_targets(target_raw: str = "", title: str = "", hashtags: str = "") -> list[str]:
    """지원대상·제목·해시태그에서 대상 태그를 결정합니다 (없으면 ['기타'])."""
    blob = " ".join(x for x in (target_raw, title, hashtags) if x)
    matched: list[str] = []
    for label, keywords in TARGET_KEYWORDS.items():
        if label == "기타":
            continue
        if any(kw in blob for kw in keywords):
            matched.append(label)
    return matched or ["기타"]


def tag_grant_item(
    *,
    title: str = "",
    hashtags: str = "",
    ministry_or_agency: str = "",
    executor: str = "",
    supt_regin: str = "",
    field_raw: str = "",
    target_raw: str = "",
    summary: str = "",
) -> tuple[list[str], list[str], list[str]]:
    """지역, 업종, 대상 태그 튜플을 반환합니다."""
    regions = tag_regions(
        hashtags=hashtags,
        ministry_or_agency=ministry_or_agency,
        executor=executor,
        supt_regin=supt_regin,
    )
    industries = tag_industries(
        title=title,
        field_raw=field_raw,
        hashtags=hashtags,
        summary=summary,
    )
    targets = tag_targets(
        target_raw=target_raw,
        title=title,
        hashtags=hashtags,
    )
    return regions, industries, targets
