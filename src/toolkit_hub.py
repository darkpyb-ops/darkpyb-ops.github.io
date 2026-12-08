"""잠자는 내 돈(미환급금) 통합 조회 · 1~12월 연간 세무/혜택 캘린더 · 고향사랑기부제 & 강원·인제 워케이션 허브."""

from __future__ import annotations

import calendar
import html
import json
from dataclasses import dataclass
from datetime import date

from src.config import SEASONAL_CALENDAR_PATH
from src.models import infer_policy_region


@dataclass(frozen=True)
class OfficialRefundPortal:
    code: str
    badge: str
    title: str
    agency: str
    summary: str
    menu_path: str
    caution: str
    url: str


OFFICIAL_REFUND_PORTALS: tuple[OfficialRefundPortal, ...] = (
    OfficialRefundPortal(
        code="01",
        badge="5년 경과 시 국고 귀속",
        title="국세 미수령 환급금 통합 조회",
        agency="국세청 홈택스 (Hometax)",
        summary="종합소득세(3.3% 원천징수 포함), 근로·자녀장려금, 부가가치세 경정 등으로 발생했으나 찾아가지 않은 국세 환급금을 수수료 없이 조회하고 본인 계좌로 입금받습니다.",
        menu_path="홈택스 접속 → 납부·고지·환급 → 국세환급금 찾기",
        caution="지급결정일로부터 5년이 지나면 국고로 귀속되므로 연 1회 이상 확인 권장",
        url="https://www.hometax.go.kr",
    ),
    OfficialRefundPortal(
        code="02",
        badge="수수료 0원 · 즉시 입금",
        title="지방세 미환급금 조회·신청",
        agency="행정안전부 위택스 (Wetax)",
        summary="자동차세 1월 연납 후 차량 매매·폐차로 남은 일할 계산 환급금, 국세(종합소득세) 경정에 따른 지방소득세 환급분 등을 전국 통합 조회합니다.",
        menu_path="위택스 접속 → 환급신청 → 지방세 미환급금 조회",
        caution="환급 계좌를 미리 등록해 두면 추후 지방세 환급 발생 시 별도 신청 없이 자동 입금",
        url="https://www.wetax.go.kr",
    ),
    OfficialRefundPortal(
        code="03",
        badge="3년 소멸시효 유의",
        title="건강보험 본인부담상한액 초과금 · 과오납 환급",
        agency="국민건강보험공단",
        summary="1년간 병·의원 건강보험 급여 본인부담금 합계가 소득구간별 본인부담상한액을 초과했을 때 돌려받는 환급금과 이중·착오 납부 보험료를 신청합니다.",
        menu_path="국민건강보험 누리집 / The건강보험 앱 → 민원여기요 → 환급금(지원금) 조회/신청",
        caution="환급 신청 안내문 수령 후 3년 이내 미신청 시 소멸시효가 완성될 수 있음",
        url="https://www.nhis.or.kr",
    ),
    OfficialRefundPortal(
        code="04",
        badge="은행·보험·우체국 원스톱",
        title="휴면예금 · 휴면보험금 통합 조회 ('휴면예금 찾아줌')",
        agency="서민금융진흥원",
        summary="오래전 거래가 끊긴 은행 예·적금, 보험사 미수령 해약환급금·만기보험금, 우체국 휴면예금을 한 번의 본인인증으로 일괄 조회하고 내 계좌로 즉시 지급받습니다.",
        menu_path="휴면예금 찾아줌 접속 → 휴면예금 조회하기 → 본인 계좌 입금 신청 (1,000만 원 이하 24시간)",
        caution="문자 메시지로 오는 출처 불명 환급 링크는 피싱 위험이 있으니 반드시 공식 포털 직접 접속",
        url="https://sleepmoney.kinfa.or.kr",
    ),
    OfficialRefundPortal(
        code="05",
        badge="1포인트 = 1원 실시간 현금화",
        title="전 카드사 숨은 포인트 통합 조회 & 계좌 입금",
        agency="여신금융협회 카드포인트 통합조회",
        summary="보유 중인 모든 신용·체크카드사의 잔여 포인트와 소멸 예정 포인트를 한 화면에서 확인하고, 1포인트당 1원씩 본인 명의 은행 계좌로 실시간 현금 입금합니다.",
        menu_path="카드포인트 통합조회 접속 → 통합조회·계좌입금 → 입금 요청 금액 입력",
        caution="카드포인트는 통상 적립 후 5년 경과 시 월 단위로 자동 소멸",
        url="https://www.cardpoint.or.kr",
    ),
    OfficialRefundPortal(
        code="06",
        badge="통신 3사 · 유선방송 통합",
        title="통신사 미환급액 조회 ('스마트초이스')",
        agency="한국통신사업자연합회 (KTOA)",
        summary="휴대폰 번호이동·해지 또는 유선 인터넷 해지 과정에서 정산 후 남은 요금 과납금과 단말기 할부보증보험료 미환급액을 무료로 조회·환급 신청합니다.",
        menu_path="스마트초이스 접속 → 환급/혜택 → 통신 미환급액 조회",
        caution="회원가입 없이 성명·주민등록번호 및 통신사 선택만으로 즉시 조회 가능 (평일 09:00~20:00)",
        url="https://www.smartchoice.or.kr",
    ),
)


MONTHLY_DEADLINE_HIGHLIGHTS: dict[int, tuple[str, str]] = {
    1: ("1월 절세 마감", "자동차세 1월 연납 최대 공제 · 연말정산 간소화 개통 · 간이과세 부가세 신고"),
    2: ("2월 필수 점검", "연말정산 서류 최종 제출 · 은퇴 부모님 건보 피부양자 점검 · 강원생활도민증 발급"),
    3: ("3월 신청 체크", "초·중·고 교육급여 바우처 · 국민내일배움카드 국비강좌 · 미환급금 시효 점검"),
    4: ("4월 세무·워케이션", "제1기 부가가치세 예정신고 · 봄 시즌 강원·인제 워케이션 숙박 지원 점검"),
    5: ("5월 환급 필수", "종합소득세 확정신고(프리랜서 3.3% 환급) · 근로·자녀장려금 정기신청 마감"),
    6: ("6월 제도·환급", "전월세 임대차 신고제 점검 · 상반기 국세·건보 미환급금 및 카드포인트 현금화"),
    7: ("7월 세무 마감", "재산세(주택 1기분·건축물) 납부 기한 · 제1기 부가가치세 확정신고"),
    8: ("8월 세무·무료강좌", "주민세(개인분·사업소분) 납부 · 2학기 대학 명강의 K-MOOC 무료 수강 신청"),
    9: ("9월 신청 마감", "상반기분 근로장려금 반기신청 · 주택 2기분·토지 재산세 납부 기한"),
    10: ("10월 세무·체류", "제2기 부가가치세 예정신고 · 가을 강원·인제 워케이션 & 도민증 영수증 캐시백"),
    11: ("11월 절세 시뮬레이션", "홈택스 연말정산 미리보기 개통 · 고향사랑기부제·노란우산 소득공제 한도 점검"),
    12: ("12월 절세·소멸 막차", "고향사랑기부제 10만 원 전액공제(+3만 원 답례품) · 연금저축·IRP · 미환급금 조회"),
}


def render_hub_duo_banners(today_kst: date) -> str:
    """메인 페이지 히어로 하단에 배치할 2열 컴팩트 허브 배너(이번 달 마감 D-Day + 영문 외국인 가이드)."""
    last_day = calendar.monthrange(today_kst.year, today_kst.month)[1]
    days_left = max(0, last_day - today_kst.day)
    dday_str = "D-DAY" if days_left == 0 else f"D-{days_left}"
    label, desc = MONTHLY_DEADLINE_HIGHLIGHTS.get(
        today_kst.month, MONTHLY_DEADLINE_HIGHLIGHTS[12]
    )

    return f"""
        <div class="hub-duo-grid">
          <a class="hub-banner-card hub-banner-toolkit" href="toolkit.html">
            <div class="hub-banner-top">
              <span class="expat-pill" id="live-month-dday">{today_kst.month}월 마감 {dday_str}</span>
              <span class="hub-banner-kicker" id="live-month-label">{html.escape(label)}</span>
              <span class="expat-spotlight-cta">환급·달력 열기 &#8599;</span>
            </div>
            <div class="hub-banner-title" id="live-month-desc">{html.escape(desc)}</div>
          </a>
          <a class="hub-banner-card hub-banner-expat" href="foreigners.html">
            <div class="hub-banner-top">
              <span class="expat-pill expat-pill-ink">English Guide</span>
              <span class="hub-banner-kicker">2026 KOREA &middot; TRAVEL &amp; BENEFITS</span>
              <span class="expat-spotlight-cta">VIEW IN ENGLISH &#8599;</span>
            </div>
            <div class="hub-banner-title">Korea Travel Hotspots (Seoul·Gangwon·Ganghwa), Visa Subsidies, F-1-D Nomad Visa &amp; Tax Cuts</div>
          </a>
        </div>
    """


def _load_calendar_entries() -> list[dict]:
    if not SEASONAL_CALENDAR_PATH.exists():
        return []
    try:
        raw = json.loads(SEASONAL_CALENDAR_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, list) else []
    except Exception:
        return []


def render_toolkit_hub_body(today_kst: date) -> str:
    """잠자는 내 돈 6대 통합 조회 + 1~12월 연간 세무/혜택 달력 + 고향사랑기부제 & 강원·인제 워케이션 허브 본문."""
    cur_month = today_kst.month
    last_day = calendar.monthrange(today_kst.year, cur_month)[1]
    days_left = max(0, last_day - today_kst.day)
    dday_str = "D-DAY" if days_left == 0 else f"D-{days_left}"

    # 1. 6대 미환급금 카드 HTML
    refund_cards_html = "\n".join(
        f"""
        <article class="refund-card">
          <div class="refund-card-head">
            <span class="refund-num">{p.code}</span>
            <span class="refund-badge">{html.escape(p.badge)}</span>
          </div>
          <h3 class="refund-title">{html.escape(p.title)}</h3>
          <p class="refund-agency">{html.escape(p.agency)}</p>
          <p class="refund-summary">{html.escape(p.summary)}</p>
          <div class="refund-meta-box">
            <div><strong>조회 경로:</strong> {html.escape(p.menu_path)}</div>
            <div class="refund-caution"><strong>체크 포인트:</strong> {html.escape(p.caution)}</div>
          </div>
          <a class="source-btn refund-cta-btn" href="{html.escape(p.url)}" target="_blank" rel="noopener noreferrer">
            수수료 0원 공식 조회 바로가기 &#8599;
          </a>
        </article>
        """
        for p in OFFICIAL_REFUND_PORTALS
    )

    # 2. 1~12월 캘린더 버튼 & 항목 HTML
    entries = _load_calendar_entries()
    month_buttons_parts = []
    for m in range(1, 13):
        is_cur = m == cur_month
        active_cls = " active" if is_cur else ""
        cur_dot = '<span class="cal-now-dot" title="이번 달"></span>' if is_cur else ""
        month_buttons_parts.append(
            f'<button class="cal-month-btn{active_cls}" type="button" data-cal-month="{m}">{cur_dot}{m}월</button>'
        )
    month_buttons_parts.append(
        '<button class="cal-month-btn" type="button" data-cal-month="ALL">연중 전체</button>'
    )
    month_buttons_html = "\n".join(month_buttons_parts)

    cal_cards_parts: list[str] = []
    for idx, entry in enumerate(entries, start=1):
        months_list = entry.get("months", [])
        if not isinstance(months_list, list) or not months_list:
            continue
        months_csv = ",".join(str(int(m)) for m in months_list)
        months_badge_text = (
            "연중 수시"
            if len(months_list) >= 6
            else " · ".join(f"{int(m)}월" for m in months_list)
        )
        title = str(entry.get("title", ""))
        src_name = str(entry.get("source_name", ""))
        summary_raw = str(entry.get("summary_raw", ""))
        target_raw = str(entry.get("target_raw", ""))
        period_raw = str(entry.get("period_raw", ""))
        url = str(entry.get("url", "https://www.gov.kr"))
        region = infer_policy_region(src_name, title, target_raw)
        region_badge = (
            '<span class="region-badge region-national">전국 공통</span>'
            if region == "전국"
            else f'<span class="region-badge region-local">지역 · {html.escape(region)}</span>'
        )
        hidden_cls = "" if cur_month in months_list else " hidden"

        cal_cards_parts.append(
            f"""
        <article class="briefing-card{hidden_cls}" data-cal-card="1" data-cal-months="{months_csv}">
          <button class="card-summary-trigger" type="button" aria-expanded="false">
            <span class="card-index-col">{idx:02d}</span>
            <div class="card-summary-main">
              <div class="card-meta-row">
                {region_badge}
                <span class="cat-badge"><span class="cat-code">MONTH</span>{html.escape(months_badge_text)}</span>
                <span class="date-mono-tag">{html.escape(period_raw)}</span>
              </div>
              <h3 class="card-headline">{html.escape(title)}</h3>
              <p class="card-preview-line">{html.escape(summary_raw)}</p>
            </div>
            <span class="card-plus-btn" aria-hidden="true">
              <svg class="plus-svg" width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round">
                <path d="M7 1.5v11M1.5 7h11" />
              </svg>
            </span>
          </button>
          <div class="card-detail-panel">
            <div class="card-detail-inner">
              <div class="card-detail-body">
                <div class="dossier-lead">
                  <span class="dossier-kicker">CHECKLIST SUMMARY</span>
                  <p class="dossier-summary-text">{html.escape(summary_raw)}</p>
                </div>
                <div class="dossier-grid">
                  <div class="dossier-col">
                    <div class="dossier-title">01 / 적용 대상</div>
                    <p>{html.escape(target_raw)}</p>
                  </div>
                  <div class="dossier-meta-stack">
                    <div class="dossier-col">
                      <div class="dossier-title">02 / 신청·납부 기한</div>
                      <p>{html.escape(period_raw)}</p>
                    </div>
                  </div>
                </div>
                <div class="card-footer">
                  <span class="source-agency">OFFICIAL &middot; {html.escape(src_name)}</span>
                  <a class="source-btn" href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">
                    공식 포털 바로가기 &#8599;
                  </a>
                </div>
              </div>
            </div>
          </div>
        </article>
            """
        )

    cal_cards_html = "\n".join(cal_cards_parts)
    cur_month_count = sum(
        1 for e in entries if isinstance(e.get("months"), list) and cur_month in e["months"]
    )

    return f"""
    <section class="hero-stage" id="hero-stage">
      <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
      <div class="hero-grain" aria-hidden="true"></div>
      <div class="hero-content">
        <div class="hero-hud-bar">
          <span class="hero-live-badge"><span class="pulse-dot"></span>ZERO-FEE OFFICIAL TOOLKIT &middot; {cur_month}월 마감 {dday_str}</span>
          <span class="hero-clock" id="live-kst-clock" aria-hidden="true">SEOUL 07:17:00 KST</span>
        </div>
        <div class="hero-grid">
          <div>
            <p class="hero-kicker">Unclaimed Refunds, Annual Tax Calendar &amp; Gangwon Special</p>
            <h1 class="issue-main-title">잠자는 내 돈 통합 조회 &amp; 1~12월 세금·혜택 달력</h1>
            <p class="issue-opening-note">
              민간 대행 수수료 없이 <strong>정부·공공기관 공식 포털 6곳</strong>에서 숨은 환급금을 5분 만에 찾고,
              매달 놓치면 손해 보는 <strong>세금·장려금 일정</strong>과 <strong>고향사랑기부제(13만 원 혜택)·강원 인제 워케이션</strong>까지 한곳에서 점검하세요.
            </p>
          </div>
          <aside class="hero-spec-card">
            <p class="spec-label">QUICK JUMP</p>
            <div class="spec-rows">
              <a class="spec-row" href="#section-refunds"><span class="spec-key">01 · 잠자는 내 돈 조회</span><span class="spec-val">6 PORTALS &darr;</span></a>
              <a class="spec-row" href="#section-calendar"><span class="spec-key">02 · 1~12월 연간 달력</span><span class="spec-val">{len(entries):02d} SCHEDULES &darr;</span></a>
              <a class="spec-row" href="#section-special"><span class="spec-key">03 · 고향사랑 &amp; 인제 워케이션</span><span class="spec-val">130% BENEFIT &darr;</span></a>
            </div>
            <a class="hero-cta-pill" href="#section-refunds">
              <span>미환급금 5분 조회부터 시작</span>
              <span aria-hidden="true">&darr;</span>
            </a>
          </aside>
        </div>
      </div>
    </section>

    <div class="section-divider" id="section-refunds" style="margin-top:12px;">
      <h2>01 · 잠자는 내 돈(미환급금) 5분 통합 조회</h2>
      <span class="count-readout">100% 무료 공식 포털</span>
    </div>
    <p style="margin:-10px 0 22px;font-size:0.9rem;color:var(--ink-secondary);">
      유료 환급 대행 앱에 수수료(10~20%)를 낼 필요 없이 아래 <strong>정부·공공기관 공식 누리집 6곳</strong>에서 본인인증만으로 즉시 계좌 입금을 신청할 수 있습니다.
    </p>

    <section class="refund-grid" data-reveal>
      {refund_cards_html}
    </section>

    <div class="section-divider" id="section-calendar">
      <h2>02 · 1~12월 세금·지원금 연간 캘린더</h2>
      <span class="count-readout" id="cal-count-readout">{cur_month_count:02d} ITEMS IN {cur_month}월</span>
    </div>

    <section class="command-console" aria-label="월별 세무 및 정책 일정 선택">
      <div class="cal-month-bar" id="cal-month-bar" data-default-month="{cur_month}">
        {month_buttons_html}
      </div>
    </section>

    <div class="feed-header-row">
      <div class="feed-header-left">
        <span class="section-mono-title" id="cal-active-heading">{cur_month}월 필수 체크리스트</span>
        <span class="feed-hint">항목을 클릭하면 대상자와 공식 신청 링크가 펼쳐집니다</span>
      </div>
      <div class="feed-header-right">
        <button class="expand-all-btn" id="toggle-all-cards-btn" type="button">전체 펼치기 +</button>
      </div>
    </div>

    <section class="ledger-feed" id="calendar-ledger-feed">
      {cal_cards_html}
    </section>

    <div class="section-divider" id="section-special" data-reveal>
      <h2>03 · 고향사랑기부제 13만 원 공식 &amp; 강원·인제 워케이션</h2>
      <span class="count-readout">SEASONAL &amp; LOCAL SPECIAL</span>
    </div>

    <section class="refund-grid refund-grid-duo" data-reveal>
      <article class="refund-card">
        <div class="refund-card-head">
          <span class="refund-num">SPECIAL A</span>
          <span class="refund-badge">내 부담 0원 + 3만 원 답례품 이득</span>
        </div>
        <h3 class="refund-title">고향사랑기부제 ‘10만 원 → 13만 원 혜택’ 완벽 정리</h3>
        <p class="refund-agency">행정안전부 고향사랑e음 (매년 12월 31일 23:30 마감)</p>
        <p class="refund-summary">
          본인 주민등록상 주소지가 아닌 지자체(예: 강원특별자치도 인제군 등)에 <strong>10만 원을 기부하면 연말정산·종합소득세에서 10만 원 전액(100%) 세액공제</strong>를 받고,
          동시에 <strong>3만 원 상당(30%) 지역 답례품 포인트</strong>를 즉시 받아 실질 13만 원 혜택을 챙길 수 있습니다.
        </p>
        <div class="refund-meta-box">
          <div><strong>구간별 세액공제율:</strong> 10만 원 이하 <strong>100%</strong> · 10만 원 초과~20만 원 이하 <strong>44%</strong> · 20만 원 초과~2,000만 원 한도 <strong>16.5%</strong></div>
          <div><strong>추천 활용법:</strong> 인제 황태·오미자·잣·한우 등 지역 특산품 또는 인제사랑상품권·관광 체험권 답례품 선택 시 워케이션·여행 경비까지 절약 가능</div>
          <div class="refund-caution"><strong>주의사항:</strong> 결정세액이 0원인 경우 세액공제 환급이 없으므로 본인 납부세액 유무를 먼저 확인하세요.</div>
        </div>
        <a class="source-btn refund-cta-btn" href="https://www.ilovegohyang.go.kr" target="_blank" rel="noopener noreferrer">
          고향사랑e음 공식 누리집 열기 &#8599;
        </a>
      </article>

      <article class="refund-card">
        <div class="refund-card-head">
          <span class="refund-num">SPECIAL B</span>
          <span class="refund-badge">주중 숙박·오피스 지원 + 도민 할인</span>
        </div>
        <h3 class="refund-title">강원·인제 워케이션 지원사업 &amp; ‘강원혜택이지’ 모바일 도민증</h3>
        <p class="refund-agency">강원관광재단 강원워케이션 &middot; 강원특별자치도 강원혜택이지</p>
        <p class="refund-summary">
          원격근무 직장인·프리랜서는 <strong>강원 워케이션</strong> 프로그램을 통해 인제군을 비롯한 강원권 주중 숙박 할인과 공유오피스를 지원받을 수 있으며,
          출발 전 <strong>‘강원혜택이지’ 모바일 강원생활도민증</strong>(내·외국인 모두 무서류 1분 발급)을 챙기면 현지 할인이 대폭 늘어납니다.
        </p>
        <div class="refund-meta-box">
          <div><strong>인제·강원 현장 혜택:</strong> 인제스피디움 식음업장 약 10% 할인 및 자작나무숲·내린천·설악권 제휴 숙소·카페·맛집 상시 우대 + 시즌별 숙박·소비 영수증 캐시백</div>
          <div class="refund-caution"><strong>외국인 동료·지인 안내:</strong> 외국인 등록자용 강원생활도민증 발급과 비수도권 소득기준 절반(1배 GNI) 디지털 노마드 비자(F-1-D)는 <a href="foreigners.html" style="text-decoration:underline;font-weight:700;color:var(--accent);">English Guide 페이지</a>에서 영문으로 바로 공유할 수 있습니다.</div>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:auto;">
          <a class="source-btn" href="https://worcation.co.kr" target="_blank" rel="noopener noreferrer">
            강원 워케이션 공고 &#8599;
          </a>
          <a class="source-btn" href="https://easy.gwd.go.kr" target="_blank" rel="noopener noreferrer">
            강원혜택이지 도민증 발급 &#8599;
          </a>
        </div>
      </article>
    </section>

    <div class="disclaimer-box" data-reveal>
      본 도구함의 모든 링크는 정부 부처 및 법정 공공기관의 공식(`go.kr` / `or.kr` 등) 누리집으로만 연결되며 어떠한 중개 수수료도 발생하지 않습니다.
      세액공제 및 환급 요건은 개인별 결정세액·소득구간에 따라 달라질 수 있으므로 각 공식 포털의 안내를 함께 확인하시기 바랍니다.
    </div>
    """
