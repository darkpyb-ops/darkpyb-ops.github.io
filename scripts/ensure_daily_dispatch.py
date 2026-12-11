"""매일 아침 오늘자 브리핑 발행 여부를 점검하고 미발행 시 GitHub Actions를 즉시 기동하는 무인 워치독."""

from __future__ import annotations

import argparse
import json
import logging
import os
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ENV_CANDIDATES = (SCRIPT_DIR / ".env", SCRIPT_DIR.parent / ".env")
KST = timezone(timedelta(hours=9))
DEFAULT_REPO = "darkpyb-ops/darkpyb-ops.github.io"
DEFAULT_STATUS_URL = "https://thedailybriefing.co.kr/status.json"
FALLBACK_STATUS_URL = "https://darkpyb-ops.github.io/status.json"
MACOS_CERT_PEM = Path("/etc/ssl/cert.pem")


def _ssl_context() -> ssl.SSLContext:
    if MACOS_CERT_PEM.exists():
        return ssl.create_default_context(cafile=str(MACOS_CERT_PEM))
    return ssl.create_default_context()


def _load_env(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _gh_api(url: str, token: str, method: str = "GET", payload: dict | None = None) -> dict | None:
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "DailyBriefingWatchdog/1.0",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20, context=_ssl_context()) as resp:
        raw = resp.read().decode("utf-8").strip()
        return json.loads(raw) if raw else None


def _is_today_published(today_iso: str, status_url: str) -> bool:
    candidates = [status_url]
    if status_url != FALLBACK_STATUS_URL:
        candidates.append(FALLBACK_STATUS_URL)
    for url in candidates:
        try:
            req = urllib.request.Request(
                f"{url}?t={int(datetime.now().timestamp())}",
                headers={"User-Agent": "DailyBriefingWatchdog/1.0"},
            )
            with urllib.request.urlopen(req, timeout=15, context=_ssl_context()) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            latest = str(data.get("latest_issue_date") or "").strip()
            if latest >= today_iso:
                return True
        except Exception as exc:
            logging.warning("status.json 조회 실패 (%s): %s", url, exc)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="오늘자 브리핑 자동 발행 보장 워치독")
    parser.add_argument(
        "--force-trigger",
        action="store_true",
        help="status.json 확인을 건너뛰고 즉시 workflow_dispatch를 호출합니다.",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    for env_candidate in ENV_CANDIDATES:
        _load_env(env_candidate)

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    repo = os.environ.get("GITHUB_REPO", DEFAULT_REPO).strip() or DEFAULT_REPO
    if not token:
        logging.error("GITHUB_TOKEN이 .env에 설정되어 있지 않습니다.")
        return 1

    today_kst = datetime.now(KST).date().isoformat()

    if not args.force_trigger and _is_today_published(today_kst, DEFAULT_STATUS_URL):
        logging.info("오늘(%s) 브리핑이 이미 정상 발행되어 있습니다. 종료합니다.", today_kst)
        return 0

    runs_data = _gh_api(f"https://api.github.com/repos/{repo}/actions/runs?per_page=5", token)
    for run in (runs_data or {}).get("workflow_runs", []):
        if run.get("status") in ("in_progress", "queued", "waiting"):
            logging.info(
                "이미 실행 중인 워크플로우가 있습니다 (id=%s, status=%s). 중복 실행을 건너뜁니다.",
                run.get("id"),
                run.get("status"),
            )
            return 0

    wf_data = _gh_api(f"https://api.github.com/repos/{repo}/actions/workflows", token)
    active_wfs = [
        wf for wf in (wf_data or {}).get("workflows", []) if wf.get("state") == "active"
    ]
    if not active_wfs:
        logging.error("활성화된 GitHub Actions 워크플로우를 찾을 수 없습니다.")
        return 1

    target_wf = active_wfs[0]
    wf_id = target_wf["id"]
    _gh_api(
        f"https://api.github.com/repos/{repo}/actions/workflows/{wf_id}/dispatches",
        token,
        method="POST",
        payload={"ref": "main"},
    )
    logging.info(
        "오늘(%s) 브리핑 자동 발행 트리거 완료! (workflow=%s, id=%s)",
        today_kst,
        target_wf.get("path"),
        wf_id,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
