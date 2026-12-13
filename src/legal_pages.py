"""애드센스 심사 및 신뢰성 확보를 위한 상설 페이지(소개·개인정보처리방침·문의하기) 빌더."""

from __future__ import annotations

import html
from datetime import datetime, timedelta, timezone

from src.config import AppConfig

KST = timezone(timedelta(hours=9))


def render_about_page_body(config: AppConfig, total_issues: int) -> str:
    """사이트 소개(About) 페이지 본문을 생성합니다."""
    return f"""
    <section class="hero-stage" id="hero-stage">
      <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
      <div class="hero-grain" aria-hidden="true"></div>
      <div class="hero-content">
        <div class="hero-hud-bar">
          <span class="hero-live-badge"><span class="pulse-dot"></span>ABOUT &middot; EDITORIAL CHARTER</span>
          <span class="hero-clock" id="live-kst-clock" aria-hidden="true">SEOUL 07:17:00 KST</span>
        </div>
        <div class="hero-grid">
          <div>
            <p class="hero-kicker">About {html.escape(config.site_title)}</p>
            <h1 class="issue-main-title">공식 정책을 가장 실용적으로 읽는 매일 아침의 인텔리전스</h1>
            <p class="issue-opening-note">
              <strong>{html.escape(config.site_title)}</strong>은 대한민국 정부 부처·지자체·공공기관이 발표하는 세금, 지원금, 소상공인,
              무료강좌, 외국인 체류·여행 정보를 매일 아침 교차 검증해 에디터 실전 해설과 함께 정리하는 독립 생활정보 저널입니다.
            </p>
          </div>
          <aside class="hero-spec-card">
            <p class="spec-label">PUBLICATION STANDARDS</p>
            <div class="spec-rows">
              <div class="spec-row"><span class="spec-key">발행 호수</span><span class="spec-val">VOL.{total_issues:02d} ARCHIVED</span></div>
              <div class="spec-row"><span class="spec-key">수치 검증</span><span class="spec-val">ZERO HALLUCINATION</span></div>
              <div class="spec-row"><span class="spec-key">출처 기준</span><span class="spec-val">100% OFFICIAL PORTAL</span></div>
            </div>
            <a class="hero-cta-pill" href="/">
              <span>오늘의 브리핑 보러가기</span>
              <span aria-hidden="true">&rarr;</span>
            </a>
          </aside>
        </div>
      </div>
    </section>

    <section class="refund-grid refund-grid-duo" data-reveal>
      <article class="refund-card">
        <div class="refund-card-head">
          <span class="refund-num">01 · EDITORIAL MISSION</span>
          <span class="refund-badge">정확성 &amp; 실용성</span>
        </div>
        <h2 class="refund-title">복잡한 정책 공고를 ‘내 상황’에 맞게 번역합니다</h2>
        <p class="refund-summary">
          정부 보도자료와 법령 공고는 용어가 어렵고 여러 부처에 흩어져 있어, 정작 혜택을 받아야 할 직장인·소상공인·청년·어르신·국내 거주 외국인이 기한을 놓치는 일이 많습니다.
          본 사이트는 매일 아침 공식 원문을 수집한 뒤 핵심 요건과 신청 경로를 구조화하고, 놓치기 쉬운 주의사항을 <strong>에디터 실전 해설(Editor&rsquo;s Insight)</strong>로 덧붙여 제공합니다.
        </p>
      </article>

      <article class="refund-card">
        <div class="refund-card-head">
          <span class="refund-num">02 · VERIFICATION PIPELINE</span>
          <span class="refund-badge">교차 검증 시스템</span>
        </div>
        <h2 class="refund-title">원문 출처 고정 및 수치 환각 차단 원칙</h2>
        <p class="refund-summary">
          세금·지원금·비자 정보에서 금액이나 세율 오류는 치명적입니다. 본 사이트의 발행 파이프라인은 원문에 없는 금액·비율·연령 숫자가 요약문에 포함되는 것을 자동으로 차단하며,
          모든 브리핑 카드의 외부 링크는 반드시 관계 부처 및 공공기관의 공식 누리집(<code>korea.kr</code>, <code>gov.kr</code>, <code>hometax.go.kr</code> 등)으로만 연결됩니다.
        </p>
      </article>

      <article class="refund-card">
        <div class="refund-card-head">
          <span class="refund-num">03 · BILINGUAL &amp; TOOLKIT</span>
          <span class="refund-badge">상설 특화 허브</span>
        </div>
        <h2 class="refund-title">미환급금 조회 · 연간 달력 · 외국인 한/영 허브 운영</h2>
        <p class="refund-summary">
          일일 브리핑 외에도 수수료 0원 6대 미환급금 통합 조회와 1~12월 세무 달력을 담은 <a href="toolkit.html" style="text-decoration:underline;font-weight:700;">환급·달력 허브</a>,
          그리고 국내 체류 외국인과 여행자를 위한 <a href="foreigners.html" style="text-decoration:underline;font-weight:700;">English / Korean 가이드 &amp; 한국 핫플레이스 허브</a>를 상설 운영합니다.
        </p>
      </article>

      <article class="refund-card">
        <div class="refund-card-head">
          <span class="refund-num">04 · INDEPENDENCE</span>
          <span class="refund-badge">독립 운영 안내</span>
        </div>
        <h2 class="refund-title">Official Disclaimer (About Our Independence)</h2>
        <p class="refund-summary">
          <strong>{html.escape(config.site_title)}</strong> ({html.escape(config.site_url)}) is an independent informational publication and is
          not an official agency of the Government of the Republic of Korea. All policy eligibility and final application results are determined solely by the relevant official authorities.
        </p>
      </article>
    </section>
    """


def render_privacy_page_body(config: AppConfig) -> str:
    """쿠키 및 Google Analytics/AdSense 고지가 포함된 개인정보처리방침 페이지를 생성합니다."""
    today_str = datetime.now(KST).strftime("%Y-%m-%d")
    contact_line = (
        f'<a href="mailto:{html.escape(config.contact_email)}" style="text-decoration:underline;font-weight:700;">{html.escape(config.contact_email)}</a>'
        if config.contact_email
        else '<a href="contact.html" style="text-decoration:underline;font-weight:700;">문의하기(Contact) 페이지</a>'
    )
    return f"""
    <section class="hero-stage" id="hero-stage">
      <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
      <div class="hero-grain" aria-hidden="true"></div>
      <div class="hero-content">
        <div class="hero-hud-bar">
          <span class="hero-live-badge"><span class="pulse-dot"></span>PRIVACY POLICY &amp; COOKIE NOTICE</span>
          <span class="hero-clock" id="live-kst-clock" aria-hidden="true">EFFECTIVE {today_str}</span>
        </div>
        <div class="hero-grid">
          <div>
            <p class="hero-kicker">Privacy Policy &amp; Cookie Disclosure</p>
            <h1 class="issue-main-title">개인정보처리방침 및 쿠키 사용 안내</h1>
            <p class="issue-opening-note">
              <strong>{html.escape(config.site_title)}</strong>({html.escape(config.site_url)})은 방문자의 개인정보를 소중히 보호하며,
              별도의 회원가입이나 로그인 없이 모든 콘텐츠를 자유롭게 열람할 수 있습니다.
            </p>
          </div>
          <aside class="hero-spec-card">
            <p class="spec-label">DATA MINIMIZATION</p>
            <div class="spec-rows">
              <div class="spec-row"><span class="spec-key">회원가입</span><span class="spec-val">NONE (불필요)</span></div>
              <div class="spec-row"><span class="spec-key">트래픽 분석</span><span class="spec-val">GOOGLE ANALYTICS</span></div>
              <div class="spec-row"><span class="spec-key">제3자 광고</span><span class="spec-val">GOOGLE ADSENSE</span></div>
            </div>
            <a class="hero-cta-pill" href="contact.html">
              <span>개인정보 관련 문의하기</span>
              <span aria-hidden="true">&rarr;</span>
            </a>
          </aside>
        </div>
      </div>
    </section>

    <section class="ledger-feed" style="padding:26px;" data-reveal>
      <div class="dossier-meta-stack" style="gap:16px;">
        <div class="dossier-col">
          <div class="dossier-title">01 / 수집하는 개인정보 항목 및 이용 목적</div>
          <p>
            본 사이트는 회원가입, 댓글, 결제 기능을 운영하지 않으므로 이용자의 성명, 주민등록번호, 전화번호 등 직접적인 개인식별정보를 서버에 수집·저장하지 않습니다.
            다만 서비스 품질 개선 및 방문 통계 분석을 위해 브라우저 쿠키(Cookie)를 통한 비식별 접속 기록(방문 페이지, 체류 시간, 기기·브라우저 유형 등)이 자동으로 처리될 수 있습니다.
            다크/라이트 테마 설정(<code>briefing-theme</code>)은 이용자의 브라우저 내 <code>localStorage</code>에만 저장되며 외부 서버로 전송되지 않습니다.
          </p>
        </div>

        <div class="dossier-col">
          <div class="dossier-title">02 / Google 애널리틱스 및 쿠키(Cookie) 사용 안내</div>
          <p>
            본 사이트는 방문자 트래픽 분석과 콘텐츠 개선을 위해 Google Tag Manager(<code>GTM-PDP67D77</code>) 및 Google Analytics(GA4)를 사용합니다.
            Google은 쿠키를 통해 이용자의 사이트 이용 행태를 익명화된 통계 형태로 수집·분석할 수 있습니다.
            이용자는 웹 브라우저의 쿠키 설정을 통해 쿠키 저장을 거부하거나 삭제할 수 있으며, Google의 <a href="https://tools.google.com/dlpage/gaoptout" target="_blank" rel="noopener noreferrer" style="text-decoration:underline;font-weight:700;">애널리틱스 차단 브라우저 부가기능</a>을 통해 데이터 수집을 거부할 수 있습니다.
          </p>
          <p>
            또한 화면 개선을 위해 <b>Microsoft Clarity</b>를 사용합니다. Clarity는 쿠키 등을 이용해 클릭·스크롤·화면 이동 같은 이용 행태를 수집하고 세션 재생·히트맵 형태로 Microsoft에 저장합니다(입력란 내용은 기본적으로 가려집니다).
            자세한 내용은 <a href="https://privacy.microsoft.com/privacystatement" target="_blank" rel="noopener noreferrer" style="text-decoration:underline;font-weight:700;">Microsoft 개인정보처리방침</a>을 확인하세요.
          </p>
        </div>

        <div class="dossier-col">
          <div class="dossier-title">03 / Google 애드센스(AdSense) 및 제3자 광고 쿠키 고지</div>
          <p>
            본 사이트는 Google을 포함한 제3자 광고 사업자의 광고(Google AdSense)를 게재할 수 있습니다.
            Google을 비롯한 제3자 공급업체는 쿠키를 사용하여 이용자의 본 사이트 또는 다른 웹사이트 이전 방문 기록을 바탕으로 맞춤형 광고를 게재합니다.
            Google의 광고 쿠키 사용으로 인해 Google 및 파트너가 이용자의 방문 정보를 토대로 광고를 표시할 수 있습니다.
            이용자는 <a href="https://adssettings.google.com" target="_blank" rel="noopener noreferrer" style="text-decoration:underline;font-weight:700;">Google 광고 설정(adssettings.google.com)</a>에서 맞춤형 광고를 사용 중지하거나,
            <a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener noreferrer" style="text-decoration:underline;font-weight:700;">aboutads.info</a>를 방문해 제3자 광고 사업자의 맞춤형 광고용 쿠키 사용을 거부할 수 있습니다.
          </p>
        </div>

        <div class="dossier-col">
          <div class="dossier-title">04 / 외부 링크 및 제휴 안내 책임 제한</div>
          <p>
            본 사이트는 각 정책의 공식 정부 기관 포털 및 제휴 다이닝/이벤트 사이트로의 외부 링크를 포함합니다.
            외부 웹사이트로 이동한 이후의 개인정보 처리방침 및 서비스 운영에 대해서는 해당 외부 사이트의 정책이 적용됩니다.
          </p>
        </div>

        <div class="dossier-col">
          <div class="dossier-title">05 / ENGLISH SUMMARY (PRIVACY &amp; COOKIE POLICY)</div>
          <p>
            <strong>{html.escape(config.site_title)}</strong> ({html.escape(config.site_url)}) does not require account registration or store personally identifiable information on our servers.
            We use Microsoft Clarity (session replay and heatmaps) to improve the site, and Google Tag Manager / Google Analytics, and may display third-party advertisements via Google AdSense, which use cookies to measure traffic and serve relevant ads based on prior visits.
            You may opt out of personalized advertising at <a href="https://adssettings.google.com" target="_blank" rel="noopener noreferrer" style="text-decoration:underline;font-weight:700;">Google Ads Settings</a> or <a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener noreferrer" style="text-decoration:underline;font-weight:700;">aboutads.info</a>, or disable cookies in your browser settings.
          </p>
        </div>

        <div class="dossier-col">
          <div class="dossier-title">06 / 개인정보 보호 및 정정 요청 문의처</div>
          <p>
            개인정보 처리방침 또는 콘텐츠 관련 문의는 {contact_line}를 통해 접수하실 수 있습니다. 본 방침은 {today_str}부터 적용되며, 관련 법령 및 서비스 변경에 따라 수정될 경우 본 페이지를 통해 고지합니다.
          </p>
        </div>
      </div>
    </section>
    """


def render_contact_page_body(config: AppConfig) -> str:
    """문의하기(Contact) 페이지를 생성합니다."""
    if config.contact_email:
        email_block = f"""
        <p class="refund-summary">
          브리핑 내용 정정 요청, 정책·핫플레이스 제보, 로컬 다이닝·제휴 광고 문의는 아래 공식 운영자 이메일로 보내주시면 확인 후 답변드리겠습니다.
        </p>
        <div class="refund-meta-box">
          <div><strong>공식 이메일:</strong> <a href="mailto:{html.escape(config.contact_email)}" style="text-decoration:underline;font-weight:700;color:var(--accent);">{html.escape(config.contact_email)}</a></div>
          <div><strong>응답 안내:</strong> 평일 영업일 기준 1~2일 이내 순차 회신</div>
        </div>
        <a class="source-btn refund-cta-btn" href="mailto:{html.escape(config.contact_email)}?subject=[{html.escape(config.site_title)}] 문의드립니다">
          이메일 앱으로 바로 문의하기 &#8599;
        </a>
        """
    else:
        email_block = """
        <p class="refund-summary">
          브리핑 내용의 정정·보완 요청, 다뤘으면 하는 생활정책·여행 핫플레이스 제보, 로컬 비즈니스 제휴 문의는 아래 공식 접수 창구(GitHub Issue)를 통해 언제든 남겨주실 수 있습니다.
        </p>
        <div class="refund-meta-box">
          <div><strong>문의 접수:</strong> GitHub 공식 저장소 이슈 창구 (공개 제보·정정 요청)</div>
          <div><strong>운영자 이메일 연동:</strong> 전용 문의 이메일 개설 후 즉시 함께 표시됩니다.</div>
        </div>
        <a class="source-btn refund-cta-btn" href="https://github.com/darkpyb-ops/darkpyb-ops.github.io/issues/new" target="_blank" rel="noopener noreferrer">
          공식 문의·제보 접수하기 &#8599;
        </a>
        """

    return f"""
    <section class="hero-stage" id="hero-stage">
      <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
      <div class="hero-grain" aria-hidden="true"></div>
      <div class="hero-content">
        <div class="hero-hud-bar">
          <span class="hero-live-badge"><span class="pulse-dot"></span>CONTACT &amp; PARTNERSHIP</span>
          <span class="hero-clock" id="live-kst-clock" aria-hidden="true">SEOUL 07:17:00 KST</span>
        </div>
        <div class="hero-grid">
          <div>
            <p class="hero-kicker">Get in Touch &middot; Corrections &amp; Collaborations</p>
            <h1 class="issue-main-title">문의하기 · 제보 및 제휴 안내</h1>
            <p class="issue-opening-note">
              <strong>{html.escape(config.site_title)}</strong>은 독자 여러분의 제보와 정정 의견을 바탕으로 더 정확한 생활정보 저널을 만들어 갑니다.
              정책 정정 요청, 외국인/여행 정보 제보, 로컬 맛집·브랜드 배너 제휴 등 무엇이든 편하게 연락해 주세요.
            </p>
          </div>
          <aside class="hero-spec-card">
            <p class="spec-label">INQUIRY CATEGORIES</p>
            <div class="spec-rows">
              <div class="spec-row"><span class="spec-key">정보 정정·업데이트</span><span class="spec-val">PRIORITY REVIEW</span></div>
              <div class="spec-row"><span class="spec-key">주제·핫플 제보</span><span class="spec-val">KR / EN WELCOME</span></div>
              <div class="spec-row"><span class="spec-key">로컬 배너·제휴</span><span class="spec-val">SPONSORSHIP</span></div>
            </div>
            <a class="hero-cta-pill" href="about.html">
              <span>운영 원칙(About) 보기</span>
              <span aria-hidden="true">&rarr;</span>
            </a>
          </aside>
        </div>
      </div>
    </section>

    <section class="refund-grid refund-grid-duo" data-reveal>
      <article class="refund-card">
        <div class="refund-card-head">
          <span class="refund-num">01 · DIRECT INQUIRY</span>
          <span class="refund-badge">운영자 연결</span>
        </div>
        <h2 class="refund-title">에디터 · 운영자 문의 채널</h2>
        {email_block}
      </article>

      <article class="refund-card">
        <div class="refund-card-head">
          <span class="refund-num">02 · WHAT TO INCLUDE</span>
          <span class="refund-badge">EN / KR SUPPORT</span>
        </div>
        <h2 class="refund-title">빠른 확인을 위한 안내 및 English Contact</h2>
        <p class="refund-summary">
          정책 내용 정정 또는 수정 요청 시에는 <strong>해당 브리핑 날짜(예: 2026-12-11)</strong>와 <strong>공식 기관 근거 링크</strong>를 함께 알려주시면 신속히 교차 검증 후 반영하겠습니다.
        </p>
        <div class="refund-meta-box">
          <div><strong>For International Readers &amp; Partners:</strong> If you notice outdated visa/travel details or wish to suggest a Korea hotspot or local partnership, please reach out via our contact channel above with the page URL.</div>
          <div><strong>운영 사이트:</strong> {html.escape(config.site_url)}</div>
        </div>
      </article>
    </section>
    """
