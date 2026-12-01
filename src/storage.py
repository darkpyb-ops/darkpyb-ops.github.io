"""Git 저장소 기반 상태(seen_ids.json) 및 포스트(JSON + Markdown) 저장소 관리."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.config import CONTENT_POSTS_DIR, SEEN_IDS_PATH
from src.models import DailyIssue

KST = timezone(timedelta(hours=9))
MAX_SEEN_IDS = 3000


def load_seen_ids(path: Path = SEEN_IDS_PATH) -> list[str]:
    """기발행된 원문 ID 목록을 순서대로 불러옵니다."""
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return [str(x) for x in data.get("seen_ids", [])]
    if isinstance(data, list):
        return [str(x) for x in data]
    return []


def save_seen_ids(seen_ids: list[str], path: Path = SEEN_IDS_PATH) -> None:
    """중복을 제거한 최신 seen_ids 목록을 저장합니다 (최대 3,000건 유지)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    deduped = list(dict.fromkeys(seen_ids))[-MAX_SEEN_IDS:]
    payload = {
        "updated_at": datetime.now(KST).isoformat(timespec="seconds"),
        "seen_ids": deduped,
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def render_issue_markdown(issue: DailyIssue) -> str:
    """GitHub 저장소에서도 바로 깔끔하게 읽히는 Markdown 아카이브 본문을 생성합니다."""
    lines: list[str] = [
        f"# [{issue.date}] {issue.issue_title}",
        "",
        f"> {issue.opening_note}",
        "",
        "---",
        "",
    ]
    for idx, card in enumerate(issue.cards, start=1):
        tags_str = " ".join(f"`#{tag}`" for tag in card.target_tags)
        region_label = "전국 공통" if card.region == "전국" else f"{card.region} 지역"
        lines.extend(
            [
                f"## {idx}. [{region_label} · {card.category}] {card.headline}",
                "",
                f"- **적용 지역**: {region_label}",
                f"- **대상 태그**: {tags_str}",
                f"- **한 줄 요약**: {card.one_line_summary}",
                f"- **적용·지원 대상**: {card.eligibility}",
                "- **핵심 내용**:",
            ]
        )
        for pt in card.key_points:
            lines.append(f"  - {pt}")
        lines.extend(
            [
                f"- **확인 및 신청 안내**: {card.action_guide}",
                f"- **공식 출처**: [{card.source_name} 원문 바로가기]({card.source_url})",
                "",
                "---",
                "",
            ]
        )

    lines.append(
        "*본 브리핑은 정부 공식 Open API 및 발표 자료를 바탕으로 자동 요약되었으며, "
        "세부 자격 요건과 신청 기준은 반드시 공식 출처 원문에서 최종 확인하시기 바랍니다.*"
    )
    return "\n".join(lines) + "\n"


def save_issue(issue: DailyIssue, posts_dir: Path = CONTENT_POSTS_DIR) -> tuple[Path, Path]:
    """발행 호를 JSON과 Markdown 두 가지 포맷으로 저장소에 기록합니다."""
    posts_dir.mkdir(parents=True, exist_ok=True)
    json_path = posts_dir / f"{issue.date}.json"
    md_path = posts_dir / f"{issue.date}.md"

    json_path.write_text(
        json.dumps(issue.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_issue_markdown(issue), encoding="utf-8")
    return json_path, md_path


def load_all_issues(posts_dir: Path = CONTENT_POSTS_DIR) -> list[DailyIssue]:
    """저장된 모든 발행 호를 최신 날짜순으로 로드합니다."""
    if not posts_dir.exists():
        return []
    issues: list[DailyIssue] = []
    for json_file in sorted(posts_dir.glob("*.json"), reverse=True):
        try:
            raw = json.loads(json_file.read_text(encoding="utf-8"))
            issues.append(DailyIssue.from_dict(raw))
        except Exception:
            continue
    issues.sort(key=lambda x: x.date, reverse=True)
    return issues
