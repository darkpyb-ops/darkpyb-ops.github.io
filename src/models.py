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


@dataclass
class BriefingCard:
    """AI 요약 및 숫자 검증을 거친 개별 정책·세금·혜택 브리핑 카드."""

    source_item_id: str
    category: str  # "세금·절세" | "지원금·혜택" | "법규·제도" | "금융·생활"
    target_tags: list[str]  # 예: ["직장인", "연말정산"]
    headline: str
    one_line_summary: str
    eligibility: str
    key_points: list[str]
    action_guide: str
    source_name: str
    source_url: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BriefingCard:
        return cls(
            source_item_id=str(data.get("source_item_id", "")),
            category=str(data.get("category", "지원금·혜택")),
            target_tags=[str(t) for t in data.get("target_tags", [])],
            headline=str(data.get("headline", "")),
            one_line_summary=str(data.get("one_line_summary", "")),
            eligibility=str(data.get("eligibility", "")),
            key_points=[str(p) for p in data.get("key_points", [])],
            action_guide=str(data.get("action_guide", "")),
            source_name=str(data.get("source_name", "")),
            source_url=str(data.get("source_url", "")),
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
