"""맞춤 지원사업 공고(기업마당 · K-Startup) 수집·태깅·검증·빌드 단위 테스트."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.collectors import collect_demo_items
from src.config import AppConfig
from src.grants.model import GrantItem
from src.grants.sources import GrantsSourceError, parse_bizinfo_payload, parse_kstartup_payload
from src.grants.tagging import parse_date_range, tag_grant_item
from src.grants.validate import collect_and_update_grants, validate_grants_contract
from src.harness import validate_site_integrity
from src.site_builder import build_static_site
from src.summarizer import build_issue_fallback


class GrantsPipelineTests(unittest.TestCase):
    def test_parse_date_range_handles_multiple_formats_and_ongoing(self) -> None:
        self.assertEqual(
            parse_date_range("2026-12-01 ~ 2026-12-22"),
            ("2026-12-01", "2026-12-22"),
        )
        self.assertEqual(
            parse_date_range("2026.12.01 ~ 2026.12.31"),
            ("2026-12-01", "2026-12-31"),
        )
        self.assertEqual(
            parse_date_range(start_raw="20261201", end_raw="20270115"),
            ("2026-12-01", "2027-01-15"),
        )
        self.assertEqual(
            parse_date_range("상시모집 (예산 소진 시까지)"),
            ("", None),
        )
        self.assertEqual(
            parse_date_range("2026-12-01 ~ 상시"),
            ("2026-12-01", None),
        )

    def test_tagging_region_industry_and_target(self) -> None:
        regions, industries, targets = tag_grant_item(
            title="2026년 부산 스마트공장 제조 혁신 지원",
            hashtags="부산시,스마트공장,제조",
            ministry_or_agency="부산광역시",
            target_raw="부산 소재 중소기업",
        )
        self.assertEqual(regions, ["부산"])
        self.assertIn("제조", industries)
        self.assertIn("중소기업", targets)

        regions2, industries2, targets2 = tag_grant_item(
            title="일반 경영 지원",
            ministry_or_agency="중소벤처기업부",
            target_raw="전국민",
        )
        self.assertEqual(regions2, ["전국"])
        self.assertEqual(industries2, ["기타"])
        self.assertEqual(targets2, ["기타"])

        _, industries3, _ = tag_grant_item(title="일반 종합 지원 안내")
        self.assertEqual(industries3, ["업종 무관"])

        all_17_hashtags = "서울,부산,대구,인천,광주,대전,울산,세종,경기,강원,충북,충남,전북,전남,경북,경남,제주"
        r_daegu, _, _ = tag_grant_item(
            title="2026년 청년창업가 정주여건 지원 창업기업 모집 공고(대구 AI 활용 청년 기술창업 지원사업)",
            executor="대구창조경제혁신센터",
            hashtags=all_17_hashtags,
        )
        self.assertEqual(r_daegu, ["대구"])

        r_jeonju, _, _ = tag_grant_item(
            title="2027년 전주 서부시장상점가 청년창업공간 청춘시전 상인 모집 공고",
            executor="기초자치단체",
            hashtags=all_17_hashtags,
        )
        self.assertEqual(r_jeonju, ["전북"])

        r_imsil, _, _ = tag_grant_item(title="임실 치즈마을 소상공인 지원", hashtags=all_17_hashtags)
        self.assertEqual(r_imsil, ["전북"])

        r_nationwide, _, _ = tag_grant_item(
            title="2026년 중소기업 수출 지원 안내",
            executor="중소벤처기업부",
            hashtags=all_17_hashtags,
        )
        self.assertEqual(r_nationwide, ["전국"])

    def test_validate_contract_blocks_expired_http_untrusted_domain_and_duplicates(self) -> None:
        today = date(2026, 12, 17)
        items = [
            GrantItem(
                grant_id="bizinfo:1",
                source="bizinfo",
                title="정상 공고(A)",
                agency="중소벤처기업부",
                regions=["전국"],
                industries=["제조"],
                targets=["중소기업"],
                start_date="2026-12-01",
                end_date="2026-12-25",
                url="https://www.bizinfo.go.kr/view?id=1",
                fetched_at="2026-12-17T07:00:00+09:00",
            ),
            # 중복 (공고명 정규화 후 같고 마감일 같음)
            GrantItem(
                grant_id="kstartup:2",
                source="kstartup",
                title="정상 공고 A",
                agency="창업진흥원",
                regions=["전국"],
                industries=["제조"],
                targets=["중소기업"],
                start_date="2026-12-01",
                end_date="2026-12-25",
                url="https://www.k-startup.go.kr/view?id=2",
                fetched_at="2026-12-17T07:00:00+09:00",
            ),
            # 마감 지난 공고
            GrantItem(
                grant_id="bizinfo:3",
                source="bizinfo",
                title="마감 지난 공고",
                agency="중소벤처기업부",
                regions=["전국"],
                industries=["업종 무관"],
                targets=["기타"],
                start_date="2026-11-01",
                end_date="2026-12-16",
                url="https://www.bizinfo.go.kr/view?id=3",
                fetched_at="2026-12-17T07:00:00+09:00",
            ),
            # http URL 차단
            GrantItem(
                grant_id="bizinfo:4",
                source="bizinfo",
                title="비보안 HTTP 공고",
                agency="중소벤처기업부",
                regions=["전국"],
                industries=["업종 무관"],
                targets=["기타"],
                start_date="2026-12-01",
                end_date="2026-12-30",
                url="http://www.bizinfo.go.kr/view?id=4",
                fetched_at="2026-12-17T07:00:00+09:00",
            ),
            # 비허용 도메인 차단
            GrantItem(
                grant_id="bizinfo:5",
                source="bizinfo",
                title="비허용 도메인 공고",
                agency="사설기관",
                regions=["전국"],
                industries=["업종 무관"],
                targets=["기타"],
                start_date="2026-12-01",
                end_date="2026-12-30",
                url="https://evil-example.com/view?id=5",
                fetched_at="2026-12-17T07:00:00+09:00",
            ),
        ]
        valid, drops = validate_grants_contract(items, today_kst=today)
        self.assertEqual(len(valid), 1)
        self.assertEqual(valid[0].grant_id, "bizinfo:1")
        self.assertEqual(drops["duplicate"], 1)
        self.assertEqual(drops["expired"], 1)
        self.assertEqual(drops["invalid_url"], 2)

    def test_missing_api_key_preserves_previous_grants_json_and_records_failure(self) -> None:
        cfg = AppConfig(
            site_title="데일리 생활정책 브리핑",
            site_subtitle="매일 아침 요약",
            site_url="https://thedailybriefing.co.kr",
            site_author="에디터",
            data_go_kr_api_key="",
            law_go_kr_oc="",
            gemini_api_key="",
            gemini_model="gemini-flash-latest",
        )
        with tempfile.TemporaryDirectory() as tmp:
            prev_path = Path(tmp) / "grants.json"
            prev_payload = {
                "generated_at": "2026-12-16T07:00:00+09:00",
                "counts_by_source": {"bizinfo": 1, "kstartup": 0},
                "total_count": 1,
                "items": [
                    {
                        "grant_id": "bizinfo:PREV1",
                        "source": "bizinfo",
                        "title": "기존 유지 공고",
                        "agency": "중소벤처기업부",
                        "regions": ["전국"],
                        "industries": ["제조"],
                        "targets": ["중소기업"],
                        "start_date": "2026-12-01",
                        "end_date": "2026-12-28",
                        "url": "https://www.bizinfo.go.kr/view?id=PREV1",
                        "fetched_at": "2026-12-16T07:00:00+09:00",
                    }
                ],
            }
            prev_path.write_text(json.dumps(prev_payload, ensure_ascii=False), encoding="utf-8")

            payload, diag = collect_and_update_grants(
                cfg, prev_grants_path=prev_path, demo=False, today_kst=date(2026, 12, 17)
            )
            self.assertEqual(payload["total_count"], 1)
            self.assertEqual(payload["items"][0]["grant_id"], "bizinfo:PREV1")
            self.assertEqual(diag["grants_source_failed"][0]["source"], "all")
            self.assertEqual(diag["grants_last_success"], "2026-12-16T07:00:00+09:00")

    def test_no_secret_key_leaked_and_verification_meta_preserved_in_grants_site(self) -> None:
        secret_dummy_key = "TOP_SECRET_DATA_GO_KR_KEY_XYZ987"
        cfg = AppConfig(
            site_title="데일리 생활정책 브리핑",
            site_subtitle="매일 아침 요약",
            site_url="https://thedailybriefing.co.kr",
            site_author="에디터",
            data_go_kr_api_key=secret_dummy_key,
            law_go_kr_oc="",
            gemini_api_key="",
            gemini_model="gemini-flash-latest",
        )
        target_dt = date(2026, 12, 17)
        raw_items = collect_demo_items(target_dt)
        issue = build_issue_fallback(raw_items, target_dt)

        # 한 출처만 실패(503)하고 다른 출처는 fixture 샘플로 성공하는 상황 시뮬레이션
        sample_biz = (ROOT / "tests" / "fixtures" / "grants_bizinfo_sample.json").read_text(encoding="utf-8")
        biz_parsed, _ = parse_bizinfo_payload(sample_biz, "2026-12-17T07:00:00+09:00")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            with (
                patch("src.grants.validate.fetch_bizinfo_grants", return_value=biz_parsed),
                patch(
                    "src.grants.validate.fetch_kstartup_grants",
                    side_effect=GrantsSourceError("kstartup", 503, "kstartup HTTP 503"),
                ),
            ):
                grants_payload, grants_diag = collect_and_update_grants(
                    cfg,
                    prev_grants_path=out_dir / "grants" / "grants.json",
                    demo=False,
                    today_kst=target_dt,
                )

            build_static_site(
                [issue],
                cfg,
                output_dir=out_dir,
                grants_payload=grants_payload,
                grants_diagnostics=grants_diag,
            )
            integrity = validate_site_integrity(out_dir)
            self.assertTrue(integrity.passed, msg=str(integrity.violations))

            grants_html = (out_dir / "grants" / "index.html").read_text(encoding="utf-8")
            self.assertIn("WNeliHvJiYr8f5ap7gdINqKD2b3sm8LRc7n4EWnV0GM", grants_html)
            self.assertIn("a11534c7d8f9561bf80e0cce91f68e696a94ace6", grants_html)
            self.assertIn("74649f431110e6416a3ad5f3b2340bf39f52c404", grants_html)
            self.assertIn("출처: 기업마당(중소벤처기업부), K-Startup(창업진흥원), 공공데이터포털", grants_html)
            self.assertIn('id="grant-filter-industry"', grants_html)
            self.assertIn('id="grant-filter-region"', grants_html)
            self.assertIn('id="grant-filter-target"', grants_html)
            self.assertIn('id="grant-filter-query"', grants_html)

            index_html = (out_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("지원사업 보기", index_html)
            self.assertIn("금융·절세 혜택", index_html)

            finance_html = (out_dir / "finance" / "index.html").read_text(encoding="utf-8")
            self.assertIn("WNeliHvJiYr8f5ap7gdINqKD2b3sm8LRc7n4EWnV0GM", finance_html)
            self.assertIn("a11534c7d8f9561bf80e0cce91f68e696a94ace6", finance_html)
            self.assertIn('id="fin-filter-age"', finance_html)
            self.assertIn('id="fin-filter-job"', finance_html)
            self.assertIn('id="fin-filter-region"', finance_html)
            self.assertIn("IRP", finance_html)
            self.assertIn("ISA", finance_html)
            self.assertIn("노란우산공제", finance_html)

            sitemap_xml = (out_dir / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("https://thedailybriefing.co.kr/grants/", sitemap_xml)
            self.assertIn("https://thedailybriefing.co.kr/finance/", sitemap_xml)

            for artifact in (
                out_dir / "grants" / "grants.json",
                out_dir / "grants" / "index.html",
                out_dir / "status.json",
                out_dir / "issues.json",
            ):
                content = artifact.read_text(encoding="utf-8")
                self.assertNotIn(secret_dummy_key, content)

            status_data = json.loads((out_dir / "status.json").read_text(encoding="utf-8"))
            self.assertIn("grants_last_success", status_data)
            self.assertEqual(status_data["grants_count"], 4)

            issues_data = json.loads((out_dir / "issues.json").read_text(encoding="utf-8"))
            self.assertEqual(issues_data[-1]["grants_source_failed"][0]["source"], "kstartup")
            self.assertEqual(issues_data[-1]["grants_source_failed"][0]["http_code"], 503)


if __name__ == "__main__":
    unittest.main()
