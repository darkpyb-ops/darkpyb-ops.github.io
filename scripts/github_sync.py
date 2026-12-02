"""로컬 수정 파일들을 GitHub REST API(Git Trees)로 단일 커밋 푸시하는 무의존성 동기화 도구."""

from __future__ import annotations

import argparse
import base64
import json
import logging
import os
import ssl
import sys
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"
MACOS_CERT_PEM = Path("/etc/ssl/cert.pem")
DEFAULT_REPO = "darkpyb-ops/darkpyb-ops.github.io"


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


def _api(url: str, token: str, method: str = "GET", payload: dict | None = None) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "DailyBriefingSync/1.0",
    }
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30, context=_ssl_context()) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="지정한 로컬 파일들을 GitHub main 브랜치에 단일 커밋으로 반영합니다.")
    parser.add_argument("-m", "--message", required=True, help="커밋 메시지")
    parser.add_argument("files", nargs="+", help="업로드할 상대 경로 목록")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    _load_env(ENV_PATH)
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    repo = os.environ.get("GITHUB_REPO", DEFAULT_REPO).strip() or DEFAULT_REPO
    if not token:
        logging.error("GITHUB_TOKEN이 .env에 없습니다.")
        return 1

    base_api = f"https://api.github.com/repos/{repo}"
    ref_info = _api(f"{base_api}/git/ref/heads/main", token)
    latest_commit_sha = ref_info["object"]["sha"]
    commit_info = _api(f"{base_api}/git/commits/{latest_commit_sha}", token)
    base_tree_sha = commit_info["tree"]["sha"]

    tree_entries = []
    for rel_str in args.files:
        rel_clean = rel_str.strip().removeprefix("./")
        local_path = ROOT_DIR / rel_clean
        if not local_path.is_file():
            logging.error("파일을 찾을 수 없습니다: %s", local_path)
            return 1
        b64_content = base64.b64encode(local_path.read_bytes()).decode("ascii")
        blob = _api(
            f"{base_api}/git/blobs",
            token,
            method="POST",
            payload={"content": b64_content, "encoding": "base64"},
        )
        tree_entries.append(
            {
                "path": rel_clean,
                "mode": "100644",
                "type": "blob",
                "sha": blob["sha"],
            }
        )

    new_tree = _api(
        f"{base_api}/git/trees",
        token,
        method="POST",
        payload={"base_tree": base_tree_sha, "tree": tree_entries},
    )
    new_commit = _api(
        f"{base_api}/git/commits",
        token,
        method="POST",
        payload={
            "message": args.message,
            "tree": new_tree["sha"],
            "parents": [latest_commit_sha],
        },
    )
    _api(
        f"{base_api}/git/refs/heads/main",
        token,
        method="PATCH",
        payload={"sha": new_commit["sha"], "force": False},
    )
    logging.info("GitHub 동기화 완료! commit=%s (%d개 파일)", new_commit["sha"][:8], len(tree_entries))
    return 0


if __name__ == "__main__":
    sys.exit(main())
