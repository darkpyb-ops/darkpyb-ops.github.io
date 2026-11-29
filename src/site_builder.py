"""GitHub Pages 배포용 정적 웹 블로그(HTML/CSS/JS + RSS + Sitemap) 빌더."""

from __future__ import annotations

import html
import json
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

from src.config import SITE_OUTPUT_DIR, AppConfig
from src.harness import HARNESS_HISTORY_PATH
from src.models import BriefingCard, DailyIssue

KST = timezone(timedelta(hours=9))

CATEGORY_BADGE_CLASS = {
    "세금·절세": "badge-tax",
    "지원금·혜택": "badge-benefit",
    "소상공인·창업": "badge-biz",
    "국내거주 외국인": "badge-foreigner",
    "해외진출·체류": "badge-global",
    "법규·제도": "badge-law",
    "금융·생활": "badge-finance",
}

STYLE_CSS = """\
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css');

:root {
  --bg: #f8fafc;
  --surface: #ffffff;
  --surface-subtle: #f1f5f9;
  --border: #e2e8f0;
  --text-main: #0f172a;
  --text-secondary: #475569;
  --text-muted: #64748b;
  --accent: #1d4ed8;
  --accent-soft: #eff6ff;
  --summary-bg: #f8fafc;
  --summary-border: #3b82f6;
  --shadow: 0 1px 3px rgba(15, 23, 42, 0.05), 0 4px 12px rgba(15, 23, 42, 0.03);
}

[data-theme="dark"] {
  --bg: #0b1120;
  --surface: #111827;
  --surface-subtle: #1e293b;
  --border: #1f2937;
  --text-main: #f1f5f9;
  --text-secondary: #cbd5e1;
  --text-muted: #94a3b8;
  --accent: #60a5fa;
  --accent-soft: rgba(59, 130, 246, 0.15);
  --summary-bg: #172033;
  --summary-border: #60a5fa;
  --shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  padding: 0;
  font-family: "Pretendard Variable", Pretendard, -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
  background-color: var(--bg);
  color: var(--text-main);
  line-height: 1.68;
  -webkit-font-smoothing: antialiased;
}

a {
  color: var(--accent);
  text-decoration: none;
}

a:hover {
  text-decoration: underline;
}

.container {
  max-width: 820px;
  margin: 0 auto;
  padding: 0 20px;
}

.site-header {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  padding: 28px 0 24px;
}

.header-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}

.brand-link {
  font-size: 1.45rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--text-main);
  text-decoration: none;
}

.brand-link:hover {
  text-decoration: none;
  color: var(--accent);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--surface-subtle);
  color: var(--text-secondary);
  font-size: 0.84rem;
  font-weight: 600;
  cursor: pointer;
  text-decoration: none;
}

.icon-btn:hover {
  border-color: var(--accent);
  color: var(--accent);
  text-decoration: none;
}

.site-subtitle {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.96rem;
}

.filter-bar {
  margin: 24px 0 20px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 16px;
  box-shadow: var(--shadow);
}

.search-input {
  width: 100%;
  padding: 11px 14px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text-main);
  font-size: 0.95rem;
  font-family: inherit;
  margin-bottom: 12px;
}

.search-input:focus {
  outline: 2px solid var(--accent);
  border-color: transparent;
}

.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.filter-chip {
  padding: 5px 12px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface-subtle);
  color: var(--text-secondary);
  font-size: 0.83rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.filter-chip.active,
.filter-chip:hover {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}

.issue-hero {
  margin: 26px 0 18px;
}

.issue-date-label {
  display: inline-block;
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--accent);
  background: var(--accent-soft);
  padding: 4px 10px;
  border-radius: 6px;
  margin-bottom: 8px;
}

.issue-main-title {
  margin: 4px 0 10px;
  font-size: 1.6rem;
  line-height: 1.35;
  letter-spacing: -0.02em;
}

.issue-opening {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.98rem;
}

.briefing-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 18px;
  box-shadow: var(--shadow);
}

.card-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.card-num {
  font-size: 0.82rem;
  font-weight: 800;
  color: var(--text-muted);
  margin-right: 2px;
}

.cat-badge {
  font-size: 0.78rem;
  font-weight: 700;
  padding: 3px 9px;
  border-radius: 6px;
}

.badge-tax { background: #dbeafe; color: #1e40af; }
.badge-benefit { background: #dcfce7; color: #166534; }
.badge-biz { background: #ccfbf1; color: #0f766e; }
.badge-foreigner { background: #ffe4e6; color: #be123c; }
.badge-global { background: #e0e7ff; color: #3730a3; }
.badge-law { background: #fef3c7; color: #92400e; }
.badge-finance { background: #ede9fe; color: #5b21b6; }

[data-theme="dark"] .badge-tax { background: rgba(59, 130, 246, 0.22); color: #93c5fd; }
[data-theme="dark"] .badge-benefit { background: rgba(34, 197, 94, 0.2); color: #86efac; }
[data-theme="dark"] .badge-biz { background: rgba(20, 184, 166, 0.22); color: #5eead4; }
[data-theme="dark"] .badge-foreigner { background: rgba(244, 63, 94, 0.22); color: #fda4af; }
[data-theme="dark"] .badge-global { background: rgba(99, 102, 241, 0.24); color: #a5b4fc; }
[data-theme="dark"] .badge-law { background: rgba(245, 158, 11, 0.2); color: #fcd34d; }
[data-theme="dark"] .badge-finance { background: rgba(139, 92, 246, 0.22); color: #c4b5fd; }

.target-tag {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text-secondary);
  background: var(--surface-subtle);
  padding: 3px 8px;
  border-radius: 6px;
}

.card-headline {
  margin: 0 0 14px;
  font-size: 1.24rem;
  line-height: 1.4;
  letter-spacing: -0.015em;
}

.summary-callout {
  background: var(--summary-bg);
  border-left: 4px solid var(--summary-border);
  padding: 12px 15px;
  border-radius: 0 10px 10px 0;
  margin-bottom: 16px;
  font-weight: 600;
  font-size: 0.96rem;
}

.detail-grid {
  display: grid;
  gap: 12px;
  font-size: 0.94rem;
}

.detail-row strong {
  color: var(--text-main);
  display: block;
  font-size: 0.86rem;
  margin-bottom: 3px;
}

.detail-row p {
  margin: 0;
  color: var(--text-secondary);
}

.key-points-list {
  margin: 4px 0 0;
  padding-left: 18px;
  color: var(--text-secondary);
}

.key-points-list li {
  margin-bottom: 5px;
}

.card-footer {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px dashed var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 0.85rem;
  color: var(--text-muted);
}

.source-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-weight: 700;
  font-size: 0.86rem;
  color: var(--accent);
}

.section-divider {
  margin: 40px 0 18px;
  padding-bottom: 10px;
  border-bottom: 2px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}

.section-divider h2 {
  margin: 0;
  font-size: 1.2rem;
}

.archive-list {
  display: grid;
  gap: 12px;
  margin-bottom: 48px;
}

.archive-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 16px 20px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  text-decoration: none;
  color: var(--text-main);
  transition: transform 0.12s ease, border-color 0.12s ease;
}

.archive-item:hover {
  border-color: var(--accent);
  transform: translateY(-1px);
  text-decoration: none;
}

.archive-item-title {
  font-weight: 700;
  font-size: 1rem;
  margin-bottom: 4px;
}

.archive-item-sub {
  font-size: 0.84rem;
  color: var(--text-muted);
}

.archive-date {
  font-size: 0.84rem;
  font-weight: 700;
  color: var(--text-muted);
  white-space: nowrap;
}

.post-nav {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin: 32px 0 48px;
}

.post-nav a {
  flex: 1;
  padding: 14px 16px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  font-size: 0.9rem;
  font-weight: 600;
}

.disclaimer-box {
  background: var(--surface-subtle);
  border-radius: 12px;
  padding: 16px 18px;
  font-size: 0.83rem;
  color: var(--text-muted);
  margin: 28px 0 40px;
}

.site-footer {
  border-top: 1px solid var(--border);
  padding: 28px 0 40px;
  text-align: center;
  font-size: 0.84rem;
  color: var(--text-muted);
}

.hidden {
  display: none !important;
}

@media (max-width: 600px) {
  .issue-main-title { font-size: 1.32rem; }
  .briefing-card { padding: 18px; }
  .archive-item { flex-direction: column; align-items: flex-start; gap: 6px; }
}
"""

APP_JS = """\
(function () {
  const root = document.documentElement;
  const savedTheme = localStorage.getItem('briefing-theme');
  if (savedTheme === 'dark' || (!savedTheme && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    root.setAttribute('data-theme', 'dark');
  }

  const themeBtn = document.getElementById('theme-toggle');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('briefing-theme', next);
    });
  }

  const copyBtn = document.getElementById('copy-link-btn');
  if (copyBtn) {
    copyBtn.addEventListener('click', function () {
      navigator.clipboard.writeText(window.location.href).then(function () {
        const orig = copyBtn.textContent;
        copyBtn.textContent = '링크 복사됨';
        setTimeout(function () { copyBtn.textContent = orig; }, 1800);
      });
    });
  }

  const searchInput = document.getElementById('search-input');
  const chips = document.querySelectorAll('.filter-chip');
  const filterableCards = document.querySelectorAll('[data-filter-card]');
  const filterEmpty = document.getElementById('filter-empty-state');

  if (!searchInput && chips.length === 0) return;

  let activeCat = 'ALL';

  function applyFilter() {
    const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
    let visibleCount = 0;

    filterableCards.forEach(function (card) {
      const cat = card.getAttribute('data-category') || '';
      const text = (card.getAttribute('data-search-text') || '').toLowerCase();
      const catMatch = activeCat === 'ALL' || cat === activeCat || text.indexOf(activeCat.toLowerCase()) !== -1;
      const queryMatch = !query || text.indexOf(query) !== -1;

      if (catMatch && queryMatch) {
        card.classList.remove('hidden');
        visibleCount += 1;
      } else {
        card.classList.add('hidden');
      }
    });

    if (filterEmpty) {
      filterEmpty.classList.toggle('hidden', visibleCount > 0);
    }
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      chips.forEach(function (c) { c.classList.remove('active'); });
      chip.classList.add('active');
      activeCat = chip.getAttribute('data-chip') || 'ALL';
      applyFilter();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', applyFilter);
  }
})();
"""


def _render_card_html(card: BriefingCard, idx: int, issue_date: str | None = None) -> str:
    badge_cls = CATEGORY_BADGE_CLASS.get(card.category, "badge-benefit")
    tags_html = "".join(
        f'<span class="target-tag">#{html.escape(tag)}</span>' for tag in card.target_tags
    )
    points_html = "".join(
        f"<li>{html.escape(pt)}</li>" for pt in card.key_points
    )
    date_badge = (
        f'<span class="target-tag">{html.escape(issue_date)}</span>'
        if issue_date
        else ""
    )
    searchable_blob = " ".join(
        [
            card.category,
            " ".join(card.target_tags),
            card.headline,
            card.one_line_summary,
            card.eligibility,
            " ".join(card.key_points),
            card.source_name,
        ]
    )

    return f"""
    <article class="briefing-card" data-filter-card="1" data-category="{html.escape(card.category)}" data-search-text="{html.escape(searchable_blob)}">
      <div class="card-meta-row">
        <span class="card-num">{idx:02d}</span>
        <span class="cat-badge {badge_cls}">{html.escape(card.category)}</span>
        {tags_html}
        {date_badge}
      </div>
      <h3 class="card-headline">{html.escape(card.headline)}</h3>
      <div class="summary-callout">{html.escape(card.one_line_summary)}</div>
      <div class="detail-grid">
        <div class="detail-row">
          <strong>적용·지원 대상</strong>
          <p>{html.escape(card.eligibility)}</p>
        </div>
        <div class="detail-row">
          <strong>핵심 내용</strong>
          <ul class="key-points-list">
            {points_html}
          </ul>
        </div>
        <div class="detail-row">
          <strong>신청·확인 안내</strong>
          <p>{html.escape(card.action_guide)}</p>
        </div>
      </div>
      <div class="card-footer">
        <span>출처: {html.escape(card.source_name)}</span>
        <a class="source-btn" href="{html.escape(card.source_url)}" target="_blank" rel="noopener noreferrer">
          공식 원문 확인하기 &rarr;
        </a>
      </div>
    </article>
    """


def _render_layout(
    *,
    page_title: str,
    meta_desc: str,
    canonical_url: str,
    root_prefix: str,
    config: AppConfig,
    body_html: str,
) -> str:
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="google-site-verification" content="WNeliHvJiYr8f5ap7gdINqKD2b3sm8LRc7n4EWnV0GM" />
  <meta name="naver-site-verification" content="a11534c7d8f9561bf80e0cce91f68e696a94ace6" />
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{html.escape(page_title)}" />
  <meta property="og:description" content="{html.escape(meta_desc)}" />
  <meta property="og:url" content="{html.escape(canonical_url)}" />
  <link rel="canonical" href="{html.escape(canonical_url)}" />
  <link rel="stylesheet" href="{root_prefix}assets/style.css" />
</head>
<body>
  <header class="site-header">
    <div class="container">
      <div class="header-top">
        <a class="brand-link" href="{root_prefix}index.html">{html.escape(config.site_title)}</a>
        <div class="header-actions">
          <button class="icon-btn" id="theme-toggle" type="button">테마 전환</button>
        </div>
      </div>
      <p class="site-subtitle">{html.escape(config.site_subtitle)}</p>
    </div>
  </header>

  <main class="container">
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div>&copy; {datetime.now(KST).year} {html.escape(config.site_title)} &middot; GitHub Actions로 매일 아침 자동 업데이트됩니다.</div>
    </div>
  </footer>
  <script src="{root_prefix}assets/app.js"></script>
</body>
</html>
"""


def _build_rss_xml(issues: list[DailyIssue], config: AppConfig) -> str:
    items_xml: list[str] = []
    for issue in issues[:20]:
        link = f"{config.site_url}/posts/{issue.date}.html"
        dt = datetime.strptime(issue.date, "%Y-%m-%d").replace(
            hour=7, minute=30, tzinfo=KST
        )
        pub_date = format_datetime(dt)
        desc_parts = [f"<p>{html.escape(issue.opening_note)}</p><ul>"]
        for c in issue.cards:
            desc_parts.append(
                f"<li><strong>[{html.escape(c.category)}] {html.escape(c.headline)}</strong>: "
                f"{html.escape(c.one_line_summary)}</li>"
            )
        desc_parts.append("</ul>")
        desc_cdata = "".join(desc_parts)

        items_xml.append(
            f"""    <item>
      <title>{html.escape(f"[{issue.date}] {issue.issue_title}")}</title>
      <link>{html.escape(link)}</link>
      <guid>{html.escape(link)}</guid>
      <pubDate>{pub_date}</pubDate>
      <description><![CDATA[{desc_cdata}]]></description>
    </item>"""
        )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{html.escape(config.site_title)}</title>
    <link>{html.escape(config.site_url)}</link>
    <description>{html.escape(config.site_subtitle)}</description>
    <language>ko</language>
{chr(10).join(items_xml)}
  </channel>
</rss>
"""


def _build_sitemap_xml(issues: list[DailyIssue], config: AppConfig) -> str:
    urls = [f"  <url><loc>{html.escape(config.site_url)}/</loc></url>"]
    for issue in issues:
        post_url = f"{config.site_url}/posts/{issue.date}.html"
        urls.append(
            f"  <url><loc>{html.escape(post_url)}</loc><lastmod>{issue.date}</lastmod></url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )


def build_static_site(
    issues: list[DailyIssue],
    config: AppConfig,
    output_dir: Path = SITE_OUTPUT_DIR,
) -> Path:
    """저장된 전체 DailyIssue를 바탕으로 정적 웹사이트(site/)를 생성합니다."""
    assets_dir = output_dir / "assets"
    posts_out_dir = output_dir / "posts"
    assets_dir.mkdir(parents=True, exist_ok=True)
    posts_out_dir.mkdir(parents=True, exist_ok=True)

    # GitHub Pages에서 언더스코어나 정적 파일 누락 방지를 위한 .nojekyll 생성
    (output_dir / ".nojekyll").write_text("", encoding="utf-8")
    (assets_dir / "style.css").write_text(STYLE_CSS, encoding="utf-8")
    (assets_dir / "app.js").write_text(APP_JS, encoding="utf-8")

    # 1. 개별 날짜 포스트 페이지 생성
    for i, issue in enumerate(issues):
        cards_html = "\n".join(
            _render_card_html(card, idx)
            for idx, card in enumerate(issue.cards, start=1)
        )
        prev_issue = issues[i + 1] if i + 1 < len(issues) else None
        next_issue = issues[i - 1] if i > 0 else None

        prev_link = (
            f'<a href="{prev_issue.date}.html">&larr; 이전 브리핑 ({prev_issue.date})</a>'
            if prev_issue
            else '<span></span>'
        )
        next_link = (
            f'<a style="text-align:right" href="{next_issue.date}.html">다음 브리핑 ({next_issue.date}) &rarr;</a>'
            if next_issue
            else '<span></span>'
        )

        post_body = f"""
        <section class="issue-hero">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <span class="issue-date-label">{html.escape(issue.date)} 데일리 브리핑</span>
            <button class="icon-btn" id="copy-link-btn" type="button">링크 복사</button>
          </div>
          <h1 class="issue-main-title">{html.escape(issue.issue_title)}</h1>
          <p class="issue-opening">{html.escape(issue.opening_note)}</p>
        </section>

        {cards_html}

        <div class="disclaimer-box">
          본 브리핑은 공공데이터포털 및 관계 부처 공식 발표 자료를 바탕으로 요약되었습니다.
          개별 소득·재산·연령에 따른 최종 적용 여부는 각 카드 하단의 공식 원문 링크에서 반드시 확인하시기 바랍니다.
        </div>

        <nav class="post-nav">
          {prev_link}
          {next_link}
        </nav>
        """
        post_html = _render_layout(
            page_title=f"[{issue.date}] {issue.issue_title} | {config.site_title}",
            meta_desc=issue.opening_note,
            canonical_url=f"{config.site_url}/posts/{issue.date}.html",
            root_prefix="../",
            config=config,
            body_html=post_body,
        )
        (posts_out_dir / f"{issue.date}.html").write_text(post_html, encoding="utf-8")

    # 2. 메인 인덱스 페이지 생성 (최신 호 전면 배치 + 검색·카테고리 필터 + 지난 호 아카이브)
    if issues:
        latest = issues[0]
        latest_cards_html = "\n".join(
            _render_card_html(card, idx)
            for idx, card in enumerate(latest.cards, start=1)
        )
        older_cards_html = "\n".join(
            _render_card_html(card, idx, issue_date=older.date)
            for older in issues[1:15]
            for idx, card in enumerate(older.cards, start=1)
        )
        archive_items_html = "\n".join(
            f"""
            <a class="archive-item" href="posts/{html.escape(iss.date)}.html">
              <div>
                <div class="archive-item-title">{html.escape(iss.issue_title)}</div>
                <div class="archive-item-sub">{html.escape(" · ".join(c.category for c in iss.cards))} ({len(iss.cards)}건)</div>
              </div>
              <span class="archive-date">{html.escape(iss.date)}</span>
            </a>
            """
            for iss in issues
        )

        index_body = f"""
        <section class="filter-bar" aria-label="브리핑 검색 및 분야 필터">
          <input
            type="search"
            id="search-input"
            class="search-input"
            placeholder="관심 키워드 검색 (예: 연말정산, 소상공인, 비자, 해외취업, 수출바우처, 청년...)"
          />
          <div class="chip-row">
            <button class="filter-chip active" type="button" data-chip="ALL">전체 보기</button>
            <button class="filter-chip" type="button" data-chip="세금·절세">세금·절세</button>
            <button class="filter-chip" type="button" data-chip="지원금·혜택">지원금·혜택</button>
            <button class="filter-chip" type="button" data-chip="소상공인·창업">소상공인·창업</button>
            <button class="filter-chip" type="button" data-chip="국내거주 외국인">국내거주 외국인</button>
            <button class="filter-chip" type="button" data-chip="해외진출·체류">해외진출·체류</button>
            <button class="filter-chip" type="button" data-chip="법규·제도">법규·제도</button>
            <button class="filter-chip" type="button" data-chip="금융·생활">금융·생활</button>
          </div>
        </section>

        <section class="issue-hero">
          <span class="issue-date-label">최신 브리핑 &middot; {html.escape(latest.date)}</span>
          <h1 class="issue-main-title">{html.escape(latest.issue_title)}</h1>
          <p class="issue-opening">{html.escape(latest.opening_note)}</p>
        </section>

        <section id="cards-feed">
          {latest_cards_html}
          {older_cards_html}
          <div id="filter-empty-state" class="disclaimer-box hidden">
            선택하신 검색어·필터에 해당하는 브리핑 항목이 없습니다. 다른 키워드로 검색해 보세요.
          </div>
        </section>

        <div class="section-divider">
          <h2>일자별 브리핑 아카이브</h2>
          <span style="font-size:0.85rem; color:var(--text-muted);">총 {len(issues)}호 발행</span>
        </div>
        <section class="archive-list">
          {archive_items_html}
        </section>
        """
    else:
        index_body = '<div class="disclaimer-box">아직 발행된 브리핑이 없습니다.</div>'

    index_html = _render_layout(
        page_title=config.site_title,
        meta_desc=config.site_subtitle,
        canonical_url=f"{config.site_url}/",
        root_prefix="",
        config=config,
        body_html=index_body,
    )
    (output_dir / "index.html").write_text(index_html, encoding="utf-8")

    # 3. RSS 2.0 & Sitemap & robots.txt & JSON API 생성
    (output_dir / "feed.xml").write_text(_build_rss_xml(issues, config), encoding="utf-8")
    (output_dir / "sitemap.xml").write_text(
        _build_sitemap_xml(issues, config), encoding="utf-8"
    )
    (output_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {config.site_url}/sitemap.xml\n",
        encoding="utf-8",
    )
    (output_dir / "issues.json").write_text(
        json.dumps([iss.to_dict() for iss in issues[:30]], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 4. 하네스 관측성(Observability) 헬스 엔드포인트 (status.json - 주간 모니터링 봇 연동용)
    recent_runs: list[dict] = []
    if HARNESS_HISTORY_PATH.exists():
        try:
            loaded_runs = json.loads(HARNESS_HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded_runs, list):
                recent_runs = loaded_runs[-7:]
        except Exception:
            recent_runs = []

    status_payload = {
        "site_url": config.site_url,
        "built_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
        "total_issues": len(issues),
        "latest_issue_date": issues[0].date if issues else None,
        "latest_issue_title": issues[0].issue_title if issues else None,
        "recent_7_harness_runs": recent_runs,
    }
    (output_dir / "status.json").write_text(
        json.dumps(status_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return output_dir
