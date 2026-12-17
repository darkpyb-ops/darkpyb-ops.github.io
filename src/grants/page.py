"""맞춤 지원사업 공고(/grants/) HTML 본문 및 요약 카운트 렌더러."""

from __future__ import annotations

import html
from datetime import date, datetime, timedelta, timezone
from typing import Any

from src.grants.tagging import INDUSTRY_KEYWORDS, REGION_KEYWORDS

KST = timezone(timedelta(hours=9))

_TARGET_OPTIONS = (
    "소상공인",
    "중소기업",
    "예비창업자",
    "창업기업(7년 이내)",
    "기타",
)


def compute_grants_briefing_stats(
    grants_payload: dict[str, Any],
    today_kst: date | None = None,
) -> tuple[int, int]:
    """grants.json 데이터에서 (오늘 수집된 지원사업 N건, 이번 주 마감 N건)을 계산합니다."""
    ref_today = today_kst or datetime.now(KST).date()
    items = grants_payload.get("items", [])
    if not isinstance(items, list):
        return 0, 0

    new_today = 0
    closing_this_week = 0
    today_prefix = ref_today.isoformat()
    for item in items:
        if not isinstance(item, dict):
            continue
        fetched = str(item.get("fetched_at", ""))
        start_dt = str(item.get("start_date", ""))
        if fetched.startswith(today_prefix) or start_dt == today_prefix:
            new_today += 1
        end_raw = item.get("end_date")
        if end_raw:
            try:
                dday = (date.fromisoformat(str(end_raw)) - ref_today).days
                if 0 <= dday <= 7:
                    closing_this_week += 1
            except ValueError:
                pass
    return new_today, closing_this_week


def _sort_key_for_grant(item: dict[str, Any], ref_today: date) -> tuple[int, int, str]:
    end_raw = item.get("end_date")
    if not end_raw:
        return (2, 999999, str(item.get("title", "")))
    try:
        dday = (date.fromisoformat(str(end_raw)) - ref_today).days
    except ValueError:
        return (2, 999999, str(item.get("title", "")))
    if 0 <= dday <= 7:
        return (0, dday, str(item.get("title", "")))
    return (1, dday, str(item.get("title", "")))


def _render_grant_card_html(item: dict[str, Any], ref_today: date) -> str:
    title = html.escape(str(item.get("title", "")))
    agency = html.escape(str(item.get("agency", "")))
    source = str(item.get("source", ""))
    source_label = "기업마당" if source == "bizinfo" else "K-Startup"
    url = html.escape(str(item.get("url", "")))
    start_date = str(item.get("start_date", "") or "").strip()
    end_raw = item.get("end_date")

    if end_raw:
        period_str = f"{start_date} ~ {end_raw}" if start_date else f"~ {end_raw}"
        try:
            dday = (date.fromisoformat(str(end_raw)) - ref_today).days
            if dday == 0:
                dday_badge = '<span class="region-badge region-local">D-DAY</span>'
            elif 0 < dday <= 7:
                dday_badge = f'<span class="region-badge region-local">D-{dday}</span>'
            else:
                dday_badge = f'<span class="region-badge region-national">D-{dday}</span>'
        except ValueError:
            dday_badge = '<span class="region-badge region-national">공고 확인</span>'
    else:
        period_str = "상시 또는 공고 확인"
        dday_badge = '<span class="region-badge region-national">상시/공고확인</span>'

    regions = [str(r) for r in item.get("regions", [])] or ["전국"]
    industries = [str(i) for i in item.get("industries", [])] or ["업종 무관"]
    targets = [str(t) for t in item.get("targets", [])] or ["기타"]
    tags_html = "".join(
        f'<span class="tag-pill">#{html.escape(t)}</span>'
        for t in (regions[:2] + industries[:2] + targets[:2])
    )

    return f"""
        <article class="briefing-card is-open grant-card" data-grant-card="1"
          data-regions="{html.escape('|'.join(regions))}"
          data-industries="{html.escape('|'.join(industries))}"
          data-targets="{html.escape('|'.join(targets))}"
          data-end-date="{html.escape(str(end_raw or ''))}">
          <div class="card-summary-trigger" style="cursor:default;">
            <span class="card-index-col">{html.escape(source_label[:2])}</span>
            <div class="card-summary-main">
              <div class="card-meta-row">
                {dday_badge}
                <span class="cat-badge"><span class="cat-code">{html.escape(source_label)}</span>{agency}</span>
              </div>
              <h2 class="card-headline">{title}</h2>
              <p class="card-preview-line">접수기간: {html.escape(period_str)} &middot; 대상: {html.escape(', '.join(targets))}</p>
              <div class="card-tags-row" style="margin-top:8px;">{tags_html}</div>
            </div>
            <a class="source-btn" href="{url}" target="_blank" rel="noopener" style="align-self:center;white-space:nowrap;">공식 공고 보기 &#8599;</a>
          </div>
        </article>
    """


def render_grants_page_body(
    grants_payload: dict[str, Any],
    today_kst: date | None = None,
) -> str:
    """맞춤 지원사업 공고 필터 페이지(/grants/) 본문 HTML(SSR 목록 + 순수 JS 필터)을 반환합니다."""
    ref_today = today_kst or datetime.now(KST).date()
    raw_items = [it for it in grants_payload.get("items", []) if isinstance(it, dict)]
    sorted_items = sorted(raw_items, key=lambda x: _sort_key_for_grant(x, ref_today))

    urgent_items: list[dict[str, Any]] = []
    regular_items: list[dict[str, Any]] = []
    for item in sorted_items:
        end_raw = item.get("end_date")
        is_urgent = False
        if end_raw:
            try:
                dday = (date.fromisoformat(str(end_raw)) - ref_today).days
                is_urgent = 0 <= dday <= 7
            except ValueError:
                is_urgent = False
        if is_urgent:
            urgent_items.append(item)
        else:
            regular_items.append(item)

    urgent_html = (
        "\n".join(_render_grant_card_html(it, ref_today) for it in urgent_items)
        if urgent_items
        else '<div class="disclaimer-box">마감 7일 이내 공고가 없습니다.</div>'
    )
    regular_html = (
        "\n".join(_render_grant_card_html(it, ref_today) for it in regular_items)
        if regular_items
        else '<div class="disclaimer-box">표시할 지원사업 공고가 없습니다.</div>'
    )

    industry_opts = "".join(
        f'<option value="{html.escape(k)}">{html.escape(k)}</option>'
        for k in list(INDUSTRY_KEYWORDS.keys()) + ["업종 무관"]
    )
    region_opts = "".join(
        f'<option value="{html.escape(r)}">{html.escape(r)}</option>'
        for r in ["전국"] + list(REGION_KEYWORDS.keys())
    )
    target_opts = "".join(
        f'<option value="{html.escape(t)}">{html.escape(t)}</option>'
        for t in _TARGET_OPTIONS
    )
    counts = grants_payload.get("counts_by_source", {})
    total_cnt = len(sorted_items)

    return f"""
      <section class="hero-stage" id="hero-stage">
        <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
        <div class="hero-grain" aria-hidden="true"></div>
        <div class="hero-content">
          <div class="hero-hud-bar">
            <span class="hero-live-badge"><span class="pulse-dot"></span>GRANTS &amp; SUBSIDIES &middot; KST</span>
            <span class="hero-clock" id="live-kst-clock" aria-hidden="true">SEOUL 07:17:00 KST</span>
          </div>
          <div class="hero-grid">
            <div>
              <p class="hero-kicker">기업마당 &middot; K-Startup 실시간 공고 필터</p>
              <h1 class="issue-main-title">맞춤 지원사업 공고</h1>
              <p class="issue-opening-note">
                중소벤처기업부 <strong>기업마당</strong>과 창업진흥원 <strong>K-Startup</strong>의 공식 지원사업 공고를
                업종·지역·대상별로 바로 걸러 보고, 마감 7일 이내 공고를 최상단에서 확인하세요.
              </p>
            </div>
            <aside class="hero-spec-card">
              <p class="spec-label">GRANT INDEX STATUS</p>
              <div class="spec-rows">
                <div class="spec-row"><span class="spec-key">전체 진행 공고</span><span class="spec-val" id="grants-total-stat">{total_cnt}건</span></div>
                <div class="spec-row"><span class="spec-key">기업마당 / K-Startup</span><span class="spec-val">{int(counts.get("bizinfo", 0))} / {int(counts.get("kstartup", 0))}건</span></div>
                <div class="spec-row"><span class="spec-key">마감 7일 이내</span><span class="spec-val" id="grants-urgent-stat">{len(urgent_items)}건</span></div>
              </div>
              <a class="hero-cta-pill" href="../index.html">
                <span>오늘 브리핑으로 돌아가기</span>
                <span aria-hidden="true">&larr;</span>
              </a>
            </aside>
          </div>
        </div>
      </section>

      <section class="command-console" id="grants-console" aria-label="지원사업 맞춤 필터">
        <div class="filter-top-row" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;width:100%;">
          <label style="display:flex;flex-direction:column;gap:4px;font-size:0.8rem;font-weight:700;color:var(--ink);">
            업종
            <select id="grant-filter-industry" style="padding:9px 10px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:var(--ink);">
              <option value="ALL">전체 업종</option>
              {industry_opts}
            </select>
          </label>
          <label style="display:flex;flex-direction:column;gap:4px;font-size:0.8rem;font-weight:700;color:var(--ink);">
            지역
            <select id="grant-filter-region" style="padding:9px 10px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:var(--ink);">
              <option value="ALL">전체 지역</option>
              {region_opts}
            </select>
          </label>
          <label style="display:flex;flex-direction:column;gap:4px;font-size:0.8rem;font-weight:700;color:var(--ink);">
            대상
            <select id="grant-filter-target" style="padding:9px 10px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:var(--ink);">
              <option value="ALL">전체 대상</option>
              {target_opts}
            </select>
          </label>
          <label style="display:flex;flex-direction:column;gap:4px;font-size:0.8rem;font-weight:700;color:var(--ink);">
            검색어
            <input id="grant-filter-query" type="search" placeholder="공고명·기관명 검색..." style="padding:9px 10px;border-radius:10px;border:1px solid var(--border);background:var(--surface);color:var(--ink);" />
          </label>
        </div>
      </section>

      <div class="feed-header-row">
        <div class="feed-header-left">
          <span class="section-mono-title" style="color:var(--accent);">CLOSING WITHIN 7 DAYS</span>
          <span class="feed-hint">마감 7일 이내 우선 확인 공고</span>
        </div>
        <div class="feed-header-right">
          <span class="count-readout" id="grants-urgent-count">{len(urgent_items):02d} URGENT</span>
        </div>
      </div>

      <section id="grants-urgent-list" class="ledger-feed">
        {urgent_html}
      </section>

      <div class="feed-header-row" style="margin-top:26px;">
        <div class="feed-header-left">
          <span class="section-mono-title">ALL ACTIVE GRANTS</span>
          <span class="feed-hint">마감일 가까운 순 · 상시/공고확인 맨 끝 정렬</span>
        </div>
        <div class="feed-header-right">
          <span class="count-readout" id="grants-regular-count">{len(regular_items):02d} ITEMS</span>
        </div>
      </div>

      <section id="grants-list" class="ledger-feed">
        {regular_html}
      </section>

      <div class="disclaimer-box" style="margin-top:24px;">
        출처: 기업마당(중소벤처기업부), K-Startup(창업진흥원), 공공데이터포털 &middot;
        본 페이지의 지원사업 공고명·기관·접수기간·공식 URL은 각 공공 OpenAPI 원문을 변경 없이 그대로 제공합니다.
      </div>

      <script>
      (function () {{
        var selIndustry = document.getElementById('grant-filter-industry');
        var selRegion = document.getElementById('grant-filter-region');
        var selTarget = document.getElementById('grant-filter-target');
        var inputQuery = document.getElementById('grant-filter-query');
        var urgentWrap = document.getElementById('grants-urgent-list');
        var regularWrap = document.getElementById('grants-list');
        var urgentCountEl = document.getElementById('grants-urgent-count');
        var regularCountEl = document.getElementById('grants-regular-count');
        if (!selIndustry || !selRegion || !selTarget || !inputQuery || !urgentWrap || !regularWrap) return;

        var STORAGE_KEY = 'daily_briefing_grants_filters_v1';
        var allItems = [];

        function loadPrefs() {{
          try {{
            var saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{{}}');
            if (saved.industry) selIndustry.value = saved.industry;
            if (saved.region) selRegion.value = saved.region;
            if (saved.target) selTarget.value = saved.target;
            if (saved.query) inputQuery.value = saved.query;
          }} catch (e) {{}}
        }}

        function savePrefs() {{
          try {{
            localStorage.setItem(STORAGE_KEY, JSON.stringify({{
              industry: selIndustry.value,
              region: selRegion.value,
              target: selTarget.value,
              query: inputQuery.value
            }}));
          }} catch (e) {{}}
        }}

        function escHtml(s) {{
          return String(s || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
        }}

        function kstTodayDate() {{
          var now = new Date();
          var kst = new Date(now.getTime() + (9 * 60 + now.getTimezoneOffset()) * 60000);
          return new Date(kst.getFullYear(), kst.getMonth(), kst.getDate());
        }}

        function computeDday(endDateStr, todayObj) {{
          if (!endDateStr) return null;
          var parts = endDateStr.split('-');
          if (parts.length !== 3) return null;
          var endObj = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
          return Math.round((endObj.getTime() - todayObj.getTime()) / 86400000);
        }}

        function renderCard(item, dday) {{
          var srcLabel = item.source === 'bizinfo' ? '기업마당' : 'K-Startup';
          var periodText = item.end_date
            ? (item.start_date ? item.start_date + ' ~ ' + item.end_date : '~ ' + item.end_date)
            : '상시 또는 공고 확인';
          var badgeHtml = '';
          if (dday === null) {{
            badgeHtml = '<span class="region-badge region-national">상시/공고확인</span>';
          }} else if (dday === 0) {{
            badgeHtml = '<span class="region-badge region-local">D-DAY</span>';
          }} else if (dday > 0 && dday <= 7) {{
            badgeHtml = '<span class="region-badge region-local">D-' + dday + '</span>';
          }} else {{
            badgeHtml = '<span class="region-badge region-national">D-' + dday + '</span>';
          }}
          var tags = [].concat((item.regions || []).slice(0, 2), (item.industries || []).slice(0, 2), (item.targets || []).slice(0, 2));
          var tagsHtml = tags.map(function (t) {{ return '<span class="tag-pill">#' + escHtml(t) + '</span>'; }}).join('');
          return '<article class="briefing-card is-open grant-card">' +
            '<div class="card-summary-trigger" style="cursor:default;">' +
              '<span class="card-index-col">' + escHtml(srcLabel.slice(0, 2)) + '</span>' +
              '<div class="card-summary-main">' +
                '<div class="card-meta-row">' + badgeHtml +
                  '<span class="cat-badge"><span class="cat-code">' + escHtml(srcLabel) + '</span>' + escHtml(item.agency) + '</span>' +
                '</div>' +
                '<h2 class="card-headline">' + escHtml(item.title) + '</h2>' +
                '<p class="card-preview-line">접수기간: ' + escHtml(periodText) + ' &middot; 대상: ' + escHtml((item.targets || []).join(', ')) + '</p>' +
                '<div class="card-tags-row" style="margin-top:8px;">' + tagsHtml + '</div>' +
              '</div>' +
              '<a class="source-btn" href="' + escHtml(item.url) + '" target="_blank" rel="noopener" style="align-self:center;white-space:nowrap;">공식 공고 보기 &#8599;</a>' +
            '</div></article>';
        }}

        function applyGrantsFilter() {{
          savePrefs();
          var ind = selIndustry.value;
          var reg = selRegion.value;
          var tgt = selTarget.value;
          var q = (inputQuery.value || '').trim().toLowerCase();
          var todayObj = kstTodayDate();

          var filtered = allItems.filter(function (it) {{
            var indOk = ind === 'ALL' || (it.industries || []).indexOf(ind) !== -1;
            var regOk = reg === 'ALL' || (it.regions || []).indexOf(reg) !== -1;
            var tgtOk = tgt === 'ALL' || (it.targets || []).indexOf(tgt) !== -1;
            var text = ((it.title || '') + ' ' + (it.agency || '')).toLowerCase();
            var qOk = !q || text.indexOf(q) !== -1;
            return indOk && regOk && tgtOk && qOk;
          }});

          var urgent = [];
          var regular = [];
          filtered.forEach(function (it) {{
            var dday = computeDday(it.end_date, todayObj);
            if (dday !== null && dday >= 0 && dday <= 7) {{
              urgent.push({{ item: it, dday: dday }});
            }} else {{
              regular.push({{ item: it, dday: dday }});
            }}
          }});

          urgent.sort(function (a, b) {{ return a.dday - b.dday; }});
          regular.sort(function (a, b) {{
            if (a.dday === null && b.dday === null) return 0;
            if (a.dday === null) return 1;
            if (b.dday === null) return -1;
            return a.dday - b.dday;
          }});

          urgentWrap.innerHTML = urgent.length
            ? urgent.map(function (x) {{ return renderCard(x.item, x.dday); }}).join('')
            : '<div class="disclaimer-box">선택한 조건에 맞는 마감 7일 이내 공고가 없습니다.</div>';
          regularWrap.innerHTML = regular.length
            ? regular.map(function (x) {{ return renderCard(x.item, x.dday); }}).join('')
            : '<div class="disclaimer-box">선택한 조건에 맞는 지원사업 공고가 없습니다.</div>';
          if (urgentCountEl) urgentCountEl.textContent = String(urgent.length).padStart(2, '0') + ' URGENT';
          if (regularCountEl) regularCountEl.textContent = String(regular.length).padStart(2, '0') + ' ITEMS';
        }}

        loadPrefs();
        fetch('./grants.json')
          .then(function (r) {{ return r.json(); }})
          .then(function (data) {{
            allItems = Array.isArray(data.items) ? data.items : [];
            applyGrantsFilter();
          }})
          .catch(function () {{}});

        selIndustry.addEventListener('change', applyGrantsFilter);
        selRegion.addEventListener('change', applyGrantsFilter);
        selTarget.addEventListener('change', applyGrantsFilter);
        inputQuery.addEventListener('input', applyGrantsFilter);
      }})();
      </script>
    """
