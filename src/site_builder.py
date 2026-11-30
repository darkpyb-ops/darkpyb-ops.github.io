"""GitHub Pages 배포용 모던 에디토리얼 매거진(HTML/CSS/JS + RSS + Sitemap) 빌더."""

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

CATEGORY_ICONS = {
    "세금·절세": "💰",
    "지원금·혜택": "🎁",
    "소상공인·창업": "🏪",
    "국내거주 외국인": "🌏",
    "해외진출·체류": "✈️",
    "법규·제도": "⚖️",
    "금융·생활": "📈",
}

STYLE_CSS = """\
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css');

:root {
  --bg: #f4f6fb;
  --bg-mesh-1: rgba(99, 102, 241, 0.08);
  --bg-mesh-2: rgba(16, 185, 129, 0.07);
  --surface: #ffffff;
  --surface-subtle: #f8fafc;
  --surface-bento: #f8fafc;
  --nav-bg: rgba(255, 255, 255, 0.82);
  --border: rgba(226, 232, 240, 0.9);
  --border-strong: #cbd5e1;
  --text-main: #0f172a;
  --text-secondary: #334155;
  --text-muted: #64748b;
  --accent: #4f46e5;
  --accent-hover: #4338ca;
  --accent-soft: #eef2ff;
  --shadow-sm: 0 2px 8px rgba(15, 23, 42, 0.04);
  --shadow-card: 0 10px 30px -10px rgba(15, 23, 42, 0.07), 0 2px 6px rgba(15, 23, 42, 0.03);
  --shadow-hover: 0 20px 40px -12px rgba(79, 70, 229, 0.14), 0 4px 12px rgba(15, 23, 42, 0.05);
}

[data-theme="dark"] {
  --bg: #070b14;
  --bg-mesh-1: rgba(99, 102, 241, 0.14);
  --bg-mesh-2: rgba(20, 184, 166, 0.1);
  --surface: #111827;
  --surface-subtle: #1e293b;
  --surface-bento: rgba(30, 41, 59, 0.55);
  --nav-bg: rgba(11, 17, 32, 0.82);
  --border: rgba(51, 65, 85, 0.75);
  --border-strong: #334155;
  --text-main: #f8fafc;
  --text-secondary: #cbd5e1;
  --text-muted: #94a3b8;
  --accent: #818cf8;
  --accent-hover: #a5b4fc;
  --accent-soft: rgba(99, 102, 241, 0.18);
  --shadow-sm: 0 2px 10px rgba(0, 0, 0, 0.35);
  --shadow-card: 0 14px 34px -10px rgba(0, 0, 0, 0.55);
  --shadow-hover: 0 22px 44px -12px rgba(99, 102, 241, 0.28);
}

* {
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
}

body {
  margin: 0;
  padding: 0;
  font-family: "Pretendard Variable", Pretendard, -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
  background-color: var(--bg);
  background-image:
    radial-gradient(at 0% 0%, var(--bg-mesh-1) 0px, transparent 50%),
    radial-gradient(at 100% 10%, var(--bg-mesh-2) 0px, transparent 50%);
  background-attachment: fixed;
  color: var(--text-main);
  line-height: 1.68;
  -webkit-font-smoothing: antialiased;
}

a {
  color: var(--accent);
  text-decoration: none;
  transition: color 0.15s ease;
}

.container {
  max-width: 880px;
  margin: 0 auto;
  padding: 0 20px;
}

/* Sticky Glass Navbar */
.site-nav {
  position: sticky;
  top: 0;
  z-index: 50;
  background: var(--nav-bg);
  backdrop-filter: blur(18px) saturate(180%);
  -webkit-backdrop-filter: blur(18px) saturate(180%);
  border-bottom: 1px solid var(--border);
  padding: 14px 0;
}

.nav-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.brand-wrap {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
}

.brand-logo-mark {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%);
  color: #ffffff;
  font-weight: 900;
  font-size: 1rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(79, 70, 229, 0.32);
}

.brand-link {
  font-size: 1.18rem;
  font-weight: 850;
  letter-spacing: -0.03em;
  color: var(--text-main);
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
  padding: 7px 13px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-secondary);
  font-size: 0.82rem;
  font-weight: 700;
  cursor: pointer;
  text-decoration: none;
  box-shadow: var(--shadow-sm);
  transition: all 0.16s ease;
}

.icon-btn:hover {
  border-color: var(--accent);
  color: var(--accent);
  transform: translateY(-1px);
  text-decoration: none;
}

/* Eye-Catching Mesh Gradient Hero */
.hero-banner {
  position: relative;
  overflow: hidden;
  margin: 26px 0 0;
  padding: 36px 34px 34px;
  border-radius: 26px;
  background:
    radial-gradient(circle at 88% 18%, rgba(56, 189, 248, 0.34) 0%, transparent 45%),
    radial-gradient(circle at 12% 85%, rgba(168, 85, 247, 0.32) 0%, transparent 50%),
    linear-gradient(135deg, #0f172a 0%, #1e1b4b 52%, #172554 100%);
  color: #ffffff;
  box-shadow: 0 22px 45px -16px rgba(15, 23, 42, 0.45);
}

.hero-eyebrow-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 16px;
}

.live-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 13px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.2);
  font-size: 0.79rem;
  font-weight: 800;
  letter-spacing: 0.02em;
  color: #e0e7ff;
  backdrop-filter: blur(8px);
}

.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #34d399;
  box-shadow: 0 0 0 4px rgba(52, 211, 153, 0.25);
  animation: pulseDot 2.2s infinite;
}

@keyframes pulseDot {
  0%, 100% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.2); opacity: 0.75; }
}

.reading-pill {
  font-size: 0.8rem;
  font-weight: 600;
  color: rgba(226, 232, 240, 0.88);
  background: rgba(15, 23, 42, 0.4);
  padding: 5px 12px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.12);
}

.issue-main-title {
  margin: 0 0 16px;
  font-size: clamp(1.55rem, 3.6vw, 2.25rem);
  font-weight: 850;
  line-height: 1.3;
  letter-spacing: -0.03em;
  color: #ffffff;
  word-break: keep-all;
}

.issue-opening-box {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 16px;
  padding: 14px 18px;
  color: rgba(241, 245, 249, 0.92);
  font-size: 0.95rem;
  line-height: 1.62;
  backdrop-filter: blur(8px);
}

.site-tagline-bar {
  margin-top: 14px;
  font-size: 0.83rem;
  color: rgba(199, 210, 254, 0.82);
  display: flex;
  align-items: center;
  gap: 6px;
}

/* Floating Command Filter Bar */
.filter-bar {
  margin: 20px 0 28px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 22px;
  padding: 18px 20px;
  box-shadow: var(--shadow-card);
}

.search-wrap {
  position: relative;
  display: flex;
  align-items: center;
  margin-bottom: 14px;
}

.search-icon {
  position: absolute;
  left: 15px;
  font-size: 1rem;
  pointer-events: none;
  opacity: 0.65;
}

.search-input {
  width: 100%;
  padding: 13px 16px 13px 42px;
  border-radius: 14px;
  border: 1.5px solid var(--border);
  background: var(--surface-subtle);
  color: var(--text-main);
  font-size: 0.95rem;
  font-weight: 500;
  font-family: inherit;
  transition: all 0.18s ease;
}

.search-input:focus {
  outline: none;
  border-color: var(--accent);
  background: var(--surface);
  box-shadow: 0 0 0 4px var(--accent-soft);
}

.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 14px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface-subtle);
  color: var(--text-secondary);
  font-size: 0.84rem;
  font-weight: 700;
  font-family: inherit;
  cursor: pointer;
  transition: all 0.16s cubic-bezier(0.16, 1, 0.3, 1);
}

.filter-chip:hover {
  border-color: var(--accent);
  color: var(--accent);
  transform: translateY(-1px);
}

.filter-chip.active {
  background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%);
  border-color: transparent;
  color: #ffffff;
  box-shadow: 0 6px 16px -4px rgba(79, 70, 229, 0.45);
}

.feed-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 0 4px 14px;
  font-size: 0.86rem;
  font-weight: 700;
  color: var(--text-muted);
}

/* Category Accent Variables per Card */
.briefing-card {
  --card-accent: #4f46e5;
  --card-soft: rgba(79, 70, 229, 0.08);
  position: relative;
  overflow: hidden;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 24px;
  padding: 28px 28px 24px;
  margin-bottom: 22px;
  box-shadow: var(--shadow-card);
  transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.22s ease, border-color 0.22s ease;
}

.briefing-card::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 5px;
  background: var(--card-accent);
}

.briefing-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-hover);
  border-color: var(--border-strong);
}

.card-accent-tax { --card-accent: linear-gradient(90deg, #2563eb, #38bdf8); --card-solid: #2563eb; }
.card-accent-benefit { --card-accent: linear-gradient(90deg, #059669, #34d399); --card-solid: #059669; }
.card-accent-biz { --card-accent: linear-gradient(90deg, #0d9488, #2dd4bf); --card-solid: #0d9488; }
.card-accent-foreigner { --card-accent: linear-gradient(90deg, #e11d48, #fb7185); --card-solid: #e11d48; }
.card-accent-global { --card-accent: linear-gradient(90deg, #4f46e5, #818cf8); --card-solid: #4f46e5; }
.card-accent-law { --card-accent: linear-gradient(90deg, #d97706, #fbbf24); --card-solid: #d97706; }
.card-accent-finance { --card-accent: linear-gradient(90deg, #7c3aed, #c084fc); --card-solid: #7c3aed; }

.card-top-bar {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 14px;
}

.card-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
}

.card-num-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 34px;
  height: 28px;
  padding: 0 9px;
  border-radius: 9px;
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  font-size: 0.82rem;
  font-weight: 900;
  font-variant-numeric: tabular-nums;
  color: var(--text-main);
}

.cat-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.8rem;
  font-weight: 800;
  padding: 4px 11px;
  border-radius: 999px;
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
  font-size: 0.77rem;
  font-weight: 700;
  color: var(--text-muted);
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  padding: 3px 9px;
  border-radius: 999px;
}

.card-headline {
  margin: 0 0 16px;
  font-size: 1.34rem;
  font-weight: 820;
  line-height: 1.38;
  letter-spacing: -0.022em;
  word-break: keep-all;
}

/* Key Summary Highlight Box */
.summary-callout {
  position: relative;
  background: linear-gradient(135deg, var(--accent-soft) 0%, var(--surface-subtle) 100%);
  border: 1px solid rgba(99, 102, 241, 0.2);
  padding: 15px 18px;
  border-radius: 16px;
  margin-bottom: 18px;
}

.summary-label {
  display: inline-block;
  font-size: 0.73rem;
  font-weight: 850;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--accent);
  margin-bottom: 4px;
}

.summary-text {
  margin: 0;
  font-weight: 700;
  font-size: 0.98rem;
  color: var(--text-main);
  line-height: 1.55;
}

/* Bento Detail Grid */
.bento-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 12px;
}

.bento-box {
  background: var(--surface-bento);
  border: 1px solid var(--border);
  border-radius: 15px;
  padding: 14px 16px;
}

.bento-box-full {
  grid-column: 1 / -1;
}

.bento-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.82rem;
  font-weight: 800;
  color: var(--text-main);
  margin-bottom: 6px;
}

.bento-box p {
  margin: 0;
  font-size: 0.91rem;
  color: var(--text-secondary);
  line-height: 1.58;
}

.key-points-list {
  list-style: none;
  margin: 6px 0 0;
  padding: 0;
  display: grid;
  gap: 8px;
}

.key-points-list li {
  position: relative;
  padding-left: 22px;
  font-size: 0.93rem;
  color: var(--text-secondary);
  line-height: 1.58;
}

.key-points-list li::before {
  content: "✓";
  position: absolute;
  left: 0;
  top: 1px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 0.72rem;
  font-weight: 900;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.card-footer {
  margin-top: 18px;
  padding-top: 15px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.source-agency {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.83rem;
  font-weight: 600;
  color: var(--text-muted);
}

.source-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 800;
  font-size: 0.84rem;
  text-decoration: none;
  transition: all 0.18s ease;
}

.source-btn:hover {
  background: var(--accent);
  color: #ffffff;
  text-decoration: none;
  transform: translateX(2px);
}

/* Magazine Archive List */
.section-divider {
  margin: 48px 0 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.section-divider h2 {
  margin: 0;
  font-size: 1.28rem;
  font-weight: 850;
  letter-spacing: -0.02em;
}

.vol-count-badge {
  font-size: 0.8rem;
  font-weight: 700;
  padding: 4px 11px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-muted);
}

.archive-list {
  display: grid;
  gap: 12px;
  margin-bottom: 52px;
}

.archive-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 18px 22px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 18px;
  text-decoration: none;
  color: var(--text-main);
  box-shadow: var(--shadow-sm);
  transition: all 0.18s ease;
}

.archive-item:hover {
  border-color: var(--accent);
  transform: translateY(-2px);
  box-shadow: var(--shadow-card);
  text-decoration: none;
}

.archive-left {
  display: flex;
  align-items: center;
  gap: 14px;
}

.vol-badge {
  padding: 6px 10px;
  border-radius: 10px;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 0.76rem;
  font-weight: 850;
  white-space: nowrap;
}

.archive-item-title {
  font-weight: 780;
  font-size: 1.02rem;
  margin-bottom: 3px;
}

.archive-item-sub {
  font-size: 0.82rem;
  color: var(--text-muted);
}

.archive-date {
  font-size: 0.84rem;
  font-weight: 750;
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
  padding: 16px 18px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  font-size: 0.9rem;
  font-weight: 700;
  box-shadow: var(--shadow-sm);
  transition: all 0.16s ease;
}

.post-nav a:hover {
  border-color: var(--accent);
  transform: translateY(-2px);
  text-decoration: none;
}

.disclaimer-box {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 16px 20px;
  font-size: 0.83rem;
  color: var(--text-muted);
  margin: 28px 0 40px;
}

.site-footer {
  border-top: 1px solid var(--border);
  padding: 32px 0 46px;
  text-align: center;
  font-size: 0.84rem;
  color: var(--text-muted);
}

.hidden {
  display: none !important;
}

@media (max-width: 680px) {
  .hero-banner { padding: 26px 22px 24px; border-radius: 20px; }
  .briefing-card { padding: 22px 18px 20px; border-radius: 20px; }
  .bento-grid { grid-template-columns: 1fr; }
  .card-headline { font-size: 1.18rem; }
  .archive-item { flex-direction: column; align-items: flex-start; gap: 10px; }
  .archive-left { align-items: flex-start; }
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
  function syncThemeLabel() {
    if (!themeBtn) return;
    const isDark = root.getAttribute('data-theme') === 'dark';
    themeBtn.textContent = isDark ? '☀️ 라이트' : '🌙 다크';
  }
  syncThemeLabel();

  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('briefing-theme', next);
      syncThemeLabel();
    });
  }

  const copyBtn = document.getElementById('copy-link-btn');
  if (copyBtn) {
    copyBtn.addEventListener('click', function () {
      navigator.clipboard.writeText(window.location.href).then(function () {
        const orig = copyBtn.textContent;
        copyBtn.textContent = '✓ 복사 완료!';
        setTimeout(function () { copyBtn.textContent = orig; }, 1800);
      });
    });
  }

  const searchInput = document.getElementById('search-input');
  const chips = document.querySelectorAll('.filter-chip');
  const filterableCards = document.querySelectorAll('[data-filter-card]');
  const filterEmpty = document.getElementById('filter-empty-state');
  const visibleCounter = document.getElementById('visible-count-label');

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

    if (visibleCounter) {
      visibleCounter.textContent = '브리핑 카드 ' + visibleCount + '건';
    }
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

CARD_ACCENT_CLASS = {
    "세금·절세": "card-accent-tax",
    "지원금·혜택": "card-accent-benefit",
    "소상공인·창업": "card-accent-biz",
    "국내거주 외국인": "card-accent-foreigner",
    "해외진출·체류": "card-accent-global",
    "법규·제도": "card-accent-law",
    "금융·생활": "card-accent-finance",
}


def _render_card_html(card: BriefingCard, idx: int, issue_date: str | None = None) -> str:
    badge_cls = CATEGORY_BADGE_CLASS.get(card.category, "badge-benefit")
    accent_cls = CARD_ACCENT_CLASS.get(card.category, "card-accent-benefit")
    cat_icon = CATEGORY_ICONS.get(card.category, "📌")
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
    <article class="briefing-card {accent_cls}" data-filter-card="1" data-category="{html.escape(card.category)}" data-search-text="{html.escape(searchable_blob)}">
      <div class="card-top-bar">
        <div class="card-meta-row">
          <span class="card-num-pill">{idx:02d}</span>
          <span class="cat-badge {badge_cls}">{cat_icon} {html.escape(card.category)}</span>
          {tags_html}
          {date_badge}
        </div>
      </div>
      <h3 class="card-headline">{html.escape(card.headline)}</h3>
      <div class="summary-callout">
        <span class="summary-label">💡 핵심 한 줄 요약</span>
        <p class="summary-text">{html.escape(card.one_line_summary)}</p>
      </div>
      <div class="bento-grid">
        <div class="bento-box bento-box-full">
          <div class="bento-title">✨ 꼭 챙길 핵심 내용</div>
          <ul class="key-points-list">
            {points_html}
          </ul>
        </div>
        <div class="bento-box">
          <div class="bento-title">🎯 누구에게 해당되나요?</div>
          <p>{html.escape(card.eligibility)}</p>
        </div>
        <div class="bento-box">
          <div class="bento-title">📌 신청·확인 방법</div>
          <p>{html.escape(card.action_guide)}</p>
        </div>
      </div>
      <div class="card-footer">
        <span class="source-agency">🏛 공식 출처: {html.escape(card.source_name)}</span>
        <a class="source-btn" href="{html.escape(card.source_url)}" target="_blank" rel="noopener noreferrer">
          공식 원문 보러가기 &rarr;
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
  <script async src="https://www.googletagmanager.com/gtm.js?id=GTM-PDP67D77"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
  </script>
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
  <nav class="site-nav">
    <div class="container nav-inner">
      <a class="brand-wrap" href="{root_prefix}index.html">
        <span class="brand-logo-mark">P</span>
        <span class="brand-link">{html.escape(config.site_title)}</span>
      </a>
      <div class="header-actions">
        <a class="icon-btn" href="{root_prefix}index.html#archive-section">아카이브</a>
        <button class="icon-btn" id="theme-toggle" type="button">🌙 다크</button>
      </div>
    </div>
  </nav>

  <main class="container">
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div>&copy; {datetime.now(KST).year} <strong>{html.escape(config.site_title)}</strong> &middot; 매일 아침 07:30 공식 데이터 기반으로 자동 발행됩니다.</div>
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

    (output_dir / ".nojekyll").write_text("", encoding="utf-8")
    (assets_dir / "style.css").write_text(STYLE_CSS, encoding="utf-8")
    (assets_dir / "app.js").write_text(APP_JS, encoding="utf-8")

    total_issues = len(issues)

    # 1. 개별 날짜 포스트 페이지 생성
    for i, issue in enumerate(issues):
        cards_html = "\n".join(
            _render_card_html(card, idx)
            for idx, card in enumerate(issue.cards, start=1)
        )
        prev_issue = issues[i + 1] if i + 1 < len(issues) else None
        next_issue = issues[i - 1] if i > 0 else None

        prev_link = (
            f'<a href="{prev_issue.date}.html">&larr; 이전 호 ({prev_issue.date})</a>'
            if prev_issue
            else "<span></span>"
        )
        next_link = (
            f'<a style="text-align:right" href="{next_issue.date}.html">다음 호 ({next_issue.date}) &rarr;</a>'
            if next_issue
            else "<span></span>"
        )

        post_body = f"""
        <section class="hero-banner">
          <div class="hero-eyebrow-row">
            <span class="live-pill"><span class="live-dot"></span>DAILY EDITION &middot; {html.escape(issue.date)}</span>
            <button class="icon-btn" id="copy-link-btn" type="button" style="background:rgba(255,255,255,0.14);color:#fff;border-color:rgba(255,255,255,0.24);">🔗 링크 공유</button>
          </div>
          <h1 class="issue-main-title">{html.escape(issue.issue_title)}</h1>
          <div class="issue-opening-box">{html.escape(issue.opening_note)}</div>
        </section>

        <div style="margin-top:26px;">
          {cards_html}
        </div>

        <div class="disclaimer-box">
          ℹ️ 본 브리핑은 공공데이터포털 및 관계 부처 공식 발표 자료를 바탕으로 요약되었습니다.
          개별 소득·재산·연령·체류자격에 따른 최종 적용 여부는 각 카드 하단의 공식 원문 링크에서 반드시 확인하시기 바랍니다.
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

    # 2. 메인 인덱스 페이지 생성 (매거진 히어로 + 플로팅 필터바 + 벤토 카드 + 볼륨 아카이브)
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
        total_visible_cards = sum(len(iss.cards) for iss in issues[:15])

        archive_items_html = "\n".join(
            f"""
            <a class="archive-item" href="posts/{html.escape(iss.date)}.html">
              <div class="archive-left">
                <span class="vol-badge">Vol.{total_issues - idx_iss:02d}</span>
                <div>
                  <div class="archive-item-title">{html.escape(iss.issue_title)}</div>
                  <div class="archive-item-sub">{html.escape(" · ".join(c.category for c in iss.cards))} ({len(iss.cards)}건)</div>
                </div>
              </div>
              <span class="archive-date">{html.escape(iss.date)} &rarr;</span>
            </a>
            """
            for idx_iss, iss in enumerate(issues)
        )

        index_body = f"""
        <section class="hero-banner">
          <div class="hero-eyebrow-row">
            <span class="live-pill"><span class="live-dot"></span>TODAY'S BRIEFING &middot; {html.escape(latest.date)}</span>
            <span class="reading-pill">⏱ 3분 핵심 큐레이션 &middot; 오늘 {len(latest.cards)}건</span>
          </div>
          <h1 class="issue-main-title">{html.escape(latest.issue_title)}</h1>
          <div class="issue-opening-box">{html.escape(latest.opening_note)}</div>
          <div class="site-tagline-bar">✦ {html.escape(config.site_subtitle)}</div>
        </section>

        <section class="filter-bar" aria-label="브리핑 검색 및 분야 필터">
          <div class="search-wrap">
            <span class="search-icon">🔍</span>
            <input
              type="search"
              id="search-input"
              class="search-input"
              placeholder="관심 키워드 검색 (예: 연말정산, 소상공인, 비자, 해외취업, 수출바우처, 청년...)"
            />
          </div>
          <div class="chip-row">
            <button class="filter-chip active" type="button" data-chip="ALL">✨ 전체 보기</button>
            <button class="filter-chip" type="button" data-chip="세금·절세">💰 세금·절세</button>
            <button class="filter-chip" type="button" data-chip="지원금·혜택">🎁 지원금·혜택</button>
            <button class="filter-chip" type="button" data-chip="소상공인·창업">🏪 소상공인·창업</button>
            <button class="filter-chip" type="button" data-chip="국내거주 외국인">🌏 국내거주 외국인</button>
            <button class="filter-chip" type="button" data-chip="해외진출·체류">✈️ 해외진출·체류</button>
            <button class="filter-chip" type="button" data-chip="법규·제도">⚖️ 법규·제도</button>
            <button class="filter-chip" type="button" data-chip="금융·생활">📈 금융·생활</button>
          </div>
        </section>

        <div class="feed-header-row">
          <span>📌 최신 정책 큐레이션 피드</span>
          <span id="visible-count-label">브리핑 카드 {total_visible_cards}건</span>
        </div>

        <section id="cards-feed">
          {latest_cards_html}
          {older_cards_html}
          <div id="filter-empty-state" class="disclaimer-box hidden">
            🔍 선택하신 검색어·필터에 해당하는 브리핑 항목이 없습니다. 다른 키워드나 카테고리를 선택해 보세요!
          </div>
        </section>

        <div class="section-divider" id="archive-section">
          <h2>📚 지난 브리핑 아카이브</h2>
          <span class="vol-count-badge">총 {total_issues}호 발행됨</span>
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
