"""데일리 생활정책 브리핑 전체 자동화 파이프라인 엔트리포인트 (하네스 엔지니어링 적용)."""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from src.collectors import collect_demo_items, collect_live_items
from src.config import CONTENT_POSTS_DIR, SITE_OUTPUT_DIR, AppConfig
from src.grants.validate import collect_and_update_grants
from src.harness import (
    HarnessRunTelemetry,
    compact_raw_items_for_llm,
    now_kst_iso,
    record_harness_telemetry,
    validate_site_integrity,
)
from src.site_builder import build_static_site
from src.storage import load_all_issues, load_seen_ids, save_issue, save_seen_ids
from src.summarizer import (
    build_issue_fallback,
    get_last_resolved_model,
    run_harnessed_summarizer,
)

KST = timezone(timedelta(hours=9))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="공식 정책·세금·혜택 수집 → 하네스 AI 요약·검증 → GitHub Pages 정적 사이트 생성기"
    )
    parser.add_argument(
        "--date",
        type=str,
        default="",
        help="발행 기준일 (YYYY-MM-DD, 미지정 시 한국 시간 오늘 날짜)",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="외부 API 호출 없이 내장 샘플 데이터로 전체 파이프라인과 웹사이트 빌드를 테스트합니다.",
    )
    parser.add_argument(
        "--build-only",
        action="store_true",
        help="신규 수집 없이 기존 content/posts 데이터를 바탕으로 정적 웹사이트(site/)만 다시 빌드합니다.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="오늘 날짜 포스트가 이미 존재하더라도 덮어쓰며 새로 생성합니다.",
    )
    return parser.parse_args(argv)


def _verify_and_finalize_site(site_dir: Path) -> int:
    """배포 직전 정적 사이트 무결성 게이트 센서(Site Integrity Gate)를 실행합니다."""
    integrity = validate_site_integrity(site_dir)
    if not integrity.passed:
        logging.error(
            "[Harness Gate BLOCKED] 정적 사이트 무결성 검증 실패로 배포를 중단합니다: %s",
            integrity.violations,
        )
        return 1
    logging.info("[Harness Gate PASSED] 정적 사이트·XML·SEO 메타태그 무결성 검증 통과: %s", site_dir)
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    args = parse_args(argv)
    config = AppConfig.from_env()

    target_date = (
        date.fromisoformat(args.date)
        if args.date
        else datetime.now(KST).date()
    )

    grants_payload, grants_diag = collect_and_update_grants(
        config,
        prev_grants_path=SITE_OUTPUT_DIR / "grants" / "grants.json",
        demo=args.demo,
        today_kst=target_date,
    )

    if args.build_only:
        issues = load_all_issues()
        out = build_static_site(
            issues,
            config,
            grants_payload=grants_payload,
            grants_diagnostics=grants_diag,
        )
        logging.info("정적 사이트 빌드 완료 (%d개 호): %s", len(issues), out)
        return _verify_and_finalize_site(out)

    existing_post = CONTENT_POSTS_DIR / f"{target_date.isoformat()}.json"
    if existing_post.exists() and not args.force:
        logging.info(
            "%s일자 브리핑이 이미 존재합니다 (--force 미지정). 정적 사이트만 최신화합니다.",
            target_date.isoformat(),
        )
        issues = load_all_issues()
        out = build_static_site(
            issues,
            config,
            grants_payload=grants_payload,
            grants_diagnostics=grants_diag,
        )
        return _verify_and_finalize_site(out)

    seen_list = load_seen_ids()
    seen_set = set(seen_list)

    if args.demo:
        logging.info("데모 모드 실행: 샘플 정책·세금·바우처 데이터를 수집합니다.")
        raw_items = collect_demo_items(target_date)
    else:
        logging.info("실시간 공식 API 및 세무 캘린더 수집을 시작합니다 (기준일: %s)...", target_date)
        raw_items = collect_live_items(config, seen_set, target_date)

    if not raw_items:
        logging.info("오늘 새로 발행할 미발행 항목이 없습니다. 기존 아카이브로 사이트를 유지합니다.")
        issues = load_all_issues()
        out = build_static_site(
            issues,
            config,
            grants_payload=grants_payload,
            grants_diagnostics=grants_diag,
        )
        return _verify_and_finalize_site(out)

    llm_attempts = 0
    caught_violations: list[str] = []
    resolved_model = "rule_based_fallback"

    if config.gemini_api_key and not args.demo:
        issue, mode, llm_attempts, caught_violations = run_harnessed_summarizer(
            raw_items, config, target_date
        )
        resolved_model = (
            get_last_resolved_model()
            if mode != "degraded_fallback"
            else f"fallback(attempted:{get_last_resolved_model()})"
        )
        status = (
            "fallback"
            if mode == "degraded_fallback"
            else ("healed" if mode == "gemini_self_healed" else "healthy")
        )
    else:
        if not args.demo:
            logging.warning(
                "GEMINI_API_KEY가 설정되지 않아 규칙 기반 정중 브리핑 요약기로 대체 실행합니다."
            )
        issue = build_issue_fallback(
            raw_items,
            target_date=target_date,
            max_items=config.max_items_per_issue,
        )
        mode = "demo" if args.demo else "degraded_fallback"
        status = "healthy" if args.demo else "fallback"
        resolved_model = "demo_local" if args.demo else "rule_based_fallback"

    json_path, md_path = save_issue(issue)
    logging.info("포스트 저장 완료: %s, %s", json_path, md_path)

    published_ids = [card.source_item_id for card in issue.cards if card.source_item_id]
    save_seen_ids(seen_list + published_ids)

    _, saved_pct = compact_raw_items_for_llm(raw_items)
    telemetry = HarnessRunTelemetry(
        run_at_kst=now_kst_iso(),
        target_date=target_date.isoformat(),
        mode=mode,
        status=status,
        candidates_count=len(raw_items),
        published_cards_count=len(issue.cards),
        resolved_model=resolved_model,
        llm_attempts=llm_attempts,
        prompt_tokens_saved_pct=saved_pct,
        violations_caught=caught_violations,
        site_integrity_passed=True,
    )
    record_harness_telemetry(telemetry)

    all_issues = load_all_issues()
    site_dir = build_static_site(
        all_issues,
        config,
        grants_payload=grants_payload,
        grants_diagnostics=grants_diag,
    )
    gate_code = _verify_and_finalize_site(site_dir)
    logging.info("GitHub Pages 사이트 생성 완료: %s (총 %d호)", site_dir, len(all_issues))
    return gate_code


if __name__ == "__main__":
    sys.exit(main())
