"""정부 공식 Open API(정책브리핑, 보조금24, 국가법령정보) 및 세무 캘린더 수집기."""

from __future__ import annotations

import html
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

from src.config import SEASONAL_CALENDAR_PATH, AppConfig
from src.harness import call_with_exponential_backoff
from src.models import RawPolicyItem, infer_policy_region

logger = logging.getLogger(__name__)

USER_AGENT = "DailyLifePolicyBriefingBot/1.0 (+https://github.com)"

# 일상생활·가계·세금·법규 연관 키워드 가중치 필터
LIFE_RELEVANT_KEYWORDS = (
    "세금",
    "세제",
    "공제",
    "연말정산",
    "환급",
    "비과세",
    "분리과세",
    "지원금",
    "보조금",
    "장려금",
    "바우처",
    "수당",
    "급여",
    "청년",
    "신혼",
    "출산",
    "육아",
    "어르신",
    "소상공인",
    "자영업",
    "임대차",
    "전세",
    "월세",
    "주택",
    "청약",
    "대출",
    "금리",
    "건강보험",
    "국민연금",
    "고용보험",
    "실업급여",
    "시행",
    "개정",
    "법령",
    "과태료",
    "감면",
    "혜택",
    "신청",
    # 소상공인·창업 특화 키워드
    "노란우산",
    "정책자금",
    "대환대출",
    "창업",
    "폐업",
    "희망리턴",
    "간이과세",
    "전통시장",
    # 국내거주 외국인 특화 키워드
    "외국인",
    "비자",
    "체류",
    "출입국",
    "유학생",
    "다문화",
    "영주권",
    "귀화",
    "하이코리아",
    # 해외진출·체류 한국인 특화 키워드
    "해외취업",
    "해외진출",
    "수출바우처",
    "수출",
    "워킹홀리데이",
    "재외국민",
    "재외동포",
    "영사",
    "월드잡",
    "해외주식",
    # 무료강좌·국비교육·평생학습 특화 키워드
    "무료강좌",
    "무료교육",
    "국비지원",
    "내일배움카드",
    "국민내일배움카드",
    "K-MOOC",
    "케이무크",
    "평생학습",
    "평생교육",
    "직업훈련",
    "디지털배움터",
    "지식배움터",
    "세금교실",
    "창업교육",
    "부트캠프",
    "K-Digital",
    "온라인강좌",
    "수강생",
    "교육생",
)

BIZ_KEYWORDS = ("소상공인", "자영업", "노란우산", "정책자금", "소진공", "폐업", "희망리턴", "간이과세", "창업", "점포", "전통시장")
EDUCATION_KEYWORDS = (
    "무료강좌",
    "무료교육",
    "국비지원",
    "내일배움카드",
    "국민내일배움카드",
    "K-MOOC",
    "케이무크",
    "평생학습",
    "평생교육",
    "직업훈련",
    "디지털배움터",
    "지식배움터",
    "세금교실",
    "창업교육",
    "부트캠프",
    "K-Digital",
    "온라인강좌",
    "수강생 모집",
    "교육생 모집",
)
FOREIGNER_KEYWORDS = ("외국인", "체류", "출입국", "비자", "하이코리아", "다문화", "유학생", "귀화", "영주권", "외국국적동포")
GLOBAL_KEYWORDS = ("해외취업", "해외진출", "수출바우처", "수출", "월드잡", "워킹홀리데이", "재외국민", "재외동포", "영사", "해외주식", "해외체류", "KOTRA")


def classify_domain_bucket(item: RawPolicyItem) -> str:
    """후보 항목을 5대 타겟 도메인(외국인 / 해외진출 / 무료강좌·교육 / 소상공인 / 일반생활)으로 분류합니다."""
    blob = f"{item.title} {item.target_raw} {item.source_name} {item.summary_raw[:300]}"
    if any(kw in blob for kw in FOREIGNER_KEYWORDS):
        return "foreigner"
    if any(kw in blob for kw in GLOBAL_KEYWORDS):
        return "global"
    if any(kw in blob for kw in EDUCATION_KEYWORDS):
        return "education"
    if any(kw in blob for kw in BIZ_KEYWORDS):
        return "biz"
    return "general"

CEREMONIAL_EXCLUDE_KEYWORDS = (
    "장관 동정",
    "차관 동정",
    "인사발령",
    "공모전 수상작",
    "현장 방문",
    "간담회 개최",
    "기념식 개최",
)


def clean_html_text(raw: str) -> str:
    """HTML 태그 및 엔티티를 제거하고 공백을 정리합니다."""
    if not raw:
        return ""
    unescaped = html.unescape(raw)
    no_tags = re.sub(r"<[^>]+>", " ", unescaped)
    normalized = re.sub(r"\s+", " ", no_tags).strip()
    return normalized


def encode_service_key(raw_key: str) -> str:
    """공공데이터포털 Encoding/Decoding 인증키를 모두 안전하게 URL 파라미터화합니다."""
    key = raw_key.strip()
    if "%" in key:
        return key
    return urllib.parse.quote(key, safe="")


def _http_get_text(url: str, timeout: int = 15) -> str:
    def _fetch() -> str:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_bytes = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            return raw_bytes.decode(charset, errors="replace")

    return call_with_exponential_backoff(
        _fetch, max_attempts=3, base_delay_sec=1.0, operation_name="Collector HTTP GET"
    )


def score_life_relevance(
    title: str,
    body: str,
    source_name: str = "",
    target_raw: str = "",
) -> int:
    """제목·본문과 적용 지역(전국 vs 지자체)을 바탕으로 일상생활 밀착도 점수를 계산합니다."""
    combined = f"{title} {body}"
    for skip_word in CEREMONIAL_EXCLUDE_KEYWORDS:
        if skip_word in title:
            return -10
    score = 0
    for kw in LIFE_RELEVANT_KEYWORDS:
        if kw in title:
            score += 3
        elif kw in combined:
            score += 1
    if source_name:
        region = infer_policy_region(source_name, title, target_raw)
        if region == "전국":
            score += 5
        else:
            score -= 2
    return score


def parse_policy_news_response(payload: str) -> list[RawPolicyItem]:
    """문화체육관광부 정책브리핑 정책뉴스 API 응답(XML 또는 JSON)을 파싱합니다."""
    payload_stripped = payload.lstrip()
    if not payload_stripped:
        return []

    items: list[RawPolicyItem] = []

    if payload_stripped.startswith("{") or payload_stripped.startswith("["):
        data = json.loads(payload_stripped)
        # 공공데이터포털 표준 JSON 응답 구조 탐색
        body = (
            data.get("response", {}).get("body", {})
            if isinstance(data, dict)
            else {}
        )
        raw_list = body.get("items", {}).get("item", []) if isinstance(body, dict) else []
        if isinstance(raw_list, dict):
            raw_list = [raw_list]
        for entry in raw_list:
            news_id = str(
                entry.get("NewsItemId")
                or entry.get("newsItemId")
                or entry.get("id")
                or ""
            ).strip()
            title = clean_html_text(str(entry.get("Title") or entry.get("title") or ""))
            contents = clean_html_text(
                str(entry.get("DataContents") or entry.get("contents") or entry.get("SubTitle1") or "")
            )
            minister = clean_html_text(
                str(entry.get("MinisterCode") or entry.get("ministerName") or "대한민국 정책브리핑")
            )
            url = str(
                entry.get("OriginalUrl")
                or entry.get("originalUrl")
                or entry.get("url")
                or "https://www.korea.kr"
            ).strip()
            approve_date = str(entry.get("ApproveDate") or entry.get("approveDate") or "").strip()
            if title and news_id:
                items.append(
                    RawPolicyItem(
                        item_id=f"policynews-{news_id}",
                        source_type="policy_news",
                        source_name=minister or "대한민국 정책브리핑",
                        title=title,
                        summary_raw=contents[:1500],
                        url=url,
                        published_at=approve_date,
                    )
                )
        return items

    # XML 파싱
    root = ET.fromstring(payload_stripped)
    for item_el in root.findall(".//NewsItem") + root.findall(".//item"):
        def _txt(*tags: str) -> str:
            for tag in tags:
                found = item_el.find(tag)
                if found is not None and found.text:
                    return found.text.strip()
            return ""

        news_id = _txt("NewsItemId", "newsItemId", "seq")
        title = clean_html_text(_txt("Title", "title"))
        sub = clean_html_text(_txt("SubTitle1", "SubTitle2", "subTitle"))
        contents = clean_html_text(_txt("DataContents", "contents", "description"))
        summary = f"{sub} {contents}".strip()
        minister = clean_html_text(_txt("MinisterName", "MinisterCode", "deptName")) or "대한민국 정책브리핑"
        url = _txt("OriginalUrl", "originalUrl", "link") or "https://www.korea.kr"
        pub_date = _txt("ApproveDate", "approveDate", "pubDate")

        if title and (news_id or url):
            uid = news_id or urllib.parse.quote(url, safe="")[-40:]
            items.append(
                RawPolicyItem(
                    item_id=f"policynews-{uid}",
                    source_type="policy_news",
                    source_name=minister,
                    title=title,
                    summary_raw=summary[:1500],
                    url=url,
                    published_at=pub_date,
                )
            )
    return items


def parse_subsidy24_response(payload: str) -> list[RawPolicyItem]:
    """행정안전부 보조금24(공공서비스 혜택) JSON 응답을 파싱합니다."""
    data = json.loads(payload)
    rows = data.get("data", []) if isinstance(data, dict) else []
    items: list[RawPolicyItem] = []

    for row in rows:
        svc_id = str(row.get("서비스ID") or "").strip()
        name = clean_html_text(str(row.get("서비스명") or ""))
        purpose = clean_html_text(str(row.get("서비스목적요약") or ""))
        support_detail = clean_html_text(str(row.get("지원내용") or ""))
        target = clean_html_text(str(row.get("지원대상") or ""))
        selection = clean_html_text(str(row.get("선정기준") or ""))
        period = clean_html_text(str(row.get("신청기한") or "상시 또는 공고 확인"))
        method = clean_html_text(str(row.get("신청방법") or ""))
        org = clean_html_text(str(row.get("소관기관명") or "정부24 보조금24"))
        detail_url = str(row.get("상세조회URL") or "https://www.gov.kr").strip()
        updated = str(row.get("수정일시") or row.get("등록일시") or "").strip()

        if not svc_id or not name:
            continue

        combined_summary = " / ".join(
            part for part in [purpose, f"지원내용: {support_detail}", f"신청방법: {method}"] if part
        )
        combined_target = " / ".join(part for part in [target, selection] if part)

        items.append(
            RawPolicyItem(
                item_id=f"gov24-{svc_id}",
                source_type="subsidy24",
                source_name=org,
                title=name,
                summary_raw=combined_summary[:1500],
                target_raw=combined_target[:600],
                period_raw=period[:200],
                url=detail_url,
                published_at=updated,
            )
        )
    return items


def parse_law_search_response(payload: str) -> list[RawPolicyItem]:
    """법제처 국가법령정보 시행예정/현행법령 XML 응답을 파싱합니다."""
    payload_stripped = payload.lstrip()
    if not payload_stripped.startswith("<"):
        return []
    root = ET.fromstring(payload_stripped)
    items: list[RawPolicyItem] = []
    for law_el in root.findall(".//law"):
        def _txt(tag: str) -> str:
            el = law_el.find(tag)
            return el.text.strip() if el is not None and el.text else ""

        mst = _txt("법령일련번호") or _txt("법령ID")
        law_name = _txt("법령명한글")
        dept = _txt("소관부처명") or "법제처 국가법령정보센터"
        ef_date = _txt("시행일자")
        rev_type = _txt("제개정구분명")
        law_type = _txt("법령구분명")
        link_path = _txt("법령상세링크")
        full_url = (
            f"https://www.law.go.kr{link_path}"
            if link_path.startswith("/")
            else "https://www.law.go.kr"
        )
        if mst and law_name:
            formatted_ef = (
                f"{ef_date[:4]}.{ef_date[4:6]}.{ef_date[6:8]}"
                if len(ef_date) == 8
                else ef_date
            )
            items.append(
                RawPolicyItem(
                    item_id=f"law-{mst}-{ef_date}",
                    source_type="law",
                    source_name=dept,
                    title=f"[{rev_type or '시행법령'}] {law_name} ({formatted_ef} 시행)",
                    summary_raw=(
                        f"{dept} 소관 {law_type} '{law_name}'({rev_type})이(가) "
                        f"{formatted_ef}부터 시행됩니다. 세부 개정 조문과 신구법 비교는 국가법령정보센터 원문에서 확인할 수 있습니다."
                    ),
                    period_raw=f"시행일: {formatted_ef}",
                    url=full_url,
                    published_at=ef_date,
                )
            )
    return items


def parse_rss_feed(payload: str, source_label: str) -> list[RawPolicyItem]:
    """표준 RSS 2.0 XML 피드를 파싱합니다 (부처 보도자료 보조 수집용)."""
    payload_stripped = payload.lstrip()
    if not payload_stripped.startswith("<"):
        return []
    root = ET.fromstring(payload_stripped)
    items: list[RawPolicyItem] = []
    for item_el in root.findall(".//channel/item"):
        title = clean_html_text(item_el.findtext("title") or "")
        link = (item_el.findtext("link") or "").strip()
        desc = clean_html_text(item_el.findtext("description") or "")
        pub_date = (item_el.findtext("pubDate") or "").strip()
        guid = (item_el.findtext("guid") or link).strip()
        if title and guid:
            safe_id = re.sub(r"[^a-zA-Z0-9_-]", "", guid[-36:]) or str(abs(hash(guid)))
            items.append(
                RawPolicyItem(
                    item_id=f"rss-{safe_id}",
                    source_type="policy_news",
                    source_name=source_label,
                    title=title,
                    summary_raw=desc[:1500],
                    url=link or "https://www.korea.kr",
                    published_at=pub_date,
                )
            )
    return items


def load_seasonal_items(
    target_date: date,
    calendar_path: Path = SEASONAL_CALENDAR_PATH,
) -> list[RawPolicyItem]:
    """해당 월에 꼭 챙겨야 할 세무·바우처·생활법령 캘린더 항목을 로드합니다."""
    if not calendar_path.exists():
        return []
    entries = json.loads(calendar_path.read_text(encoding="utf-8"))
    results: list[RawPolicyItem] = []
    for entry in entries:
        months = entry.get("months", [])
        if target_date.month in months:
            slug = entry["slug"]
            results.append(
                RawPolicyItem(
                    item_id=f"seasonal-{target_date.year}-{slug}",
                    source_type="seasonal_calendar",
                    source_name=entry["source_name"],
                    title=entry["title"],
                    summary_raw=entry["summary_raw"],
                    target_raw=entry.get("target_raw", ""),
                    period_raw=entry.get("period_raw", ""),
                    url=entry.get("url", "https://www.gov.kr"),
                    published_at=target_date.isoformat(),
                )
            )
    return results


def collect_live_items(
    config: AppConfig,
    seen_ids: set[str],
    target_date: date,
) -> list[RawPolicyItem]:
    """설정된 공식 Open API들과 부처 RSS, 월별 세무 캘린더에서 미발행 신규 후보를 수집합니다."""
    candidates: list[RawPolicyItem] = []

    # 1. 공공데이터포털 API (정책브리핑 보도자료 + 보조금24)
    if config.data_go_kr_api_key:
        encoded_key = encode_service_key(config.data_go_kr_api_key)

        # 1-A. 문화체육관광부 정책브리핑 정책뉴스 API (전 부처 보도자료 60건 스캔)
        policy_url = (
            "https://apis.data.go.kr/1371000/policyNewsService2/policyNewsList2"
            f"?serviceKey={encoded_key}&pageNo=1&numOfRows=60"
        )
        try:
            xml_or_json = _http_get_text(policy_url)
            parsed = parse_policy_news_response(xml_or_json)
            logger.info("정책브리핑 API 수집 성공: %d건", len(parsed))
            candidates.extend(parsed)
        except Exception as exc:
            logger.warning("정책브리핑 API 호출 실패 (다음 소스로 계속 진행): %s", exc)

        # 1-B. 행정안전부 보조금24 API (일반 혜택 + 소상공인·무료강좌·외국인·해외 타겟 검색 병행)
        gov24_queries = [
            ("보조금24 일반", f"?serviceKey={encoded_key}&page=1&perPage=50&returnType=JSON"),
        ]
        for kw_label, kw in (
            ("소상공인", "소상공인"),
            ("무료강좌·교육", "교육"),
            ("평생학습·훈련", "학습"),
            ("국내외국인", "외국인"),
            ("해외진출", "해외"),
        ):
            cond_param = urllib.parse.quote("cond[서비스명::LIKE]", safe="")
            kw_encoded = urllib.parse.quote(kw, safe="")
            gov24_queries.append(
                (
                    f"보조금24({kw_label})",
                    f"?serviceKey={encoded_key}&page=1&perPage=15&returnType=JSON&{cond_param}={kw_encoded}",
                )
            )

        for q_label, q_str in gov24_queries:
            gov24_url = f"https://api.odcloud.kr/api/gov24/v3/serviceList{q_str}"
            try:
                gov24_json = _http_get_text(gov24_url)
                parsed_gov24 = parse_subsidy24_response(gov24_json)
                logger.info("%s API 수집 성공: %d건", q_label, len(parsed_gov24))
                candidates.extend(parsed_gov24)
            except Exception as exc:
                logger.warning("%s API 호출 실패 (다음 소스로 계속 진행): %s", q_label, exc)
    else:
        logger.info("DATA_GO_KR_API_KEY 미설정: 부처 공식 RSS 및 시즌 세무 캘린더를 우선 탐색합니다.")

    # 2. 법제처 국가법령정보 API (선택적 OC 설정 시 가동)
    if config.law_go_kr_oc:
        start_ef = (target_date - timedelta(days=2)).strftime("%Y%m%d")
        end_ef = (target_date + timedelta(days=14)).strftime("%Y%m%d")
        law_url = (
            "https://www.law.go.kr/DRF/lawSearch.do"
            f"?OC={urllib.parse.quote(config.law_go_kr_oc)}&target=eflaw&type=XML"
            f"&efYd={start_ef}~{end_ef}&display=20"
        )
        try:
            law_xml = _http_get_text(law_url)
            parsed_laws = parse_law_search_response(law_xml)
            logger.info("법제처 시행법령 API 수집 성공: %d건", len(parsed_laws))
            candidates.extend(parsed_laws)
        except Exception as exc:
            logger.warning("법제처 API 호출 실패: %s", exc)

    # 3. 부처 공식 보도자료 RSS 보조 수집 (행정안전부 등 공개 RSS)
    ministry_rss_feeds = [
        ("행정안전부 보도자료", "https://www.mois.go.kr/gpms/view/jsp/rss/rss.jsp?ctxCd=1012"),
    ]
    for label, rss_url in ministry_rss_feeds:
        try:
            rss_xml = _http_get_text(rss_url, timeout=10)
            rss_items = parse_rss_feed(rss_xml, label)
            logger.info("%s RSS 수집 성공: %d건", label, len(rss_items))
            candidates.extend(rss_items)
        except Exception as exc:
            logger.debug("%s RSS 호출 건너뜀: %s", label, exc)

    # 4. 이달의 필수 세무·바우처·생활법령 캘린더 보충
    seasonal_items = load_seasonal_items(target_date)
    candidates.extend(seasonal_items)

    # 중복 제거 및 생활밀착도 점수순 정렬
    fresh_items: list[tuple[int, RawPolicyItem]] = []
    seen_in_batch: set[str] = set()
    for item in candidates:
        if item.item_id in seen_ids or item.item_id in seen_in_batch:
            continue
        seen_in_batch.add(item.item_id)
        relevance = score_life_relevance(
            item.title, item.summary_raw, item.source_name, item.target_raw
        )
        if relevance < 0:
            continue
        # 시즌 세무·무료강좌 캘린더는 신규 API 뉴스가 충분할 때는 보조로, 부족할 때는 든든한 백업으로 작동
        if item.source_type == "seasonal_calendar":
            relevance = min(relevance, 6)
        fresh_items.append((relevance, item))

    fresh_items.sort(key=lambda pair: pair[0], reverse=True)

    # 도메인 균형 쿼터 선별 + 전국 공통 정책 우선 배정 (특정 지자체 한정 항목은 전체 후보 중 최대 2건까지만 허용)
    buckets: dict[str, list[RawPolicyItem]] = {
        "general": [],
        "biz": [],
        "education": [],
        "foreigner": [],
        "global": [],
    }
    for _, item in fresh_items:
        buckets[classify_domain_bucket(item)].append(item)

    balanced: list[RawPolicyItem] = []
    picked_ids: set[str] = set()
    local_count = 0
    max_local_candidates = 2

    def _try_pick(candidate: RawPolicyItem) -> bool:
        nonlocal local_count
        if candidate.item_id in picked_ids:
            return False
        is_local = (
            infer_policy_region(candidate.source_name, candidate.title, candidate.target_raw)
            != "전국"
        )
        if is_local and local_count >= max_local_candidates:
            return False
        balanced.append(candidate)
        picked_ids.add(candidate.item_id)
        if is_local:
            local_count += 1
        return True

    domain_quotas = (
        ("general", 5),
        ("education", 4),
        ("biz", 3),
        ("foreigner", 3),
        ("global", 3),
    )
    for domain_key, quota in domain_quotas:
        added_in_domain = 0
        for item in buckets[domain_key]:
            if added_in_domain >= quota:
                break
            if _try_pick(item):
                added_in_domain += 1

    # 남은 슬롯(최대 18건)은 전체 점수 상위 항목으로 보충
    for _, item in fresh_items:
        if len(balanced) >= 18:
            break
        _try_pick(item)

    return balanced


def collect_demo_items(target_date: date) -> list[RawPolicyItem]:
    """API 키 없이 로컬·CI 동작을 즉시 검증할 수 있는 데모용 샘플 원문 데이터."""
    ds = target_date.isoformat()
    return [
        RawPolicyItem(
            item_id=f"demo-{ds}-yearend-preview",
            source_type="policy_news",
            source_name="국세청 홈택스",
            title="2026년 귀속 연말정산 미리보기 서비스 개통 및 연말 절세 점검 안내",
            summary_raw=(
                "국세청은 근로자가 올해 1월부터 9월까지 사용한 신용·체크카드 내역을 바탕으로 연말정산 예상 세액을 미리 계산해 볼 수 있는 "
                "'연말정산 미리보기' 서비스를 홈택스에서 제공합니다. 신용·체크카드 소득공제는 총급여액의 25%를 초과해 사용한 금액부터 적용되며, "
                "신용카드는 15%, 체크카드·현금영수증·도서·공연·박물관 사용분은 30%, 전통시장·대중교통 사용분은 40% 공제율이 적용됩니다. "
                "또한 연금저축과 개인형 퇴직연금(IRP)을 합쳐 연 최대 900만 원까지 세액공제 대상이 됩니다."
            ),
            target_raw="근로소득이 있는 직장인 전체",
            period_raw="연말(12월 31일) 이전 지출 및 납입분까지 2026년 귀속 반영",
            url="https://www.hometax.go.kr",
            published_at=ds,
        ),
        RawPolicyItem(
            item_id=f"demo-{ds}-dividend-separate-tax",
            source_type="law",
            source_name="재정경제부",
            title="고배당 상장기업 배당소득 분리과세 특례 요건 및 투자자 유의사항",
            summary_raw=(
                "현금배당액이 감소하지 않고 배당성향 등 법정 기준을 충족한 고배당 상장법인으로부터 거주자가 지급받는 배당소득에 대해 "
                "종합소득 과세표준(이자·배당 합계 연 2,000만 원 초과 시 금융소득종합과세)에 합산하지 않고 분리과세를 적용받을 수 있는 제도가 시행 중입니다. "
                "연말 배당 기준일 전 보유 상장주식이 고배당 기업 공시 요건에 해당하는지 점검하면 세 부담을 낮출 수 있습니다."
            ),
            target_raw="국내 고배당 상장주식 개인 투자자",
            period_raw="결산 배당 기준일 전 보유 여부 및 기업 공시 확인",
            url="https://www.korea.kr",
            published_at=ds,
        ),
        RawPolicyItem(
            item_id=f"demo-{ds}-year-end-voucher",
            source_type="subsidy24",
            source_name="정부24 보조금24",
            title="연말 미사용 잔액 자동 소멸 바우처(문화누리카드·청년문화예술패스) 사용 마감 안내",
            summary_raw=(
                "문화누리카드(통합문화이용권) 및 청년문화예술패스 등 당해 연도 예산으로 지급된 정부 바우처는 매년 12월 31일 자정이 지나면 "
                "남은 지원금 잔액이 다음 해로 이월되거나 현금으로 환급되지 않고 전액 국고로 자동 반납됩니다. "
                "대상자는 정부24(보조금24) 및 각 바우처 누리집에서 미사용 잔액과 사용 가능 가맹점을 확인해 연내 소진해야 합니다."
            ),
            target_raw="문화누리카드, 청년문화예술패스 등 정부 바우처 수혜자",
            period_raw="2026년 12월 31일 23:59 사용 마감",
            url="https://www.gov.kr",
            published_at=ds,
        ),
        RawPolicyItem(
            item_id=f"demo-{ds}-biz-yellow-umbrella",
            source_type="subsidy24",
            source_name="중소벤처기업부·중소기업중앙회",
            title="소상공인 노란우산공제 연내 부금 납입 및 최대 600만 원 소득공제 점검",
            summary_raw=(
                "개인사업자 및 소기업 대표자가 가입하는 노란우산공제는 연간 납입 부금에 대해 사업소득 구간별로 연 최대 200만 원부터 "
                "600만 원까지 소득공제 혜택을 제공합니다. 올해 귀속분 소득공제를 받으려면 12월 31일 이전에 가입 및 부금 납입을 마쳐야 합니다."
            ),
            target_raw="전국 소상공인·자영업자 및 소기업 대표자",
            period_raw="2026년 12월 31일 이전 납입분 반영",
            url="https://www.8899.or.kr",
            published_at=ds,
        ),
        RawPolicyItem(
            item_id=f"demo-{ds}-foreigner-and-global",
            source_type="policy_news",
            source_name="법무부 하이코리아 / 한국산업인력공단 월드잡플러스",
            title="국내 체류 외국인 전입 15일 내 신고 의무 및 청년 해외취업정착지원금 사전 구직등록 안내",
            summary_raw=(
                "국내 거주 등록외국인이 이사 등으로 체류지를 변경한 경우 전입일로부터 15일 이내에 시·군·구청 또는 하이코리아에서 체류지 변경신고를 해야 과태료를 막을 수 있습니다. "
                "한편 해외취업을 준비하는 만 34세 이하 대한민국 청년은 근로계약 체결 전 월드잡플러스에 사전 구직등록을 완료해야 해외취업정착지원금 신청 자격이 부여됩니다."
            ),
            target_raw="국내 거주 등록외국인 및 해외취업 희망 대한민국 청년",
            period_raw="체류지 변경 후 15일 이내 / 해외 근로계약 전 사전 등록",
            url="https://www.hikorea.go.kr",
            published_at=ds,
        ),
        RawPolicyItem(
            item_id=f"demo-{ds}-free-course-kmooc-hrd",
            source_type="subsidy24",
            source_name="고용노동부 고용24 · 교육부 K-MOOC",
            title="국민내일배움카드 K-Digital AI 국비 무료강좌 및 K-MOOC 대학 명강의 상시 수강 안내",
            summary_raw=(
                "구직자·직장인·자영업자 누구나 신청 가능한 국민내일배움카드를 발급받으면 5년간 기본 300만 원에서 최대 500만 원 한도 내에서 "
                "AI·데이터·세무회계·자격증 실무 과정을 국비지원으로 수강할 수 있으며, K-Digital 기초역량훈련 과정도 온라인으로 편리하게 이용할 수 있습니다. "
                "또한 국가평생교육진흥원 케이무크(K-MOOC)에서는 회원가입만으로 국내 주요 대학의 인문·경제·외국어·IT 명강의를 100% 무료로 수강하고 이수증을 발급받을 수 있습니다."
            ),
            target_raw="직무 역량 강화 및 평생학습을 희망하는 국민 누구나 (재직자·구직자·자영업자·대학생)",
            period_raw="연중 상시 신청 및 기수별 개강 일정 확인",
            url="https://www.work24.go.kr",
            published_at=ds,
        ),
    ]
