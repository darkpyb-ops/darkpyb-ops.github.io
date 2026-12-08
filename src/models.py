"""데이터 수집 및 데일리 브리핑 발행에 사용되는 데이터 모델."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class RawPolicyItem:
    """공식 API 또는 세무·법령 캘린더에서 수집한 원문 항목."""

    item_id: str
    source_type: str  # "policy_news" | "subsidy24" | "law" | "seasonal_calendar"
    source_name: str  # 예: "기획재정부", "국세청", "행정안전부 보조금24"
    title: str
    summary_raw: str
    target_raw: str = ""
    period_raw: str = ""
    url: str = ""
    published_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


CENTRAL_AGENCY_KEYWORDS = (
    "국세청",
    "기획재정부",
    "재정경제부",
    "행정안전부",
    "보건복지부",
    "고용노동부",
    "고용24",
    "국토교통부",
    "중소벤처기업부",
    "법무부",
    "하이코리아",
    "교육부",
    "케이무크",
    "K-MOOC",
    "과학기술정보통신부",
    "외교부",
    "재외동포청",
    "영사민원",
    "문화체육관광부",
    "산업통상자원부",
    "농림축산식품부",
    "환경부",
    "성평등가족부",
    "여성가족부",
    "국가보훈부",
    "금융위원회",
    "금융감독원",
    "공정거래위원회",
    "법제처",
    "국민건강보험공단",
    "국민연금공단",
    "근로복지공단",
    "한국산업인력공단",
    "월드잡",
    "소상공인시장진흥공단",
    "중소기업중앙회",
    "국가평생교육진흥원",
    "한국지능정보사회진흥원",
    "한국장학재단",
    "서민금융진흥원",
    "한국주택금융공사",
    "주택도시보증공사",
    "KOTRA",
    "대한무역투자진흥공사",
    "창업진흥원",
    "정부24",
    "홈택스",
    "위택스",
)

REGION_PREFIX_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("서울", ("서울특별시", "서울시")),
    ("경기", ("경기도", "수원시", "성남시", "고양시", "용인시", "화성시", "부천시", "남양주시", "안산시", "평택시")),
    ("인천", ("인천광역시", "인천시")),
    ("부산", ("부산광역시", "부산시")),
    ("대구", ("대구광역시", "대구시")),
    ("광주", ("광주광역시", "광주시")),
    ("대전", ("대전광역시", "대전시")),
    ("울산", ("울산광역시", "울산시")),
    ("세종", ("세종특별자치시", "세종시")),
    ("강원", ("강원특별자치도", "강원도", "춘천시", "원주시", "강릉시")),
    ("충북", ("충청북도", "충북도", "청주시", "충주시")),
    ("충남", ("충청남도", "충남도", "천안시", "아산시")),
    ("전북", ("전북특별자치도", "전라북도", "전북도", "전주시", "익산시", "군산시")),
    ("전남", ("전라남도", "전남도", "목포시", "여수시", "순천시", "나주시")),
    ("경북", ("경상북도", "경북도", "포항시", "구미시", "경주시", "안동시")),
    ("경남", ("경상남도", "경남도", "창원시", "김해시", "진주시", "양산시")),
    ("제주", ("제주특별자치도", "제주도", "제주시", "서귀포시")),
)


def infer_policy_region(source_name: str, title: str = "", target_text: str = "") -> str:
    """기관명·제목·지원대상 텍스트에서 '전국' 또는 광역 지역명(예: '서울', '경기')을 결정론적으로 판별합니다."""
    combined_target = f"{title} {target_text}"
    if any(
        kw in combined_target
        for kw in ("전 국민", "전국민", "전국 공통", "전국 소상공인", "국민 누구나", "거주 지역과 관계없이")
    ):
        return "전국"

    # 기관명이 중앙부처·전국 공공기관이면 제목이 특정 지자체 단독 사업이 아닌 한 전국 공통
    is_central = any(kw in source_name for kw in CENTRAL_AGENCY_KEYWORDS)
    if not is_central:
        for region_label, patterns in REGION_PREFIX_RULES:
            if any(p in source_name for p in patterns):
                return region_label

    # 제목이나 지원대상에 명시적 지자체 한정이 표기된 경우
    check_blob = f"{source_name} {title}" if not is_central else title
    for region_label, patterns in REGION_PREFIX_RULES:
        if any(p in check_blob for p in patterns):
            return region_label

    src_clean = source_name.strip()
    if not is_central and src_clean.endswith(("시", "군", "구", "도", "청")) and "대한민국" not in src_clean:
        first_token = src_clean.split()[0]
        return first_token[:6]

    return "전국"


@dataclass
class BriefingCard:
    """AI 요약 및 숫자 검증을 거친 개별 정책·세금·혜택 브리핑 카드."""

    source_item_id: str
    category: str
    target_tags: list[str]  # 예: ["직장인", "연말정산"]
    headline: str
    one_line_summary: str
    eligibility: str
    key_points: list[str]
    action_guide: str
    source_name: str
    source_url: str
    region: str = "전국"  # "전국" 또는 "서울", "경기", "부산" 등 지역명
    editor_comment: str = ""  # 에디터 자체 해설 (놓치기 쉬운 실전 포인트·활용 팁)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BriefingCard:
        source_name = str(data.get("source_name", ""))
        headline = str(data.get("headline", ""))
        eligibility = str(data.get("eligibility", ""))
        raw_region = str(data.get("region", "")).strip()
        region = raw_region or infer_policy_region(source_name, headline, eligibility)
        return cls(
            source_item_id=str(data.get("source_item_id", "")),
            category=str(data.get("category", "지원금·혜택")),
            target_tags=[str(t) for t in data.get("target_tags", [])],
            headline=headline,
            one_line_summary=str(data.get("one_line_summary", "")),
            eligibility=eligibility,
            key_points=[str(p) for p in data.get("key_points", [])],
            action_guide=str(data.get("action_guide", "")),
            source_name=source_name,
            source_url=str(data.get("source_url", "")),
            region=region,
            editor_comment=str(data.get("editor_comment", "")).strip(),
        )


@dataclass
class DailyIssue:
    """하루치 발행 호(Issue) 전체 데이터."""

    date: str  # YYYY-MM-DD
    issue_title: str
    opening_note: str
    cards: list[BriefingCard] = field(default_factory=list)
    generated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "date": self.date,
            "issue_title": self.issue_title,
            "opening_note": self.opening_note,
            "cards": [card.to_dict() for card in self.cards],
            "generated_at": self.generated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DailyIssue:
        return cls(
            date=str(data["date"]),
            issue_title=str(data.get("issue_title", f"{data['date']} 생활정책 브리핑")),
            opening_note=str(data.get("opening_note", "")),
            cards=[BriefingCard.from_dict(c) for c in data.get("cards", [])],
            generated_at=str(data.get("generated_at", "")),
        )
