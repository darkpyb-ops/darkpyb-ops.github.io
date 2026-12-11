"""프로젝트 전역 설정 및 환경변수 로더."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CONTENT_POSTS_DIR = ROOT_DIR / "content" / "posts"
DATA_DIR = ROOT_DIR / "data"
SEEN_IDS_PATH = DATA_DIR / "seen_ids.json"
SEASONAL_CALENDAR_PATH = DATA_DIR / "seasonal_calendar.json"
SITE_OUTPUT_DIR = ROOT_DIR / "site"


def _load_dotenv_if_exists(env_path: Path) -> None:
    """외부 패키지(python-dotenv) 없이 로컬 .env 파일을 로드합니다."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class AppConfig:
    """실행 환경 및 사이트 메타데이터 설정."""

    site_title: str
    site_subtitle: str
    site_url: str
    site_author: str
    data_go_kr_api_key: str
    law_go_kr_oc: str
    gemini_api_key: str
    gemini_model: str
    max_items_per_issue: int = 6
    contact_email: str = ""

    @classmethod
    def from_env(cls) -> AppConfig:
        _load_dotenv_if_exists(ROOT_DIR / ".env")

        # GitHub Actions 환경에서 SITE_URL 미지정 시 저장소 정보로 기본 GitHub Pages URL 추론
        site_url = os.environ.get("SITE_URL", "").strip().rstrip("/")
        repo_slug = os.environ.get("GITHUB_REPOSITORY", "").strip()
        if not site_url and "/" in repo_slug:
            owner, repo = repo_slug.split("/", 1)
            if repo.lower() == f"{owner.lower()}.github.io":
                site_url = f"https://{owner}.github.io"
            else:
                site_url = f"https://{owner}.github.io/{repo}"
        if not site_url:
            site_url = "https://example.github.io/daily-life-briefing"

        return cls(
            site_title=os.environ.get("SITE_TITLE", "데일리 생활정책 브리핑").strip(),
            site_subtitle=os.environ.get(
                "SITE_SUBTITLE",
                "세금·정부 혜택부터 소상공인 지원, 무료강좌·교육, 국내거주 외국인·해외진출 정책까지 매일 아침 깔끔하게 요약해 드립니다.",
            ).strip(),
            site_url=site_url,
            site_author=os.environ.get("SITE_AUTHOR", "데일리 생활정책 에디터").strip(),
            data_go_kr_api_key=os.environ.get("DATA_GO_KR_API_KEY", "").strip(),
            law_go_kr_oc=os.environ.get("LAW_GO_KR_OC", "").strip(),
            gemini_api_key=os.environ.get("GEMINI_API_KEY", "").strip(),
            gemini_model=(
                os.environ.get("GEMINI_MODEL", "gemini-flash-latest").strip()
                or "gemini-flash-latest"
            ),
            contact_email=os.environ.get("CONTACT_EMAIL", "").strip(),
        )
