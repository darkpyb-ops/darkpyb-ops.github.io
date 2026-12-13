"""수집 파서·하네스 센서·자가복구 루프·정적 웹사이트 빌더 통합 단위 테스트."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
import urllib.error
from datetime import date
from pathlib import Path
from unittest.mock import patch

from src.collectors import (
    classify_domain_bucket,
    clean_html_text,
    collect_demo_items,
    encode_service_key,
    load_seasonal_items,
    parse_law_search_response,
    parse_policy_news_response,
    parse_subsidy24_response,
)
from src.config import AppConfig
from src.harness import (
    compact_raw_items_for_llm,
    validate_briefing_contract,
    validate_site_integrity,
)
from src.models import BriefingCard, infer_policy_region
from src.site_builder import build_static_site
from src.storage import load_all_issues, load_seen_ids, save_issue, save_seen_ids
from src.summarizer import (
    _enforce_exact_source_metadata,
    build_issue_fallback,
    get_last_resolved_model,
    rank_gemini_models,
    run_harnessed_summarizer,
)


class PipelineUnitTests(unittest.TestCase):
    def test_encode_service_key_handles_both_encoded_and_decoded(self) -> None:
        already_encoded = "abc%2Bdef%3D%3D"
        self.assertEqual(encode_service_key(already_encoded), already_encoded)

        decoded = "abc+def=="
        self.assertEqual(encode_service_key(decoded), "abc%2Bdef%3D%3D")

    def test_clean_html_text_strips_tags_and_entities(self) -> None:
        raw = "<p>2026년&nbsp;<strong>연말정산</strong> 안내<br/>입니다.</p>"
        self.assertEqual(clean_html_text(raw), "2026년 연말정산 안내 입니다.")

    def test_parse_policy_news_xml(self) -> None:
        sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <response>
          <body>
            <NewsItem>
              <NewsItemId>998877</NewsItemId>
              <Title><![CDATA[청년 월세 특별지원 신청 기간 연장 안내]]></Title>
              <DataContents><![CDATA[<p>무주택 청년에게 월 최대 20만 원을 지원합니다.</p>]]></DataContents>
              <MinisterName>국토교통부</MinisterName>
              <OriginalUrl>https://www.korea.kr/news/998877</OriginalUrl>
              <ApproveDate>2026-11-28</ApproveDate>
            </NewsItem>
          </body>
        </response>
        """
        parsed = parse_policy_news_response(sample_xml)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].item_id, "policynews-998877")
        self.assertEqual(parsed[0].source_name, "국토교통부")
        self.assertIn("월 최대 20만 원", parsed[0].summary_raw)

    def test_parse_subsidy24_json(self) -> None:
        sample_json = """
        {
          "data": [
            {
              "서비스ID": "GOV001",
              "서비스명": "출산가구 전기요금 경감 지원",
              "서비스목적요약": "출산 가구의 에너지 비용 부담 완화",
              "지원내용": "월 전기요금의 30% 한도 내 감면",
              "지원대상": "출생일로부터 3년 미만 영아 포함 가구",
              "신청기한": "상시 신청",
              "소관기관명": "산업통상자원부",
              "상세조회URL": "https://www.gov.kr/portal/rcvfvrSvc/dtlEx/GOV001"
            }
          ]
        }
        """
        parsed = parse_subsidy24_response(sample_json)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].item_id, "gov24-GOV001")
        self.assertEqual(parsed[0].source_name, "산업통상자원부")
        self.assertIn("30%", parsed[0].summary_raw)

    def test_parse_law_search_xml(self) -> None:
        sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <LawSearch>
          <law>
            <법령일련번호>260001</법령일련번호>
            <법령명한글>주택임대차보호법 시행령</법령명한글>
            <소관부처명>법무부</소관부처명>
            <시행일자>20261201</시행일자>
            <제개정구분명>일부개정</제개정구분명>
            <법령구분명>대통령령</법령구분명>
            <법령상세링크>/DRF/lawService.do?OC=test&amp;target=eflaw&amp;MST=260001</법령상세링크>
          </law>
        </LawSearch>
        """
        parsed = parse_law_search_response(sample_xml)
        self.assertEqual(len(parsed), 1)
        self.assertIn("2026.12.01", parsed[0].title)
        self.assertTrue(parsed[0].url.startswith("https://www.law.go.kr/"))

    def test_enforce_exact_source_metadata_prevents_hallucinated_url(self) -> None:
        target_dt = date(2026, 11, 28)
        raw_items = collect_demo_items(target_dt)
        ai_draft = {
            "issue_title": "테스트 브리핑 제목",
            "opening_note": "정중한 오프닝 인사입니다.",
            "cards": [
                {
                    "source_item_id": raw_items[0].item_id,
                    "category": "세금·절세",
                    "target_tags": ["직장인"],
                    "headline": "연말정산 미리보기 안내",
                    "one_line_summary": "홈택스에서 미리 계산하실 수 있습니다.",
                    "eligibility": "근로소득자",
                    "key_points": ["총급여 25% 초과분 공제"],
                    "action_guide": "홈택스 확인 바랍니다.",
                    "source_url": "https://fake-hallucinated-url.invalid/123",
                }
            ],
        }
        issue = _enforce_exact_source_metadata(ai_draft, raw_items, target_dt)
        self.assertEqual(issue.cards[0].source_url, raw_items[0].url)
        self.assertEqual(issue.cards[0].source_name, raw_items[0].source_name)

    def test_harness_sensor_catches_hallucinated_numbers_and_informal_tone(self) -> None:
        target_dt = date(2026, 11, 28)
        raw_items = collect_demo_items(target_dt)
        hallucinated_draft = {
            "issue_title": "연말정산 절세 포인트 안내",
            "opening_note": "오늘의 주요 정책 소식을 전해드립니다.",
            "cards": [
                {
                    "source_item_id": raw_items[0].item_id,
                    "category": "세금·절세",
                    "target_tags": ["직장인"],
                    "headline": "연말정산 체크카드 55% 공제 혜택 확대 안내",
                    "one_line_summary": "올해부터 최대 1,500만 원까지 공제해!",
                    "eligibility": "근로소득자 전체",
                    "key_points": ["체크카드 공제율이 55%로 상향됩니다."],
                    "action_guide": "홈택스에서 확인하시기 바랍니다.",
                }
            ],
        }
        report = validate_briefing_contract(hallucinated_draft, raw_items)
        self.assertFalse(report.passed)
        joined = "\n".join(report.violations)
        self.assertIn("55%", joined)
        self.assertIn("1,500만 원", joined)
        self.assertIn("반말 어미", joined)

    def test_harness_self_healing_loop_recovers_from_bad_first_draft(self) -> None:
        target_dt = date(2026, 11, 28)
        raw_items = collect_demo_items(target_dt)
        cfg = AppConfig(
            site_title="테스트 브리핑",
            site_subtitle="테스트 설명",
            site_url="https://darkpyb-ops.github.io",
            site_author="에디터",
            data_go_kr_api_key="",
            law_go_kr_oc="",
            gemini_api_key="dummy-key",
            gemini_model="gemini-2.5-flash",
        )

        bad_first_draft = {
            "issue_title": "연말정산 미리보기 및 절세 점검 안내",
            "opening_note": "오늘 꼭 챙겨야 할 세금 소식을 전해드립니다.",
            "cards": [
                {
                    "source_item_id": raw_items[0].item_id,
                    "category": "세금·절세",
                    "target_tags": ["직장인"],
                    "headline": "연말정산 미리보기 서비스 개통 안내",
                    "one_line_summary": "체크카드 공제율이 75%로 적용됩니다.",
                    "eligibility": "근로소득이 있는 직장인 전체",
                    "key_points": ["연금저축 합산 연 최대 900만 원 세액공제 대상입니다."],
                    "action_guide": "국세청 홈택스에서 확인하시기 바랍니다.",
                }
            ],
        }
        healed_second_draft = {
            "issue_title": "연말정산 미리보기 및 절세 점검 안내",
            "opening_note": "오늘 꼭 챙겨야 할 세금 소식을 전해드립니다.",
            "cards": [
                {
                    "source_item_id": raw_items[0].item_id,
                    "category": "세금·절세",
                    "target_tags": ["직장인"],
                    "headline": "연말정산 미리보기 서비스 개통 안내",
                    "one_line_summary": "체크카드 사용분은 30% 공제율이 적용됩니다.",
                    "eligibility": "근로소득이 있는 직장인 전체",
                    "key_points": ["연금저축 합산 연 최대 900만 원 세액공제 대상입니다."],
                    "action_guide": "국세청 홈택스에서 확인하시기 바랍니다.",
                }
            ],
        }

        with patch(
            "src.summarizer._call_gemini_json",
            side_effect=[bad_first_draft, healed_second_draft],
        ):
            issue, mode, attempts, caught = run_harnessed_summarizer(
                raw_items, cfg, target_dt
            )

        self.assertEqual(mode, "gemini_self_healed")
        self.assertEqual(attempts, 2)
        self.assertTrue(any("75%" in v for v in caught))
        self.assertIn("30%", issue.cards[0].one_line_summary)

    def test_harness_graceful_degradation_blocks_unhealed_hallucination(self) -> None:
        target_dt = date(2026, 11, 28)
        raw_items = collect_demo_items(target_dt)
        cfg = AppConfig(
            site_title="테스트 브리핑",
            site_subtitle="테스트 설명",
            site_url="https://darkpyb-ops.github.io",
            site_author="에디터",
            data_go_kr_api_key="",
            law_go_kr_oc="",
            gemini_api_key="dummy-key",
            gemini_model="gemini-2.5-flash",
        )

        stubborn_bad_draft = {
            "issue_title": "연말정산 미리보기 안내",
            "opening_note": "오늘의 세금 소식을 전해드립니다.",
            "cards": [
                {
                    "source_item_id": raw_items[0].item_id,
                    "category": "세금·절세",
                    "target_tags": ["직장인"],
                    "headline": "연말정산 99% 환급 특례 안내",
                    "one_line_summary": "무조건 99% 환급됩니다.",
                    "eligibility": "전국민",
                    "key_points": ["99% 공제율이 적용됩니다."],
                    "action_guide": "홈택스 확인 바랍니다.",
                }
            ],
        }

        with patch("src.summarizer._call_gemini_json", return_value=stubborn_bad_draft):
            issue, mode, attempts, caught = run_harnessed_summarizer(
                raw_items, cfg, target_dt, max_repair_rounds=2
            )

        self.assertEqual(mode, "degraded_fallback")
        self.assertEqual(attempts, 3)
        self.assertTrue(any("99%" in v for v in caught))
        self.assertNotIn("99%", issue.cards[0].headline)

    def test_end_to_end_storage_site_build_and_integrity_gate(self) -> None:
        target_dt = date(2026, 11, 28)
        seasonal = load_seasonal_items(target_dt)
        self.assertTrue(len(seasonal) >= 1)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            posts_dir = tmp_path / "posts"
            seen_path = tmp_path / "seen_ids.json"
            site_dir = tmp_path / "site"

            raw_items = collect_demo_items(target_dt)
            issue = build_issue_fallback(raw_items, target_dt)
            save_issue(issue, posts_dir=posts_dir)
            save_seen_ids([c.source_item_id for c in issue.cards], path=seen_path)

            self.assertEqual(len(load_seen_ids(seen_path)), 6)
            loaded_issues = load_all_issues(posts_dir)
            self.assertEqual(len(loaded_issues), 1)
            categories_in_issue = {c.category for c in loaded_issues[0].cards}
            self.assertIn("소상공인·창업", categories_in_issue)
            self.assertIn("무료강좌·교육", categories_in_issue)
            self.assertIn("국내거주 외국인", categories_in_issue)

            cfg = AppConfig(
                site_title="테스트 브리핑",
                site_subtitle="테스트 설명",
                site_url="https://darkpyb-ops.github.io",
                site_author="에디터",
                data_go_kr_api_key="",
                law_go_kr_oc="",
                gemini_api_key="",
                gemini_model="gemini-flash-latest",
            )
            build_static_site(loaded_issues, cfg, output_dir=site_dir)

            index_html = (site_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn('data-chip="소상공인·창업"', index_html)
            self.assertIn('data-chip="무료강좌·교육"', index_html)
            self.assertIn('data-chip="국내거주 외국인"', index_html)
            self.assertIn('data-chip="해외진출·체류"', index_html)
            self.assertIn('data-region-filter="national"', index_html)
            self.assertIn('class="card-summary-trigger"', index_html)
            self.assertIn("전국 공통", index_html)
            self.assertIn('href="foreigners.html"', index_html)

            foreigners_html = (site_dir / "foreigners.html").read_text(encoding="utf-8")
            self.assertIn("Gangwon Benefit Easy", foreigners_html)
            self.assertIn("Inje", foreigners_html)
            self.assertIn("F-1-D", foreigners_html)
            self.assertIn("5,241만 원", foreigners_html)
            self.assertIn("52.41M", foreigners_html)
            self.assertIn('data-lang-btn="en"', foreigners_html)

            sitemap_xml = (site_dir / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("/foreigners.html", sitemap_xml)

            integrity = validate_site_integrity(site_dir)
            self.assertTrue(integrity.passed, msg=f"Violations: {integrity.violations}")

            # SEO 메타태그 훼손 시 하네스 게이트가 즉시 차단하는지 검증
            (site_dir / "index.html").write_text("<html><head></head><body></body></html>", encoding="utf-8")
            broken_integrity = validate_site_integrity(site_dir)
            self.assertFalse(broken_integrity.passed)
            self.assertEqual(len(broken_integrity.violations), 2)

    def test_rtk_runtime_prompt_compactor_reduces_payload_size(self) -> None:
        raw_items = collect_demo_items(date(2026, 11, 28))
        raw_items[0].summary_raw += " 담당부서: 소득세과 책임자 홍길동 (044-204-0000)"
        compact_str, saved_pct = compact_raw_items_for_llm(raw_items)
        self.assertGreater(saved_pct, 20.0)
        self.assertNotIn("044-204-0000", compact_str)
        self.assertNotIn("https://www.hometax.go.kr", compact_str)

    def test_rank_gemini_models_replaces_retired_2_5_flash_with_latest_flash(self) -> None:
        live_catalog = [
            "gemini-2.0-flash",
            "gemini-3.5-flash-lite",
            "gemini-flash-latest",
            "gemini-3.8-flash",
            "gemini-3-flash-preview",
        ]
        ranked = rank_gemini_models(live_catalog, preferred_model="gemini-2.5-flash")
        self.assertEqual(ranked[0], "gemini-3.8-flash")
        self.assertIn("gemini-flash-latest", ranked[:3])

    def test_model_cascade_switches_automatically_on_http_404(self) -> None:
        target_dt = date(2026, 11, 29)
        raw_items = collect_demo_items(target_dt)
        cfg = AppConfig(
            site_title="테스트 브리핑",
            site_subtitle="테스트 설명",
            site_url="https://darkpyb-ops.github.io",
            site_author="에디터",
            data_go_kr_api_key="",
            law_go_kr_oc="",
            gemini_api_key="real-like-key",
            gemini_model="gemini-2.5-flash",
        )
        valid_draft = {
            "issue_title": "연말정산 미리보기 및 절세 점검 안내",
            "opening_note": "오늘 꼭 챙겨야 할 세금 소식을 전해드립니다.",
            "cards": [
                {
                    "source_item_id": raw_items[0].item_id,
                    "category": "세금·절세",
                    "target_tags": ["직장인"],
                    "headline": "연말정산 미리보기 서비스 개통 안내",
                    "one_line_summary": "체크카드 사용분은 30% 공제율이 적용됩니다.",
                    "eligibility": "근로소득이 있는 직장인 전체",
                    "key_points": ["연금저축 합산 연 최대 900만 원 세액공제 대상입니다."],
                    "action_guide": "국세청 홈택스에서 확인하시기 바랍니다.",
                }
            ],
        }
        err_404 = urllib.error.HTTPError(
            url="https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
            code=404,
            msg="Not Found",
            hdrs=None,  # type: ignore[arg-type]
            fp=io.BytesIO(b'{"error":{"code":404,"message":"model not found"}}'),
        )

        with (
            patch(
                "src.summarizer.resolve_candidate_models",
                return_value=["gemini-2.5-flash", "gemini-3.8-flash"],
            ),
            patch(
                "src.summarizer._call_gemini_json",
                side_effect=[err_404, valid_draft, valid_draft],
            ),
        ):
            issue, mode, attempts, caught = run_harnessed_summarizer(
                raw_items, cfg, target_dt
            )

        self.assertEqual(mode, "gemini_verified")
        self.assertEqual(get_last_resolved_model(), "gemini-3.8-flash")
        self.assertEqual(attempts, 3)
        self.assertEqual(caught, [])
        self.assertIn("30%", issue.cards[0].one_line_summary)


    def test_seasonal_and_domain_buckets_cover_biz_edu_foreigner_and_global(self) -> None:
        nov_items = load_seasonal_items(date(2026, 11, 29))
        buckets = {classify_domain_bucket(it) for it in nov_items}
        self.assertIn("biz", buckets)
        self.assertIn("education", buckets)
        self.assertIn("foreigner", buckets)
        self.assertIn("global", buckets)

        # 1~12월 모든 달에 최소 2개 이상의 공식 무료강좌·교육 백업 항목이 준비되어 있는지 검증
        for month in range(1, 13):
            month_items = load_seasonal_items(date(2026, month, 15))
            edu_count = sum(1 for it in month_items if classify_domain_bucket(it) == "education")
            self.assertGreaterEqual(edu_count, 2, msg=f"Month {month} lacks education items")

    def test_infer_policy_region_and_backward_compatible_card_loading(self) -> None:
        self.assertEqual(
            infer_policy_region("국세청 홈택스", "연말정산 미리보기 서비스 개통"),
            "전국",
        )
        self.assertEqual(
            infer_policy_region("교육부·국가평생교육진흥원 K-MOOC", "서울대·연세대 명강의 무료강좌"),
            "전국",
        )
        self.assertEqual(
            infer_policy_region("경기도 화성시", "화성시 소상공인 경영환경 개선 지원"),
            "경기",
        )
        self.assertEqual(
            infer_policy_region("서울특별시 마포구", "마포구 청년 자격증 응시료 지원"),
            "서울",
        )
        legacy_card = BriefingCard.from_dict(
            {
                "source_item_id": "gov24-123",
                "category": "지원금·혜택",
                "target_tags": ["청년"],
                "headline": "전라남도 청년 문화복지카드 지원",
                "one_line_summary": "연 25만 원을 지원합니다.",
                "eligibility": "전남 거주 청년",
                "key_points": ["온라인 신청 가능"],
                "action_guide": "주민센터 신청",
                "source_name": "전라남도 여수시",
                "source_url": "https://www.gov.kr",
            }
        )
        self.assertEqual(legacy_card.region, "전남")

    def test_model_cascade_switches_automatically_on_http_503_high_demand(self) -> None:
        target_dt = date(2026, 11, 29)
        raw_items = collect_demo_items(target_dt)
        cfg = AppConfig(
            site_title="테스트 브리핑",
            site_subtitle="테스트 설명",
            site_url="https://darkpyb-ops.github.io",
            site_author="에디터",
            data_go_kr_api_key="",
            law_go_kr_oc="",
            gemini_api_key="real-like-key",
            gemini_model="gemini-flash-latest",
        )
        valid_draft = {
            "issue_title": "연말정산 미리보기 및 절세 점검 안내",
            "opening_note": "오늘 꼭 챙겨야 할 세금 소식을 전해드립니다.",
            "cards": [
                {
                    "source_item_id": raw_items[0].item_id,
                    "category": "세금·절세",
                    "target_tags": ["직장인"],
                    "headline": "연말정산 미리보기 서비스 개통 안내",
                    "one_line_summary": "체크카드 사용분은 30% 공제율이 적용됩니다.",
                    "eligibility": "근로소득이 있는 직장인 전체",
                    "key_points": ["연금저축 합산 연 최대 900만 원 세액공제 대상입니다."],
                    "action_guide": "국세청 홈택스에서 확인하시기 바랍니다.",
                }
            ],
        }
        err_503 = urllib.error.HTTPError(
            url="https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
            code=503,
            msg="Service Unavailable",
            hdrs=None,  # type: ignore[arg-type]
            fp=io.BytesIO(b'{"error":{"code":503,"message":"high demand"}}'),
        )

        with (
            patch("src.harness.time.sleep"),
            patch(
                "src.summarizer.resolve_candidate_models",
                return_value=[
                    "gemini-3.8-flash",
                    "gemini-flash-latest",
                    "gemini-3.5-flash-lite",
                ],
            ),
            patch(
                "src.summarizer._call_gemini_json",
                side_effect=[
                    err_503,
                    TimeoutError("The read operation timed out"),
                    valid_draft,
                    valid_draft,
                ],
            ),
        ):
            issue, mode, _, caught = run_harnessed_summarizer(
                raw_items, cfg, target_dt
            )

        self.assertEqual(mode, "gemini_verified")
        self.assertEqual(get_last_resolved_model(), "gemini-3.5-flash-lite")
        self.assertEqual(caught, [])
        self.assertIn("30%", issue.cards[0].one_line_summary)

    def test_toolkit_hub_calendar_and_persona_filters_render_cleanly(self) -> None:
        target_dt = date(2026, 12, 3)
        raw_items = collect_demo_items(target_dt)
        issue = build_issue_fallback(raw_items, target_dt)
        cfg = AppConfig(
            site_title="데일리 생활정책 브리핑",
            site_subtitle="매일 아침 세금·지원금 큐레이션",
            site_url="https://darkpyb-ops.github.io",
            site_author="에디터",
            data_go_kr_api_key="",
            law_go_kr_oc="",
            gemini_api_key="",
            gemini_model="gemini-2.5-flash",
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = build_static_site([issue], cfg, output_dir=Path(tmp))
            report = validate_site_integrity(out)
            self.assertTrue(report.passed, msg=str(report.violations))

            index_html = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="live-month-dday"', index_html)
            self.assertIn('data-persona-chip="worker"', index_html)
            self.assertIn('data-persona-chip="biz"', index_html)
            self.assertIn('data-persona-chip="youth"', index_html)
            self.assertIn('data-persona-chip="senior"', index_html)
            self.assertIn('data-personas="', index_html)
            self.assertIn("https://naver.me/5nh6qTFM", index_html)
            self.assertIn("assets/horses-logo.png", index_html)
            self.assertIn("assets/horses-mascot.png", index_html)

            toolkit_html = (out / "toolkit.html").read_text(encoding="utf-8")
            self.assertIn("https://sleepmoney.kinfa.or.kr", toolkit_html)
            self.assertIn("https://www.cardpoint.or.kr", toolkit_html)
            self.assertIn("https://www.smartchoice.or.kr", toolkit_html)
            self.assertIn("https://www.ilovegohyang.go.kr", toolkit_html)
            self.assertIn("https://worcation.co.kr", toolkit_html)
            self.assertIn('data-cal-month="12"', toolkit_html)

            sitemap_xml = (out / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("https://darkpyb-ops.github.io/toolkit.html", sitemap_xml)

    def test_share_meta_structured_data_and_llms_txt(self) -> None:
        issue = build_issue_fallback(collect_demo_items(date(2026, 12, 8)), date(2026, 12, 8))
        cfg = AppConfig(
            site_title="t</script>", site_subtitle="s", site_url="https://example.github.io", site_author="a",
            data_go_kr_api_key="", law_go_kr_oc="", gemini_api_key="", gemini_model="m",
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = build_static_site([issue], cfg, output_dir=Path(tmp))
            for rel, kind in (("index.html", "WebPage"), ("posts/2026-12-08.html", "BlogPosting")):
                page = (out / rel).read_text(encoding="utf-8")
                self.assertIn('property="og:image" content="https://example.github.io/assets/og.png"', page)
                blob = page.split('<script type="application/ld+json">')[1].split("</script>")[0]
                self.assertEqual(json.loads(blob)["@type"], kind)
            self.assertIn("/posts/2026-12-08.html", (out / "llms.txt").read_text(encoding="utf-8"))

    def test_home_loads_older_cards_lazily(self) -> None:
        issues = [build_issue_fallback(collect_demo_items(date(2026, 12, d)), date(2026, 12, d)) for d in (8, 7, 6, 5)]
        cfg = AppConfig(
            site_title="t", site_subtitle="s", site_url="https://example.github.io", site_author="a",
            data_go_kr_api_key="", law_go_kr_oc="", gemini_api_key="", gemini_model="m",
        )
        total = sum(len(i.cards) for i in issues)
        with tempfile.TemporaryDirectory() as tmp:
            out = build_static_site(issues, cfg, output_dir=Path(tmp))
            home = (out / "index.html").read_text(encoding="utf-8")
            older = (out / "assets" / "older-cards.html").read_text(encoding="utf-8")
            limit = max(12, len(issues[0].cards))
            self.assertGreater(total, limit)
            self.assertEqual(home.count("<article class=\"briefing-card\""), limit)
            self.assertEqual(older.count("<article class=\"briefing-card\""), total - limit)
            self.assertIn(f'data-total-cards="{total}"', home)

    def test_editor_insight_and_foreigner_travel_hotspots_render_and_validate(self) -> None:
        target_dt = date(2026, 12, 8)
        raw_items = collect_demo_items(target_dt)
        hallucinated_insight_draft = {
            "issue_title": "테스트 브리핑 제목",
            "opening_note": "정중한 오프닝 인사 문장입니다.",
            "cards": [
                {
                    "source_item_id": raw_items[0].item_id,
                    "category": "세금·절세",
                    "target_tags": ["직장인"],
                    "headline": "연말정산 미리보기 서비스 안내",
                    "one_line_summary": "홈택스에서 미리 확인하실 수 있습니다.",
                    "eligibility": "근로소득자",
                    "key_points": ["연말정산 미리보기 제공"],
                    "action_guide": "홈택스에서 확인하시기 바랍니다.",
                    "editor_comment": "추가로 무조건 888만 원을 돌려받지!",
                }
            ],
        }
        report = validate_briefing_contract(hallucinated_insight_draft, raw_items)
        self.assertFalse(report.passed)
        joined = "\n".join(report.violations)
        self.assertIn("888만 원", joined)
        self.assertIn("editor_comment", joined)

        issue = build_issue_fallback(raw_items, target_dt)
        self.assertTrue(all(card.editor_comment for card in issue.cards))

        cfg = AppConfig(
            site_title="데일리 생활정책 브리핑",
            site_subtitle="매일 아침 세금·지원금 큐레이션",
            site_url="https://darkpyb-ops.github.io",
            site_author="에디터",
            data_go_kr_api_key="",
            law_go_kr_oc="",
            gemini_api_key="",
            gemini_model="gemini-2.5-flash",
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = build_static_site([issue], cfg, output_dir=Path(tmp))
            index_html = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn("EDITOR'S INSIGHT", index_html)
            self.assertIn("04 / 에디터 실전 해설", index_html)
            self.assertIn('id="foreigner-hub-callout"', index_html)

            foreigners_html = (out / "foreigners.html").read_text(encoding="utf-8")
            self.assertIn('data-hub-chip="travel"', foreigners_html)
            self.assertIn('data-hub-chip="entry"', foreigners_html)
            self.assertIn('data-hub-audience-btn="resident"', foreigners_html)
            self.assertIn('data-hub-audience-btn="visitor"', foreigners_html)
            self.assertIn("k-eta.go.kr", foreigners_html)
            self.assertIn("Gyeongbokgung", foreigners_html)
            self.assertIn("Seongsu-dong", foreigners_html)
            self.assertIn("Ganghwa-do", foreigners_html)
            self.assertIn("Climate Card", foreigners_html)
            self.assertIn("assets/travel-seoul.jpg", foreigners_html)
            self.assertIn("assets/travel-gangwon.jpg", foreigners_html)
            self.assertIn("assets/travel-ganghwa.jpg", foreigners_html)
            self.assertIn("assets/travel-transit.jpg", foreigners_html)
            self.assertIn("assets/travel-hanriver-euljiro.jpg", foreigners_html)
            self.assertIn("assets/travel-busan-coast.jpg", foreigners_html)
            self.assertIn("assets/travel-klifestyle.jpg", foreigners_html)
            self.assertIn("Olive Young", foreigners_html)
            self.assertIn("Blueline Park", foreigners_html)

    def test_custom_domain_generates_cname_and_canonical_urls(self) -> None:
        target_dt = date(2026, 12, 11)
        raw_items = collect_demo_items(target_dt)
        issue = build_issue_fallback(raw_items, target_dt)
        cfg = AppConfig(
            site_title="데일리 생활정책 브리핑",
            site_subtitle="매일 아침 세금·지원금 큐레이션",
            site_url="https://thedailybriefing.co.kr",
            site_author="에디터",
            data_go_kr_api_key="",
            law_go_kr_oc="",
            gemini_api_key="",
            gemini_model="gemini-2.5-flash",
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = build_static_site([issue], cfg, output_dir=Path(tmp))
            cname_path = out / "CNAME"
            self.assertTrue(cname_path.exists())
            self.assertEqual(cname_path.read_text(encoding="utf-8").strip(), "thedailybriefing.co.kr")
            sitemap_xml = (out / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("https://thedailybriefing.co.kr/", sitemap_xml)
            self.assertIn("https://thedailybriefing.co.kr/about.html", sitemap_xml)
            self.assertIn("https://thedailybriefing.co.kr/privacy.html", sitemap_xml)
            self.assertIn("https://thedailybriefing.co.kr/contact.html", sitemap_xml)

            privacy_html = (out / "privacy.html").read_text(encoding="utf-8")
            self.assertIn("GTM-PDP67D77", privacy_html)
            self.assertIn("adssettings.google.com", privacy_html)
            self.assertIn("aboutads.info", privacy_html)

            about_html = (out / "about.html").read_text(encoding="utf-8")
            self.assertIn("Editor&rsquo;s Insight", about_html)

            contact_html = (out / "contact.html").read_text(encoding="utf-8")
            self.assertIn("thedailybriefing.co.kr", contact_html)


if __name__ == "__main__":
    unittest.main()
