"""맞춤 지원사업 공고 데이터 모델."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class GrantItem:
    """공공데이터포털(기업마당 · K-Startup) 지원사업 공고 정규화 모델."""

    grant_id: str  # "{source}:{origin_id}"
    source: str  # "bizinfo" | "kstartup"
    title: str
    agency: str
    regions: list[str]
    industries: list[str]
    targets: list[str]
    start_date: str
    end_date: str | None
    url: str
    fetched_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GrantItem:
        raw_end = data.get("end_date")
        end_date = str(raw_end).strip() if raw_end else None
        if end_date == "":
            end_date = None
        return cls(
            grant_id=str(data.get("grant_id", "")),
            source=str(data.get("source", "")),
            title=str(data.get("title", "")),
            agency=str(data.get("agency", "")),
            regions=[str(x) for x in data.get("regions", [])] or ["전국"],
            industries=[str(x) for x in data.get("industries", [])] or ["업종 무관"],
            targets=[str(x) for x in data.get("targets", [])] or ["기타"],
            start_date=str(data.get("start_date", "")),
            end_date=end_date,
            url=str(data.get("url", "")),
            fetched_at=str(data.get("fetched_at", "")),
        )
