"""외국인·디지털노마드·강원(인제) 특화 한·영(EN/KR) 상시 허브 페이지 빌더."""

from __future__ import annotations

import html
from dataclasses import dataclass


@dataclass(frozen=True)
class BilingualGuideSection:
    code: str
    tag_filter: str
    scope_badge_en: str
    scope_badge_kr: str
    is_local_gangwon: bool
    title_en: str
    title_kr: str
    summary_en: str
    summary_kr: str
    bullets_en: tuple[str, ...]
    bullets_kr: tuple[str, ...]
    eligibility_en: str
    eligibility_kr: str
    action_en: str
    action_kr: str
    source_label: str
    source_url: str


FOREIGNER_GUIDE_SECTIONS: tuple[BilingualGuideSection, ...] = (
    BilingualGuideSection(
        code="01",
        tag_filter="benefits",
        scope_badge_en="NATIONWIDE · VISA MATRIX",
        scope_badge_kr="전국 공통 · 체류자격별",
        is_local_gangwon=False,
        title_en="Government Cash Grants, Health Insurance Cuts & Housing Support by Visa Type",
        title_kr="외국인 비자 유형별 정부 지원금·건강보험 감면·주거 혜택 총정리",
        summary_en=(
            "Most registered foreigners miss out on cash vouchers and insurance reductions simply because eligibility rules "
            "depend on your exact visa code (F-5, F-6, F-2, D-2, E-7, E-9)."
        ),
        summary_kr=(
            "국내 거주 외국인 대다수가 체류자격(비자)별로 받을 수 있는 현금성 지원금·바우처·건강보험료 경감 제도를 몰라 놓치고 있습니다."
        ),
        bullets_en=(
            "F-5 (Permanent Resident) & F-6 (Marriage Migrant): Eligible for supplementary livelihood stimulus grants, energy/fuel vouchers (vulnerable households), and housing benefits on par with Korean citizens.",
            "D-2 (Degree Student) & D-4 (Language Trainee): Automatically enrolled in NHIS from alien registration with a statutory 50% reduction on monthly regional health insurance premiums.",
            "F-2 / F-5 / F-6 Low-Income Regional Subscribers: Eligible for 10%–50% NHIS premium reductions when meeting income and property thresholds, plus rural/island discounts (including parts of Gangwon-do).",
            "E-7 / E-9 / H-2 Workplace Subscribers: Employer pays 50% of NHIS premiums; check local municipal offices for seasonal heating/fuel subsidies and foreigner emergency welfare.",
        ),
        bullets_kr=(
            "영주권자(F-5) 및 결혼이민자(F-6): 추경 민생지원금, 취약계층 에너지·유류비 바우처, 주거·생계급여 등에서 내국인에 준하는 수급 자격이 부여됩니다.",
            "유학생(D-2) 및 어학연수생(D-4): 외국인등록일로부터 국민건강보험 지역가입자로 적용되며 산정 보험료의 50%를 일괄 감면받습니다.",
            "거주(F-2)·영주(F-5)·결혼이민(F-6) 지역가입자: 소득·재산 기준 충족 시 10%~50% 저소득 경감 및 농어촌(강원 군 지역 포함) 경감이 적용됩니다.",
            "전문·비전문 취업(E-7, E-9 등) 직장가입자: 사업주가 건강보험료 50%를 부담하며, 위기 발생 시 지자체 긴급복지지원 대상 여부를 확인할 수 있습니다.",
        ),
        eligibility_en="Registered foreigners holding valid ARC / Residence Card (F-5, F-6, F-2, D-2, D-4, E-7, E-9, etc.)",
        eligibility_kr="유효한 외국인등록증(ARC) 또는 국내거소신고증을 보유한 합법 체류 외국인",
        action_en="Check Gov24 Foreigner Services (gov.kr) or call NHIS Foreign Language Helpline at 1577-1000 (+82-33-811-2000, English/Chinese/Vietnamese/Uzbek).",
        action_kr="정부24 외국인 서비스(gov.kr) 조회 또는 국민건강보험공단 다국어 상담센터(1577-1000 / 033-811-2000)에서 본인 비자별 경감 여부를 즉시 확인하세요.",
        source_label="Gov24 & NHIS Foreigner Portal",
        source_url="https://www.nhis.or.kr/english/index.do",
    ),
    BilingualGuideSection(
        code="02",
        tag_filter="gangwon",
        scope_badge_en="GANGWON · INJE SPECIAL",
        scope_badge_kr="강원 · 인제 특화 혜택",
        is_local_gangwon=True,
        title_en="2026 'Gangwon Benefit Easy' Digital Resident Card for Foreigners (Resorts, Cafes & Inje Perks)",
        title_kr="2026 '강원혜택이지' 외국인 강원생활도민증 온라인 즉시 발급 (인제·강원 리조트·맛집 할인)",
        summary_en=(
            "Starting February 2026, registered foreigners living outside Gangwon-do can issue a free mobile Gangwon Resident Card "
            "online in 1 minute—unlocking instant local discounts across Gangwon-do, including nature & workation hub Inje-gun."
        ),
        summary_kr=(
            "2026년 2월부터 강원 외 지역에 등록된 외국인도 서류 방문 없이 '강원혜택이지' 웹사이트에서 모바일 강원생활도민증을 즉시 발급받아 인제군을 포함한 강원 전역 할인을 누릴 수 있습니다."
        ),
        bullets_en=(
            "Zero Paperwork Online Issuance: Sign up at 'Gangwon Benefit Easy' (easy.gwd.go.kr) with foreigner identity verification—no offline office visit or paper certificate required.",
            "Instant QR Discounts Across Gangwon & Inje: Show your mobile card or scan partner QR codes at resorts, stays, restaurants, cafes, and adventure spots (Inje Seoraksan, Naerincheon rafting, Wondae-ri Birch Forest, workation stays).",
            "2026 Visit Gangwon Receipt Cashback: Upload qualifying accommodation (KRW 60,000+ -> KRW 30,000 mobile voucher) or tourism/dining receipts (KRW 50,000+ -> KRW 10,000 voucher) during active campaign periods.",
        ),
        bullets_kr=(
            "무서류 1분 모바일 발급: 기존 오프라인 증명서 제출 없이 '강원혜택이지(easy.gwd.go.kr)' 회원가입·본인인증만으로 모바일 강원생활도민증이 자동 발급됩니다.",
            "인제군 및 강원 전역 가맹점 우대: 인제(자작나무숲·내린천·설악권 숙소·카페·식당)를 포함한 강원도 내 제휴 리조트·관광지·음식점·카페에서 도민 할인을 받습니다.",
            "2026 강원 방문의 해 영수증 캐시백 이벤트: 도내 숙박(6만 원 이상 이용 시 3만 원권) 및 관광·음식점(5만 원 이상 이용 시 1만 원권) 영수증 인증 이벤트(예산 범위 내)에도 외국인 도민증 소지자가 동일하게 참여할 수 있습니다.",
        ),
        eligibility_en="Registered foreigners (ARC / F-4 residence report) whose registered address in Korea is outside Gangwon State.",
        eligibility_kr="강원특별자치도 외 타 시·도에 체류지(외국인등록·거소)를 둔 국내 거주 외국인 누구나",
        action_en="Visit easy.gwd.go.kr on mobile before traveling to Inje or anywhere in Gangwon-do, issue your QR pass, and browse partner venues by county.",
        action_kr="강원·인제 방문 전 모바일에서 easy.gwd.go.kr 접속 → 회원가입 후 모바일 도민증 QR 제시",
        source_label="Gangwon State · Gangwon Benefit Easy",
        source_url="https://easy.gwd.go.kr",
    ),
    BilingualGuideSection(
        code="03",
        tag_filter="nomad",
        scope_badge_en="VISA · F-1-D WORKATION",
        scope_badge_kr="비자 · 디지털 노마드(F-1-D)",
        is_local_gangwon=True,
        title_en="Korea Digital Nomad Visa (F-1-D) Goes Permanent: Up to 3 Years & 50% Lower Income Rule Outside Seoul",
        title_kr="디지털 노마드 비자(F-1-D) 2026년 6월 30일 상설 전환 · 최대 3년 체류 & 비수도권(강원·인제) 소득기준 반값 완화",
        summary_en=(
            "Converted into a permanent visa program on June 30, 2026, the F-1-D Workation Visa now allows stays up to 3 years—"
            "and cuts the income requirement in half (1x GNI, approx. KRW 52.41M) for young remote workers settling outside Greater Seoul, such as Inje, Gangwon-do."
        ),
        summary_kr=(
            "2026년 6월 30일 정식 상설 제도로 전환되면서 최대 체류 기간이 3년으로 늘어났으며, 서울·수도권 밖 비수도권·인구감소지역(강원 인제 등) 거주 시 청년 소득 요건이 절반(1x GNI, 약 5,241만 원 수준)으로 대폭 완화되었습니다."
        ),
        bullets_en=(
            "Extended Stay (Up to 3 Years): Initial 1-year grant + extensions up to 3 years total (expanded from 2 years during pilot).",
            "1x GNI Regional Advantage (Inje & Non-Seoul): While Greater Seoul requires 2x GNI (1.5x for ages 18–34), living in non-capital / depopulation-concern regions like Inje, Gangwon-do lowers the bar to 1x GNI (~KRW 52.41M/yr) for ages 18–34 and 1.5x GNI for ages 35+.",
            "Core Requirements: Age 18+, 1+ year remote work experience in the same field for overseas employers/clients, and private medical/repatriation insurance with at least KRW 100M coverage.",
            "Proof for Regional Tier: Submit a 1+ month local lease agreement or long-stay workation facility confirmation in Gangwon / non-metro Korea.",
        ),
        bullets_kr=(
            "체류 기간 확대: 최초 1년 부여 후 연장을 통해 최대 3년까지 국내 장기 워케이션 체류가 가능합니다.",
            "비수도권·인구감소지역(강원 인제 등) 소득 문턱 대폭 완화: 수도권은 전년도 1인당 GNI 2배(청년 1.5배)가 필요하나, 서울·수도권 외 지역 및 인구감소지역에 1개월 이상 실거주(임대차·워케이션 숙소 증빙) 시 만 18~34세 청년은 1배 GNI(약 5,241만 원 수준), 35세 이상은 1.5배 GNI로 완화됩니다.",
            "필수 기본 요건: 해외 기업·해외 고객 대상 원격근무 동일 업종 1년 이상 경력 + 보장액 1억 원 이상 개인 의료·본국후송 보험 가입 필수 (국내 취업·영리활동 불가).",
        ),
        eligibility_en="Remote employees & overseas business owners aged 18+ earning foreign-sourced income.",
        eligibility_kr="해외 소속 원격근무자·프리랜서(만 18세 이상, 해외 발생 소득 증빙 가능자)",
        action_en="Apply at a Korean Embassy/Consulate abroad or switch status online/in-person via HiKorea (hikorea.go.kr) with income, employment, insurance, and regional stay proof.",
        action_kr="재외공관 사증 신청 또는 국내 체류 중 하이코리아(hikorea.go.kr)·관할 출입국외국인청에서 체류자격 변경 신청",
        source_label="Ministry of Justice · Korea Visa Portal",
        source_url="https://www.visa.go.kr",
    ),
    BilingualGuideSection(
        code="04",
        tag_filter="tax",
        scope_badge_en="TAX · 50% CUT & 19% FLAT",
        scope_badge_kr="세금 · 50% 감면 & 19% 단일세율",
        is_local_gangwon=False,
        title_en="Expat Tax Breaks: 50% Income Tax Reduction for Foreign Engineers & 19% Flat Tax Option",
        title_kr="외국인 세금 특례 2대 핵심: 외국인 기술자 소득세 50% 감면(10년) & 일반 외국인 근로자 19% 단일세율(20년)",
        summary_en=(
            "Starting employment in Korea on or before December 31, 2026 locks in two major statutory tax incentives under "
            "Korea's Restriction of Special Taxation Act—cutting income tax by 50% for engineers or capping tax at a flat 19%."
        ),
        summary_kr=(
            "조세특례제한법상 2026년 12월 31일 이전에 국내 근로를 시작하는 외국인 기술자와 외국인 근로자는 각각 10년간 소득세 50% 감면 또는 최장 20년간 19% 단일세율 선택 혜택을 적용받을 수 있습니다."
        ),
        bullets_en=(
            "Foreign Engineers & R&D Researchers (Art. 18): 50% reduction on earned income tax for 10 years from the first date of work in Korea (must commence work on or before Dec 31, 2026 under qualifying engineering technology transfer or corporate R&D center roles).",
            "19% Flat Income Tax Election (Art. 18-2): Foreign executives and employees can elect a 19% flat tax rate instead of progressive rates (6%–45%) for up to 20 years from first starting work in Korea (start deadline: Dec 31, 2026).",
            "Break-Even Tip: Choosing the 19% flat rate waives all tax exemptions, deductions, and credits—generally advantageous for high earners, while standard progressive rates + deductions often save more at moderate salaries.",
        ),
        bullets_kr=(
            "외국인 기술자 소득세 50% 감면(조특법 제18조): 엔지니어링 기술도입계약 또는 기업부설연구소 연구원 등 요건 충족 시, 국내 최초 근로 제공일(2026년 12월 31일 이전 시작 조건)부터 10년간 근로소득세의 50%를 감면합니다.",
            "외국인 근로자 19% 단일세율 선택(조특법 제18조의2): 국내 근무 일반 외국인 임직원은 최초 근로 제공일(2026년 12월 31일 이전 시작 기준)부터 20년간 종합소득 누진세율(6~45%) 대신 19% 단일세율을 선택 신청할 수 있습니다.",
            "유불리 비교 필수: 19% 단일세율 선택 시 비과세·소득공제·세액공제가 모두 배제되므로 연말정산 시 국세청 영문 모의계산기로 일반 누진세율과 비교 후 신청하세요.",
        ),
        eligibility_en="Foreign engineers/researchers (Art. 18) & foreign salaried employees in Korea (Art. 18-2) starting by Dec 31, 2026.",
        eligibility_kr="2026년 12월 31일 이전 국내 근로를 개시한 외국인 기술자·연구원 및 외국인 근로소득자",
        action_en="Submit the Tax Reduction Application (Art. 18) or Flat Tax Rate Application (Art. 18-2) through your employer's payroll team to the National Tax Service during monthly withholding or year-end tax settlement.",
        action_kr="회사 급여담당자(원천징수의무자)를 통해 매월 원천징수 또는 연말정산 시 관할 세무서에 감면·단일세율 신청서 제출 (국세청 외국인 전용 상담 1588-0560)",
        source_label="National Tax Service (English Guide)",
        source_url="https://www.nts.go.kr/english/main.do",
    ),
)


def render_foreigner_hub_body() -> str:
    """한·영 전환 및 토픽 필터가 지원되는 외국인·강원(인제) 스튜디오 허브 본문 HTML을 반환합니다."""
    cards_html_parts: list[str] = []
    for sec in FOREIGNER_GUIDE_SECTIONS:
        badge_cls = "region-local" if sec.is_local_gangwon else "region-national"
        bullets_en_html = "".join(f"<li>{html.escape(b)}</li>" for b in sec.bullets_en)
        bullets_kr_html = "".join(f"<li>{html.escape(b)}</li>" for b in sec.bullets_kr)

        cards_html_parts.append(
            f"""
        <article class="briefing-card is-open hub-guide-card" data-hub-card="1" data-hub-topic="{sec.tag_filter}">
          <button class="card-summary-trigger" type="button" aria-expanded="true">
            <span class="card-index-col">{sec.code}</span>
            <div class="card-summary-main">
              <div class="card-meta-row">
                <span class="region-badge {badge_cls}" data-lang="en">{html.escape(sec.scope_badge_en)}</span>
                <span class="region-badge {badge_cls}" data-lang="kr">{html.escape(sec.scope_badge_kr)}</span>
                <span class="cat-badge"><span class="cat-code">2026 VERIFIED</span>OFFICIAL GUIDE</span>
              </div>
              <h2 class="card-headline" data-lang="en">{html.escape(sec.title_en)}</h2>
              <h2 class="card-headline" data-lang="kr">{html.escape(sec.title_kr)}</h2>
              <p class="card-preview-line" data-lang="en">{html.escape(sec.summary_en)}</p>
              <p class="card-preview-line" data-lang="kr">{html.escape(sec.summary_kr)}</p>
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
                  <span class="dossier-kicker">WHY IT MATTERS</span>
                  <p class="dossier-summary-text" data-lang="en">{html.escape(sec.summary_en)}</p>
                  <p class="dossier-summary-text" data-lang="kr">{html.escape(sec.summary_kr)}</p>
                </div>
                <div class="dossier-grid">
                  <div class="dossier-col">
                    <div class="dossier-title">01 / KEY PROVISIONS &amp; RULES</div>
                    <ul class="key-points-list" data-lang="en">{bullets_en_html}</ul>
                    <ul class="key-points-list" data-lang="kr">{bullets_kr_html}</ul>
                  </div>
                  <div class="dossier-meta-stack">
                    <div class="dossier-col">
                      <div class="dossier-title">02 / WHO QUALIFIES</div>
                      <p data-lang="en">{html.escape(sec.eligibility_en)}</p>
                      <p data-lang="kr">{html.escape(sec.eligibility_kr)}</p>
                    </div>
                    <div class="dossier-col">
                      <div class="dossier-title">03 / HOW TO CLAIM</div>
                      <p data-lang="en">{html.escape(sec.action_en)}</p>
                      <p data-lang="kr">{html.escape(sec.action_kr)}</p>
                    </div>
                  </div>
                </div>
                <div class="card-footer">
                  <span class="source-agency">OFFICIAL PORTAL &middot; {html.escape(sec.source_label)}</span>
                  <a class="source-btn" href="{html.escape(sec.source_url)}" target="_blank" rel="noopener noreferrer">
                    <span data-lang="en">Open Official Portal &#8599;</span>
                    <span data-lang="kr">공식 사이트 바로가기 &#8599;</span>
                  </a>
                </div>
              </div>
            </div>
          </div>
        </article>
            """
        )

    cards_joined = "\n".join(cards_html_parts)
    return f"""
    <div data-hub-root="en">
      <section class="hero-stage" id="hero-stage">
        <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
        <div class="hero-grain" aria-hidden="true"></div>
        <div class="hero-content">
          <div class="hero-hud-bar">
            <span class="hero-live-badge"><span class="pulse-dot"></span>ENGLISH EDITION &middot; 2026 KOREA GUIDE</span>
            <span class="hero-clock" id="live-kst-clock" aria-hidden="true">SEOUL 07:17:00 KST</span>
          </div>
          <div class="hero-grid">
            <div>
              <p class="hero-kicker">Foreigners in Korea &middot; Gangwon &amp; Inje Special Edition</p>
              <h1 class="issue-main-title">Korea Benefits, Tax Cuts &amp; Gangwon Workation Guide</h1>
              <p class="issue-opening-note">
                Essential 2026 official guide for foreign residents &amp; digital nomads: Visa-specific government subsidies,
                the new <strong>Gangwon Benefit Easy</strong> mobile resident pass (covering Inje &amp; all of Gangwon),
                the permanent <strong>F-1-D Digital Nomad Visa</strong> (1x GNI outside Seoul), and <strong>50% / 19% Foreigner Tax Incentives</strong>.
              </p>
            </div>
            <aside class="hero-spec-card">
              <p class="spec-label">KEY 2026 BENCHMARKS</p>
              <div class="spec-rows">
                <div class="spec-row"><span class="spec-key">F-1-D Non-Seoul</span><span class="spec-val">1x GNI (~52.4M KRW)</span></div>
                <div class="spec-row"><span class="spec-key">Gangwon Pass</span><span class="spec-val">ONLINE ARC ISSUE</span></div>
                <div class="spec-row"><span class="spec-key">Tax Incentives</span><span class="spec-val">50% OFF / 19% FLAT</span></div>
              </div>
              <button class="hero-cta-pill" id="hero-jump-btn" type="button">
                <span>Read Full Guide</span>
                <span aria-hidden="true">&darr;</span>
              </button>
            </aside>
          </div>
        </div>
      </section>

      <section class="command-console" id="briefing-console" aria-label="Language and Topic Controls">
        <div class="filter-top-row" style="justify-content:space-between;">
          <div style="font-size:0.88rem;font-weight:700;color:var(--ink);">
            Reading Language &middot; 본문 언어 보기 설정
          </div>
          <div class="region-segmented" role="group" aria-label="Language Mode">
            <button class="region-btn active" type="button" data-lang-btn="en">English</button>
            <button class="region-btn" type="button" data-lang-btn="both">English + Korean</button>
            <button class="region-btn" type="button" data-lang-btn="kr">Korean</button>
          </div>
        </div>
        <div class="chip-row">
          <button class="filter-chip active" type="button" data-hub-chip="ALL"><span class="chip-dot"></span>All 4 Guides</button>
          <button class="filter-chip" type="button" data-hub-chip="benefits"><span class="chip-dot"></span>01 · Visa Benefits &amp; NHIS</button>
          <button class="filter-chip" type="button" data-hub-chip="gangwon"><span class="chip-dot"></span>02 · Gangwon &amp; Inje Pass</button>
          <button class="filter-chip" type="button" data-hub-chip="nomad"><span class="chip-dot"></span>03 · Digital Nomad Visa (F-1-D)</button>
          <button class="filter-chip" type="button" data-hub-chip="tax"><span class="chip-dot"></span>04 · 50% / 19% Tax Cuts</button>
        </div>
      </section>

      <div class="feed-header-row">
        <div class="feed-header-left">
          <span class="section-mono-title">OFFICIAL KOREA GUIDES</span>
          <span class="feed-hint">Click any row header to collapse or expand</span>
        </div>
        <div class="feed-header-right">
          <span class="count-readout">04 GUIDES</span>
          <button class="expand-all-btn" id="toggle-all-cards-btn" type="button">Collapse All −</button>
        </div>
      </div>

      <section class="ledger-feed" id="cards-feed">
        {cards_joined}
      </section>

      <div class="disclaimer-box">
        Official Sources: Ministry of Justice (visa.go.kr / hikorea.go.kr), Gangwon State (easy.gwd.go.kr),
        National Tax Service (nts.go.kr/english), and National Health Insurance Service (nhis.or.kr/english).
        Final eligibility depends on individual visa status, tax residency, and annual GNI announcements.
      </div>
    </div>
    """
