"""GitHub Pages 배포용 에디토리얼 인텔리전스 저널(HTML/CSS/JS + WebGL2 + RSS + Sitemap) 빌더."""

from __future__ import annotations

import hashlib
import html
import json
import shutil
import urllib.parse
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

from src.config import DATA_DIR, SITE_OUTPUT_DIR, AppConfig
from src.finance_hub import render_finance_hub_body
from src.foreigner_hub import render_foreigner_hub_body
from src.grants.page import compute_grants_briefing_stats, render_grants_page_body
from src.grants.validate import collect_and_update_grants
from src.harness import HARNESS_HISTORY_PATH
from src.legal_pages import (
    render_about_page_body,
    render_contact_page_body,
    render_privacy_page_body,
)
from src.models import BriefingCard, DailyIssue
from src.summarizer import _build_default_editor_comment
from src.toolkit_hub import render_hub_duo_banners, render_toolkit_hub_body

KST = timezone(timedelta(hours=9))

CATEGORY_CODES = {
    "세금·절세": "TAX",
    "지원금·혜택": "BENEFIT",
    "소상공인·창업": "BIZ",
    "무료강좌·교육": "ACADEMY",
    "국내거주 외국인": "FOREIGN",
    "해외진출·체류": "GLOBAL",
    "법규·제도": "LAW",
    "금융·생활": "FINANCE",
}

STYLE_CSS = """\
:root {
  --ground: #f4f2ec;
  --surface: #ffffff;
  --surface-elevated: #f8f6f1;
  --surface-sunken: #eae6dc;
  --ink: #0f0f0e;
  --ink-secondary: #262522;
  --ink-muted: #4a4740;
  --line: rgba(15, 15, 14, 0.16);
  --line-strong: rgba(15, 15, 14, 0.34);
  --accent: #c93b14;
  --accent-soft: rgba(201, 59, 20, 0.10);
  --nav-glass: rgba(244, 242, 236, 0.92);
  --shadow-sheet: 0 8px 28px -12px rgba(15, 15, 14, 0.08), 0 1px 3px rgba(15, 15, 14, 0.04);
  --font-sans: "Pretendard Variable", Pretendard, "Inter", -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
  --font-serif: "Instrument Serif", Georgia, serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-soft: cubic-bezier(0.22, 1, 0.36, 1);
  --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
}

[data-theme="dark"] {
  --ground: #06070a;
  --surface: #0e1016;
  --surface-elevated: #151821;
  --surface-sunken: #090b0f;
  --ink: #f5f2ea;
  --ink-secondary: #d4cfc4;
  --ink-muted: #969186;
  --line: rgba(245, 242, 234, 0.13);
  --line-strong: rgba(245, 242, 234, 0.28);
  --accent: #ff6438;
  --accent-soft: rgba(255, 100, 56, 0.16);
  --nav-glass: rgba(6, 7, 10, 0.86);
  --shadow-sheet: 0 14px 36px -14px rgba(0, 0, 0, 0.55);
}

html, body {
  margin: 0;
  padding: 0;
  background-color: var(--ground);
  color: var(--ink);
  font-family: var(--font-sans);
  letter-spacing: -0.01em;
  line-height: 1.6;
  overflow-x: clip;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

* {
  box-sizing: border-box;
}

a {
  color: inherit;
  text-decoration: none;
}

button {
  font-family: inherit;
}

/* Reveal Choreography — always visible without JS */
.js [data-reveal] {
  opacity: 0;
  transform: translate3d(0, 22px, 0);
  transition: opacity 0.75s var(--ease-out), transform 0.75s var(--ease-out);
  transition-delay: calc(var(--i, 0) * 55ms);
}

.js [data-reveal].is-in {
  opacity: 1;
  transform: none;
}

@media (prefers-reduced-motion: reduce) {
  .js [data-reveal] {
    opacity: 1;
    transform: none;
    transition: none;
  }
}

.container {
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 clamp(18px, 3.5vw, 44px);
}

/* Sticky Editorial Masthead Bar + Scroll Filament */
.site-nav {
  position: sticky;
  top: 0;
  z-index: 60;
  background: var(--nav-glass);
  backdrop-filter: blur(18px) saturate(150%);
  -webkit-backdrop-filter: blur(18px) saturate(150%);
  border-bottom: 1px solid var(--line);
}

.scroll-progress-track {
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 2px;
  background: transparent;
  pointer-events: none;
}

.scroll-progress-bar {
  height: 100%;
  width: 100%;
  background: var(--accent);
  transform-origin: 0 50%;
  transform: scaleX(0);
}

.nav-inner {
  height: 60px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.brand-wrap {
  display: inline-flex;
  align-items: center;
  gap: 12px;
}

.brand-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent);
}

.brand-link {
  font-size: 0.96rem;
  font-weight: 780;
  letter-spacing: -0.025em;
  color: var(--ink);
  white-space: nowrap;
}

.brand-edition-tag {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-muted);
  padding-left: 12px;
  border-left: 1px solid var(--line);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.hud-readout {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-muted);
  font-variant-numeric: tabular-nums;
  margin-right: 6px;
}

.pill-action {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink);
  font-size: 0.79rem;
  font-weight: 700;
  white-space: nowrap;
  cursor: pointer;
  transition: border-color 0.2s var(--ease-out), color 0.2s var(--ease-out), background 0.2s var(--ease-out);
}

.pill-action:hover,
.pill-action.is-active {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--surface);
}

.lang-switch-pill {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 3px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  font-size: 0.76rem;
  font-weight: 720;
  white-space: nowrap;
  cursor: pointer;
  transition: border-color 0.2s var(--ease-out);
}

.lang-switch-pill:hover {
  border-color: var(--ink);
}

.lang-opt {
  padding: 3px 9px;
  border-radius: 999px;
  color: var(--ink-muted);
  transition: background 0.2s var(--ease-out), color 0.2s var(--ease-out);
}

.lang-opt.is-active {
  background: var(--ink);
  color: var(--surface);
}

/* Atmospheric WebGL2 Hero Stage (28px Studio Card) */
.hero-stage {
  position: relative;
  overflow: hidden;
  margin: 26px 0 36px;
  border-radius: 28px;
  padding: clamp(26px, 4vw, 46px);
  background:
    radial-gradient(85% 90% at 18% 12%, rgba(199, 108, 68, 0.42) 0%, transparent 58%),
    radial-gradient(75% 80% at 86% 84%, rgba(86, 54, 148, 0.38) 0%, transparent 60%),
    #08090f;
  color: #f5f1e8;
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 28px 60px -24px rgba(10, 10, 14, 0.42);
}

.hero-mist-canvas {
  position: absolute;
  inset: -48px;
  width: calc(100% + 96px);
  height: calc(100% + 96px);
  filter: blur(36px) saturate(118%);
  opacity: 0.92;
  pointer-events: none;
  z-index: 0;
}

.hero-grain {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 1;
  opacity: 0.055;
  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}

.hero-content {
  position: relative;
  z-index: 2;
}

.hero-hud-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding-bottom: 22px;
  margin-bottom: clamp(24px, 4vw, 44px);
  border-bottom: 1px solid rgba(245, 241, 232, 0.14);
}

.hero-live-badge {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  font-family: var(--font-mono);
  font-size: 0.69rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: rgba(245, 241, 232, 0.88);
  font-variant-numeric: tabular-nums;
}

.pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #ff6438;
  box-shadow: 0 0 0 4px rgba(255, 100, 56, 0.22);
  animation: studioPulse 2.4s ease-in-out infinite;
}

@keyframes studioPulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.55; transform: scale(0.88); }
}

.hero-clock {
  font-family: var(--font-mono);
  font-size: 0.69rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: rgba(245, 241, 232, 0.66);
  font-variant-numeric: tabular-nums;
}

.hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.55fr) minmax(260px, 0.75fr);
  gap: clamp(24px, 4vw, 48px);
  align-items: end;
}

.hero-kicker {
  font-family: var(--font-serif);
  font-style: italic;
  font-weight: 400;
  font-size: clamp(1.15rem, 2vw, 1.45rem);
  color: rgba(255, 214, 196, 0.9);
  margin: 0 0 10px;
  letter-spacing: -0.005em;
}

.issue-main-title {
  margin: 0 0 18px;
  font-size: clamp(1.85rem, 4.1vw, 3.15rem);
  font-weight: 760;
  line-height: 1.14;
  letter-spacing: -0.035em;
  color: #fbf8f2;
  word-break: keep-all;
}

.issue-opening-note {
  margin: 0;
  max-width: 58ch;
  font-size: 0.98rem;
  line-height: 1.65;
  color: rgba(245, 241, 232, 0.76);
  word-break: keep-all;
}

/* Frosted Spec Panel inside Hero */
.hero-spec-card {
  background: rgba(14, 15, 22, 0.52);
  border: 1px solid rgba(255, 255, 255, 0.13);
  border-radius: 20px;
  padding: 20px 22px;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.spec-label {
  font-family: var(--font-mono);
  font-size: 0.65rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: rgba(245, 241, 232, 0.52);
  margin: 0 0 14px;
}

.spec-rows {
  display: grid;
  gap: 10px;
  margin-bottom: 18px;
}

.spec-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: 0.83rem;
  padding-bottom: 9px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.spec-row:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.spec-key {
  color: rgba(245, 241, 232, 0.64);
}

.spec-val {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  font-weight: 600;
  color: #ffffff;
  font-variant-numeric: tabular-nums;
}

.hero-cta-pill {
  width: 100%;
  display: inline-flex;
  justify-content: space-between;
  align-items: center;
  padding: 11px 16px;
  border-radius: 999px;
  background: #f5f1e8;
  color: #0d0e12;
  font-size: 0.83rem;
  font-weight: 740;
  border: none;
  cursor: pointer;
  transition: transform 0.2s var(--ease-out), background 0.2s var(--ease-out);
}

.hero-cta-pill:hover {
  background: #ffffff;
  transform: translateY(-1px);
}

/* Minimal Architectural Command & Filter Console */
.command-console {
  margin: 0 0 28px;
  padding: 20px 22px;
  border-radius: 22px;
  background: var(--surface);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-sheet);
}

.filter-top-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding-bottom: 14px;
  margin-bottom: 14px;
  border-bottom: 1px solid var(--line);
}

.search-wrap {
  position: relative;
  display: flex;
  align-items: center;
  flex: 1 1 280px;
}

.search-glyph {
  position: absolute;
  left: 14px;
  width: 16px;
  height: 16px;
  color: var(--ink-secondary);
  pointer-events: none;
}

.search-kbd {
  position: absolute;
  right: 12px;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 5px;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink-secondary);
  pointer-events: none;
}

.search-input {
  width: 100%;
  padding: 11px 40px 11px 40px;
  border-radius: 999px;
  border: 1.5px solid var(--line-strong);
  background: var(--surface-elevated);
  color: var(--ink);
  font-size: 0.92rem;
  font-weight: 560;
  font-family: inherit;
  transition: border-color 0.2s var(--ease-out), background 0.2s var(--ease-out);
}

.search-input::placeholder {
  color: var(--ink-muted);
}

.search-input:focus {
  outline: none;
  border-color: var(--ink);
  background: var(--surface);
}

.region-segmented {
  display: inline-flex;
  align-items: center;
  padding: 4px;
  border-radius: 999px;
  background: var(--surface-sunken);
  border: 1px solid var(--line);
  gap: 3px;
}

.region-btn {
  padding: 7px 14px;
  border-radius: 999px;
  border: none;
  background: transparent;
  color: var(--ink-secondary);
  font-size: 0.82rem;
  font-weight: 720;
  cursor: pointer;
  white-space: nowrap;
  transition: color 0.2s var(--ease-out), background 0.2s var(--ease-out);
}

.region-btn:hover {
  color: var(--ink);
}

.region-btn.active {
  background: var(--ink);
  color: var(--surface);
}

.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--surface-elevated);
  color: var(--ink);
  font-size: 0.84rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s var(--ease-out);
}

.filter-chip:hover {
  border-color: var(--ink);
  background: var(--surface-sunken);
}

.filter-chip.active {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--surface);
}

.chip-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--accent);
  opacity: 0;
  transform: scale(0.4);
  transition: opacity 0.2s var(--ease-out), transform 0.2s var(--ease-spring);
}

.filter-chip.active .chip-dot {
  opacity: 1;
  transform: scale(1);
}

/* Ledger Section Toolbar */
.feed-header-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 10px;
  padding: 0 2px 12px;
  border-bottom: 1.5px solid var(--ink);
}

.feed-header-left {
  display: inline-flex;
  align-items: baseline;
  gap: 12px;
}

.section-mono-title {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--ink);
}

.feed-hint {
  font-size: 0.79rem;
  color: var(--ink-muted);
}

.feed-header-right {
  display: inline-flex;
  align-items: center;
  gap: 12px;
}

.count-readout {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ink-muted);
  font-variant-numeric: tabular-nums;
}

.expand-all-btn {
  padding: 4px 12px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: transparent;
  color: var(--ink);
  font-size: 0.76rem;
  font-weight: 650;
  cursor: pointer;
  transition: background 0.2s var(--ease-out), color 0.2s var(--ease-out);
}

.expand-all-btn:hover {
  background: var(--ink);
  color: var(--ground);
}

/* Swiss Editorial Hairline Index Rows (Compact Accordion) */
.ledger-feed {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 22px;
  box-shadow: var(--shadow-sheet);
  overflow: hidden;
  margin-top: 12px;
}

.briefing-card {
  position: relative;
  border-bottom: 1px solid var(--line);
  background: var(--surface);
  transition: background-color 0.2s var(--ease-out);
}

.briefing-card:last-child {
  border-bottom: none;
}

.briefing-card:hover {
  background-color: var(--surface-elevated);
}

.briefing-card.is-open {
  background-color: var(--surface-elevated);
}

.card-summary-trigger {
  width: 100%;
  display: grid;
  grid-template-columns: 48px minmax(0, 1fr) auto;
  align-items: start;
  gap: 16px;
  padding: 20px 22px;
  border: none;
  background: transparent;
  color: inherit;
  text-align: left;
  cursor: pointer;
}

.card-index-col {
  padding-top: 2px;
  font-family: var(--font-mono);
  font-size: 0.88rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
  font-variant-numeric: tabular-nums;
  transition: color 0.2s var(--ease-out);
}

.briefing-card:hover .card-index-col,
.briefing-card.is-open .card-index-col {
  color: var(--accent);
}

.card-summary-main {
  min-width: 0;
}

.card-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  margin-bottom: 8px;
}

/* Crisp Technical Data Chips */
.region-badge {
  display: inline-flex;
  align-items: center;
  font-family: var(--font-sans);
  font-size: 0.74rem;
  font-weight: 760;
  letter-spacing: -0.01em;
  padding: 3px 9px;
  border-radius: 5px;
}

.region-national {
  background: var(--ink);
  color: var(--surface);
}

.region-local {
  background: var(--accent-soft);
  color: var(--accent);
  border: 1.5px solid var(--accent);
}

.briefing-card { content-visibility: auto; contain-intrinsic-size: auto 150px; }
.archive-item { content-visibility: auto; contain-intrinsic-size: auto 80px; }
:root:not([data-theme="dark"]) .cat-code,
:root:not([data-theme="dark"]) .region-badge.region-local { color: #a8300f !important; }

.cat-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.77rem;
  font-weight: 740;
  padding: 3px 9px;
  border-radius: 5px;
  background: var(--surface-sunken);
  border: 1px solid var(--line);
  color: var(--ink);
}

.cat-code {
  font-family: var(--font-mono);
  font-size: 0.67rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  color: var(--accent);
}

.target-tag {
  font-size: 0.78rem;
  font-weight: 660;
  color: var(--ink-muted);
  padding: 1px 4px;
}

.date-mono-tag {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  letter-spacing: 0.05em;
  color: var(--ink-muted);
  font-variant-numeric: tabular-nums;
}

.card-headline {
  margin: 0 0 6px;
  font-size: clamp(1.08rem, 1.55vw, 1.24rem);
  font-weight: 780;
  line-height: 1.38;
  letter-spacing: -0.022em;
  color: var(--ink);
  word-break: keep-all;
  transition: transform 0.22s var(--ease-out);
}

.briefing-card:hover .card-headline {
  transform: translate3d(3px, 0, 0);
}

.card-preview-line {
  margin: 0;
  font-size: 0.92rem;
  font-weight: 480;
  color: var(--ink-secondary);
  line-height: 1.54;
  display: -webkit-box;
  -webkit-line-clamp: 1;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.briefing-card.is-open .card-preview-line {
  display: none;
}

.card-plus-btn {
  width: 36px;
  height: 36px;
  border-radius: 999px;
  border: 1.5px solid var(--line-strong);
  background: var(--surface);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--ink);
  margin-top: 2px;
  transition: border-color 0.2s var(--ease-out), background 0.2s var(--ease-out), color 0.2s var(--ease-out);
}

.briefing-card:hover .card-plus-btn {
  border-color: var(--ink);
}

.briefing-card.is-open .card-plus-btn {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--surface);
}

.plus-svg {
  width: 13px;
  height: 13px;
  transition: transform 0.32s var(--ease-spring);
}

.briefing-card.is-open .plus-svg {
  transform: rotate(45deg);
}

/* Smooth Accordion Architectural Dossier */
.card-detail-panel {
  display: grid;
  grid-template-rows: 0fr;
  transition: grid-template-rows 0.3s var(--ease-out);
}

.briefing-card.is-open .card-detail-panel {
  grid-template-rows: 1fr;
}

.card-detail-inner {
  overflow: hidden;
}

.card-detail-body {
  padding: 4px 18px 26px 70px;
}

.dossier-lead {
  padding: 14px 18px;
  border-left: 2px solid var(--accent);
  background: var(--ground);
  border-radius: 0 12px 12px 0;
  margin-bottom: 18px;
}

.dossier-kicker {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.65rem;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--accent);
  margin-bottom: 4px;
}

.dossier-summary-text {
  margin: 0;
  font-size: 0.96rem;
  font-weight: 650;
  color: var(--ink);
  line-height: 1.58;
}

.dossier-grid {
  display: grid;
  grid-template-columns: 1.25fr 0.85fr;
  gap: 16px;
}

.dossier-col {
  padding: 16px 18px;
  border-radius: 16px;
  border: 1px solid var(--line);
  background: var(--surface-elevated);
}

.dossier-meta-stack {
  display: grid;
  gap: 12px;
}

.dossier-title {
  font-family: var(--font-mono);
  font-size: 0.67rem;
  font-weight: 600;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--ink-muted);
  margin-bottom: 10px;
}

.key-points-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 9px;
}

.key-points-list li {
  position: relative;
  padding-left: 18px;
  font-size: 0.91rem;
  color: var(--ink-secondary);
  line-height: 1.6;
}

.key-points-list li::before {
  content: "";
  position: absolute;
  left: 0;
  top: 9px;
  width: 6px;
  height: 1.5px;
  background: var(--accent);
}

.dossier-col p {
  margin: 0;
  font-size: 0.89rem;
  color: var(--ink-secondary);
  line-height: 1.58;
}

.dossier-insight {
  margin-top: 14px;
  padding: 15px 18px;
  border-radius: 16px;
  border: 1px solid var(--line-strong);
  background: var(--surface-sunken);
}

.dossier-insight-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.dossier-insight-badge {
  font-family: var(--font-mono);
  font-size: 0.65rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--accent);
  color: #ffffff;
}

.dossier-insight-label {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--ink-muted);
}

.dossier-insight p {
  margin: 0;
  font-size: 0.9rem;
  font-weight: 560;
  color: var(--ink);
  line-height: 1.62;
  word-break: keep-all;
}

.card-footer {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--line);
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.source-agency {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
}

.source-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 18px;
  border-radius: 999px;
  background: var(--ink);
  color: var(--ground);
  font-size: 0.81rem;
  font-weight: 680;
  transition: transform 0.2s var(--ease-out), background 0.2s var(--ease-out);
}

.source-btn:hover {
  background: var(--accent);
  color: #ffffff;
  transform: translate3d(2px, 0, 0);
}

.load-more-wrap {
  text-align: center;
  margin: 24px 0 8px;
}

.load-more-btn {
  padding: 11px 26px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink);
  font-size: 0.83rem;
  font-weight: 680;
  cursor: pointer;
  transition: all 0.2s var(--ease-out);
}

.load-more-btn:hover {
  background: var(--ink);
  color: var(--ground);
}

/* Editorial Back-Issue Ledger */
.section-divider {
  margin: 64px 0 16px;
  padding-bottom: 12px;
  border-bottom: 1.5px solid var(--ink);
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6px 12px;
}

.section-divider h2 {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 760;
  letter-spacing: -0.025em;
}

.archive-list {
  margin-bottom: 64px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 22px;
  box-shadow: var(--shadow-sheet);
  overflow: hidden;
}

.archive-item {
  display: grid;
  grid-template-columns: 90px minmax(0, 1fr) auto;
  align-items: baseline;
  gap: 18px;
  padding: 18px 22px;
  border-bottom: 1px solid var(--line);
  transition: background-color 0.2s var(--ease-out), padding-left 0.2s var(--ease-out);
}

.archive-item:last-child {
  border-bottom: none;
}

.archive-item:hover {
  background-color: var(--surface-elevated);
  padding-left: 26px;
}

.vol-badge {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--ink-muted);
  font-variant-numeric: tabular-nums;
}

.archive-item-title {
  font-weight: 700;
  font-size: 1.02rem;
  letter-spacing: -0.015em;
  margin-bottom: 3px;
}

.archive-item-sub {
  font-size: 0.8rem;
  color: var(--ink-muted);
}

.archive-date {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  letter-spacing: 0.06em;
  color: var(--ink-secondary);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.archive-item:hover .archive-date {
  color: var(--accent);
}

.post-nav {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  margin: 36px 0 56px;
}

.post-nav a {
  flex: 1;
  padding: 16px 20px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 18px;
  font-size: 0.88rem;
  font-weight: 660;
  transition: border-color 0.2s var(--ease-out), transform 0.2s var(--ease-out);
}

.post-nav a:hover {
  border-color: var(--ink);
  transform: translateY(-2px);
}

.disclaimer-box {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 16px 20px;
  font-size: 0.82rem;
  color: var(--ink-muted);
  margin: 28px 0 40px;
}

/* Closing Studio Band with Exact Fitted Wordmark */
.closing-band {
  margin: 20px 0 36px;
  padding: clamp(28px, 4vw, 44px);
  border-radius: 28px;
  background: #0a0b10;
  color: #f3efe6;
  border: 1px solid rgba(255, 255, 255, 0.08);
  overflow: hidden;
}

.closing-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 20px;
  padding-bottom: 28px;
  margin-bottom: 24px;
  border-bottom: 1px solid rgba(243, 239, 230, 0.12);
}

.closing-Pitch {
  max-width: 44ch;
}

.closing-Pitch p {
  margin: 6px 0 0;
  font-size: 0.88rem;
  color: rgba(243, 239, 230, 0.62);
}

.closing-serif {
  font-family: var(--font-serif);
  font-style: italic;
  font-weight: 400;
  color: #ff7a52;
}

.wordmark-fit-box {
  width: 100%;
  overflow: hidden;
  padding: 6px 0;
}

.fitted-wordmark {
  display: inline-block;
  white-space: nowrap;
  font-weight: 820;
  line-height: 0.84;
  letter-spacing: -0.045em;
  color: rgba(243, 239, 230, 0.94);
  user-select: none;
}

.closing-colophon {
  margin-top: 18px;
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  font-family: var(--font-mono);
  font-size: 0.68rem;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: rgba(243, 239, 230, 0.62);
}

.hidden {
  display: none !important;
}

/* Hub Duo Banners (Monthly D-Day + English Guide) & Toolkit Hub Styles */
.hub-duo-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin: -12px 0 24px;
}

.hub-banner-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 15px 20px;
  border-radius: 18px;
  background: var(--surface);
  border: 1.5px solid var(--line-strong);
  box-shadow: var(--shadow-sheet);
  transition: border-color 0.2s var(--ease-out), transform 0.2s var(--ease-out);
}

.hub-banner-card:hover {
  border-color: var(--accent);
  transform: translateY(-2px);
}

.hub-banner-top {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.hub-banner-top .expat-spotlight-cta {
  margin-left: auto;
}

.hub-banner-kicker {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--ink-muted);
}

.hub-banner-title {
  font-size: 0.89rem;
  font-weight: 720;
  line-height: 1.42;
  color: var(--ink);
  word-break: keep-all;
}

.expat-pill-ink {
  background: var(--ink);
  color: var(--surface);
}

.console-filter-group {
  display: grid;
  grid-template-columns: 58px minmax(0, 1fr);
  align-items: start;
  gap: 10px;
}

.console-filter-group + .console-filter-group {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--line);
}

.console-row-label {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--ink-muted);
  padding-top: 7px;
}

.persona-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 13px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink-secondary);
  font-size: 0.82rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s var(--ease-out);
}

.persona-chip:hover {
  border-color: var(--ink);
  color: var(--ink);
}

.persona-chip.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}

.refund-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 38px;
}

.refund-grid-duo {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.refund-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 22px;
  border-radius: 22px;
  background: var(--surface);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-sheet);
  transition: border-color 0.2s var(--ease-out), transform 0.2s var(--ease-out);
}

.refund-card:hover {
  border-color: var(--line-strong);
  transform: translateY(-2px);
}

.refund-card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.refund-num {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  color: var(--accent);
}

.refund-badge {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
}

.refund-title {
  margin: 2px 0 0;
  font-size: 1.06rem;
  font-weight: 760;
  line-height: 1.32;
  letter-spacing: -0.02em;
  color: var(--ink);
  word-break: keep-all;
}

.refund-agency {
  margin: -4px 0 0;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--ink-muted);
}

.refund-summary {
  margin: 0;
  font-size: 0.88rem;
  line-height: 1.58;
  color: var(--ink-secondary);
  word-break: keep-all;
}

.refund-meta-box {
  display: grid;
  gap: 6px;
  padding: 12px 14px;
  border-radius: 14px;
  background: var(--surface-elevated);
  border: 1px solid var(--line);
  font-size: 0.8rem;
  line-height: 1.5;
  color: var(--ink-secondary);
}

.refund-caution {
  color: var(--ink-muted);
}

.refund-cta-btn {
  margin-top: auto;
  justify-content: center;
  width: 100%;
}

.cal-month-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.cal-month-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--surface-elevated);
  color: var(--ink);
  font-size: 0.84rem;
  font-weight: 740;
  cursor: pointer;
  transition: all 0.18s var(--ease-out);
}

.cal-month-btn:hover {
  border-color: var(--ink);
  background: var(--surface-sunken);
}

.cal-month-btn.active {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--surface);
}

.cal-now-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--accent);
}

/* Bilingual Foreigner & Gangwon Hub Styles */
.expat-spotlight-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin: -12px 0 24px;
  padding: 15px 22px;
  border-radius: 18px;
  background: var(--surface);
  border: 1.5px solid var(--line-strong);
  box-shadow: var(--shadow-sheet);
  transition: border-color 0.2s var(--ease-out), transform 0.2s var(--ease-out);
}

.expat-spotlight-bar:hover {
  border-color: var(--accent);
  transform: translateY(-1px);
}

.expat-spotlight-left {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.expat-pill {
  font-family: var(--font-mono);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--accent);
  color: #ffffff;
}

.expat-spotlight-title {
  font-size: 0.92rem;
  font-weight: 740;
  color: var(--ink);
}

.expat-spotlight-cta {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--accent);
}

[data-hub-root="en"] [data-lang="kr"] {
  display: none !important;
}

[data-hub-root="kr"] [data-lang="en"] {
  display: none !important;
}

[data-hub-root="both"] h2[data-lang="kr"],
[data-hub-root="both"] p[data-lang="kr"],
[data-hub-root="both"] ul[data-lang="kr"] {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--line);
}

[data-hub-root="both"] .source-btn [data-lang="kr"] {
  display: none;
}

.hub-photo-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.hub-photo-grid.is-single {
  grid-template-columns: 1fr;
}

.hub-photo-card {
  margin: 0;
  border-radius: 16px;
  overflow: hidden;
  border: 1px solid var(--line);
  background: var(--surface-elevated);
}

.hub-photo-card img {
  display: block;
  width: 100%;
  aspect-ratio: 16 / 9;
  object-fit: cover;
}

.hub-photo-grid.is-single .hub-photo-card img {
  max-height: 310px;
}

.hub-photo-caption {
  padding: 9px 14px;
  font-size: 0.78rem;
  font-weight: 640;
  color: var(--ink-secondary);
  border-top: 1px solid var(--line);
}

@media (max-width: 720px) {
  .hub-photo-grid {
    grid-template-columns: 1fr;
  }
}

/* Curated Local Dining Sponsor Banner (Horses PIZZA & BURGER) */
.sponsor-banner-wrap {
  margin: 34px 0 36px;
}

.sponsor-eyebrow-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 4px 8px;
  font-family: var(--font-mono);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--ink-muted);
}

.sponsor-card {
  display: grid;
  grid-template-columns: 224px minmax(0, 1fr) auto;
  align-items: center;
  gap: 20px;
  padding: 16px 20px 16px 16px;
  border-radius: 22px;
  background: var(--surface);
  border: 1.5px solid var(--line-strong);
  box-shadow: var(--shadow-sheet);
  transition: border-color 0.22s var(--ease-out), transform 0.22s var(--ease-out);
}

.sponsor-card:hover {
  border-color: var(--accent);
  transform: translateY(-2px);
}

.horses-art-tile {
  position: relative;
  width: 224px;
  height: 124px;
  border-radius: 16px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 12px 18px 14px;
  background:
    radial-gradient(circle at 26% 30%, rgba(255, 214, 138, 0.28), transparent 58%),
    linear-gradient(148deg, #24192e 0%, #592b47 44%, #c85544 82%, #ea9459 100%);
  border: 1px solid rgba(15, 15, 14, 0.14);
}

.horses-art-tile::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 7px;
  background: repeating-linear-gradient(90deg, #b83314 0 11px, #fbf2e3 11px 22px);
}

.horses-logo-stack {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
  z-index: 1;
}

.horses-logo-img {
  width: 126px;
  height: auto;
  display: block;
  filter: drop-shadow(0 3px 8px rgba(0, 0, 0, 0.4));
}

.horses-neon-sub {
  font-family: var(--font-mono);
  font-size: 0.56rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  color: #ffc2e2;
  text-shadow: 0 0 9px rgba(255, 66, 162, 0.85);
  white-space: nowrap;
}

.horses-mascot-img {
  height: 104px;
  width: auto;
  display: block;
  z-index: 1;
  filter: drop-shadow(0 4px 10px rgba(0, 0, 0, 0.42));
  transition: transform 0.28s var(--ease-spring);
}

.sponsor-card:hover .horses-mascot-img {
  transform: translateY(-4px) rotate(-3deg) scale(1.04);
}

.sponsor-body {
  min-width: 0;
}

.sponsor-badges {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  margin-bottom: 6px;
}

.sponsor-hot-pill {
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--accent);
  color: #ffffff;
  font-size: 0.72rem;
  font-weight: 740;
}

.sponsor-sub-pill {
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--surface-sunken);
  color: var(--ink-secondary);
  font-family: var(--font-mono);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.06em;
}

.sponsor-meta-note {
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--ink-muted);
}

.sponsor-headline {
  margin: 0 0 5px;
  font-size: 1.06rem;
  font-weight: 780;
  letter-spacing: -0.02em;
  line-height: 1.3;
  color: var(--ink);
  word-break: keep-all;
}

.sponsor-desc {
  margin: 0;
  font-size: 0.85rem;
  line-height: 1.52;
  color: var(--ink-secondary);
  word-break: keep-all;
}

.sponsor-cta-pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 11px 16px;
  border-radius: 999px;
  background: var(--ink);
  color: var(--surface);
  font-size: 0.81rem;
  font-weight: 740;
  white-space: nowrap;
  transition: background 0.2s var(--ease-out), color 0.2s var(--ease-out);
}

.sponsor-naver-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #03c75a;
}

.sponsor-card:hover .sponsor-cta-pill {
  background: var(--accent);
  color: #ffffff;
}

@media (max-width: 980px) {
  .hud-readout,
  .nav-archive-link {
    display: none;
  }
  .refund-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .sponsor-card {
    grid-template-columns: 204px minmax(0, 1fr);
  }
  .sponsor-cta-pill {
    grid-column: 1 / -1;
    justify-content: center;
  }
}

@media (max-width: 820px) {
  .hero-grid,
  .hub-duo-grid,
  .refund-grid,
  .refund-grid-duo,
  .sponsor-card {
    grid-template-columns: 1fr;
  }
  .horses-art-tile {
    width: 100%;
    height: 128px;
    justify-content: center;
    gap: 22px;
  }
  .brand-edition-tag,
  .hud-readout,
  .search-kbd,
  .nav-archive-link {
    display: none;
  }
  .console-filter-group {
    grid-template-columns: 1fr;
    gap: 6px;
  }
  .console-row-label {
    padding-top: 0;
  }
  .search-input {
    font-size: 16px;
  }
  .dossier-grid {
    grid-template-columns: 1fr;
  }
  .card-summary-trigger {
    grid-template-columns: 28px minmax(0, 1fr) 32px;
    gap: 10px;
    padding: 16px 14px;
  }
  .card-plus-btn {
    width: 32px;
    height: 32px;
  }
  .card-detail-body {
    padding: 4px 14px 22px 14px;
  }
  .region-segmented {
    width: 100%;
    justify-content: space-between;
  }
  .region-btn {
    flex: 1;
    text-align: center;
  }
  .archive-item {
    grid-template-columns: 1fr;
    gap: 6px;
  }
}

@media (max-width: 560px) {
  .container {
    padding: 0 14px;
  }
  .nav-inner {
    height: 54px;
    gap: 8px;
  }
  .brand-wrap {
    gap: 6px;
  }
  .brand-dot {
    width: 7px;
    height: 7px;
  }
  .brand-link {
    font-size: 0.85rem;
  }
  .header-actions {
    gap: 4px;
  }
  .pill-action {
    padding: 4px 8px;
    font-size: 0.7rem;
  }
  .lang-switch-pill {
    padding: 2px;
    font-size: 0.69rem;
  }
  .lang-opt {
    padding: 2px 6px;
  }
  .hero-stage {
    margin: 16px 0 26px;
    border-radius: 22px;
    padding: 22px 18px;
  }
  .feed-hint {
    display: none;
  }
  .post-nav {
    flex-direction: column;
  }
}

@media (max-width: 430px) {
  .brand-prefix {
    display: none;
  }
}
"""

APP_JS = """\
(function () {
  const root = document.documentElement;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 1. Theme (Warm Stone Paper vs Deep Cinema Ink)
  const savedTheme = localStorage.getItem('briefing-theme');
  if (savedTheme === 'dark' || (!savedTheme && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    root.setAttribute('data-theme', 'dark');
  }

  const themeBtn = document.getElementById('theme-toggle');
  function syncThemeLabel() {
    if (!themeBtn) return;
    const isDark = root.getAttribute('data-theme') === 'dark';
    themeBtn.textContent = isDark ? 'LIGHT' : 'DARK';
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

  // 2. Live KST Studio Clock Readout
  const clockEl = document.getElementById('live-kst-clock');
  function updateClock() {
    if (!clockEl) return;
    try {
      const nowStr = new Date().toLocaleTimeString('en-GB', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        timeZone: 'Asia/Seoul'
      });
      clockEl.textContent = 'SEOUL ' + nowStr + ' KST';
    } catch (_) {}
  }
  updateClock();
  if (clockEl && !reducedMotion) {
    setInterval(updateClock, 1000);
  }

  // 3. Copy Share Link
  const copyBtn = document.getElementById('copy-link-btn');
  if (copyBtn) {
    copyBtn.addEventListener('click', function () {
      navigator.clipboard.writeText(window.location.href).then(function () {
        const orig = copyBtn.textContent;
        copyBtn.textContent = 'COPIED';
        setTimeout(function () { copyBtn.textContent = orig; }, 1800);
      });
    });
  }

  // 4. Smooth Scroll Jump to Feed
  const jumpBtn = document.getElementById('hero-jump-btn');
  if (jumpBtn) {
    jumpBtn.addEventListener('click', function () {
      const target = document.getElementById('briefing-console') || document.getElementById('cards-feed');
      if (target) target.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth' });
    });
  }

  // 5. Single rAF Scroll Progress Filament & Readout
  const progressBar = document.getElementById('scroll-progress-bar');
  const scrollReadout = document.getElementById('scroll-pct-readout');
  let lastScrollY = -1;
  function scrollTick() {
    const y = window.scrollY || window.pageYOffset || 0;
    if (y !== lastScrollY) {
      lastScrollY = y;
      const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      const p = Math.min(1, Math.max(0, y / maxScroll));
      if (progressBar) progressBar.style.transform = 'scaleX(' + p.toFixed(4) + ')';
      if (scrollReadout) scrollReadout.textContent = 'INDEX ' + String(Math.round(p * 100)).padStart(2, '0') + '%';
    }
  }
  let scrollQueued = false;
  window.addEventListener('scroll', function () {
    if (scrollQueued) return;
    scrollQueued = true;
    requestAnimationFrame(function () { scrollQueued = false; scrollTick(); });
  }, { passive: true });

  // 6. Staggered Viewport Reveals (with 1.8s failsafe so nothing ever stays hidden)
  const revealEls = document.querySelectorAll('[data-reveal]');
  if ('IntersectionObserver' in window && !reducedMotion) {
    const io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add('is-in');
        io.unobserve(e.target);
      });
    }, { rootMargin: '0px 0px -6% 0px' });
    revealEls.forEach(function (el) { io.observe(el); });
    setTimeout(function () {
      revealEls.forEach(function (el) { el.classList.add('is-in'); });
    }, 1800);
  } else {
    revealEls.forEach(function (el) { el.classList.add('is-in'); });
  }

  // 7. Exact Probe-Measured Edge-to-Edge Wordmark
  const wordmark = document.getElementById('fitted-wordmark');
  if (wordmark && wordmark.parentElement) {
    const parent = wordmark.parentElement;
    const fitWordmark = function () {
      const PROBE = 100;
      wordmark.style.fontSize = PROBE + 'px';
      const cs = getComputedStyle(parent);
      const avail = parent.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
      const natural = wordmark.offsetWidth;
      if (natural > 0 && avail > 0) {
        wordmark.style.fontSize = ((PROBE * avail) / natural).toFixed(2) + 'px';
      }
    };
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(fitWordmark);
    }
    if ('ResizeObserver' in window) {
      new ResizeObserver(fitWordmark).observe(parent);
    } else {
      fitWordmark();
    }
  }

  // 8. WebGL2 Drifting Atmospheric Light Shader (Hero Stage)
  const mistCanvas = document.getElementById('hero-mist-canvas');
  const heroStage = document.getElementById('hero-stage');
  if (mistCanvas && heroStage) {
    const gl = mistCanvas.getContext('webgl2', { antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'low-power' });
    if (gl) {
      const VERT = '#version 300 es\\nin vec2 aPos;\\nvoid main(){gl_Position=vec4(aPos,0.0,1.0);}';
      const FRAG = [
        '#version 300 es',
        'precision highp float;',
        'uniform vec2 uRes;',
        'uniform float uTime;',
        'uniform vec2 uMouse;',
        'uniform float uHover;',
        'out vec4 outColor;',
        'float hash(vec2 p){vec3 p3=fract(vec3(p.xyx)*0.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}',
        'float noise(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x),u.y);}',
        'vec2 toP(vec2 q,float asp){return (q-0.5)*vec2(asp,1.0);}',
        'void pool(vec2 p,float asp,float t,vec2 c,vec2 a,vec2 f,float ph,float r,vec3 col,float gain,inout vec3 acc,inout float wsum){',
        '  vec2 ctr=toP(c+a*vec2(sin(t*f.x+ph),cos(t*f.y+ph*1.3)),asp);',
        '  vec2 d=p-ctr; float w=exp(-dot(d,d)/(r*r))*gain; acc+=col*w; wsum+=w;',
        '}',
        'void main(){',
        '  vec2 uv=gl_FragCoord.xy/uRes; float asp=uRes.x/uRes.y; vec2 p=toP(uv,asp); vec2 m=toP(uMouse,asp);',
        '  float t=uTime*0.15;',
        '  vec2 warp=vec2(noise(p*0.9+vec2(t*0.3,0.0)),noise(p*0.9+vec2(4.3,-t*0.25)))-0.5;',
        '  p+=warp*0.45;',
        '  vec3 acc=vec3(0.032,0.032,0.055)*1.15; float wsum=1.15;',
        '  pool(p,asp,t,vec2(0.22,0.82),vec2(0.10,0.06),vec2(0.50,0.70),0.0,0.42,vec3(0.82,0.34,0.16),1.05,acc,wsum);',
        '  pool(p,asp,t,vec2(0.84,0.78),vec2(0.07,0.08),vec2(0.60,0.40),2.1,0.34,vec3(0.74,0.48,0.32),0.82,acc,wsum);',
        '  pool(p,asp,t,vec2(0.78,0.20),vec2(0.08,0.07),vec2(0.45,0.65),4.0,0.36,vec3(0.24,0.18,0.52),1.10,acc,wsum);',
        '  pool(p,asp,t,vec2(0.12,0.16),vec2(0.06,0.06),vec2(0.40,0.30),3.3,0.44,vec3(0.02,0.02,0.05),2.40,acc,wsum);',
        '  vec3 col=acc/wsum;',
        '  vec2 dp=p-m; col=mix(col,vec3(0.96,0.84,0.76),exp(-dot(dp,dp)/0.045)*uHover*0.32);',
        '  col+=(hash(gl_FragCoord.xy+floor(uTime*24.0)*7.0)-0.5)*(3.0/255.0);',
        '  outColor=vec4(col,1.0);',
        '}'
      ].join('\\n');

      const compile = function (type, src) {
        const s = gl.createShader(type);
        gl.shaderSource(s, src);
        gl.compileShader(s);
        return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null;
      };
      const vs = compile(gl.VERTEX_SHADER, VERT);
      const fs = compile(gl.FRAGMENT_SHADER, FRAG);
      if (vs && fs) {
        const prog = gl.createProgram();
        gl.attachShader(prog, vs);
        gl.attachShader(prog, fs);
        gl.bindAttribLocation(prog, 0, 'aPos');
        gl.linkProgram(prog);
        if (gl.getProgramParameter(prog, gl.LINK_STATUS)) {
          const uRes = gl.getUniformLocation(prog, 'uRes');
          const uTime = gl.getUniformLocation(prog, 'uTime');
          const uMouse = gl.getUniformLocation(prog, 'uMouse');
          const uHover = gl.getUniformLocation(prog, 'uHover');
          const vao = gl.createVertexArray();
          gl.bindVertexArray(vao);
          const buf = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, buf);
          gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
          gl.enableVertexAttribArray(0);
          gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

          let mx = 0.5, my = 0.5, tx = 0.5, ty = 0.5, hover = 0, thover = 0;
          let visible = true, tAccum = 12.0, lastNow = 0, mistRaf = 0, awake = false;

          const resizeMist = function () {
            const scale = Math.min(window.devicePixelRatio || 1, 2) * 0.36;
            mistCanvas.width = Math.max(1, Math.round(mistCanvas.clientWidth * scale));
            mistCanvas.height = Math.max(1, Math.round(mistCanvas.clientHeight * scale));
          };
          // 캔버스 크기를 바꾸면 그림이 지워지므로, 조절한 뒤 한 장 다시 그립니다
          if ('ResizeObserver' in window) {
            new ResizeObserver(function () {
              resizeMist();
              if (!mistRaf && visible) mistRaf = requestAnimationFrame(renderMist);
            }).observe(mistCanvas);
          } else {
            resizeMist();
          }

          const renderMist = function (now) {
            mistRaf = 0;
            if (!visible) return;
            const dt = lastNow ? Math.min(0.05, (now - lastNow) / 1000) : 0.016;
            lastNow = now;
            if (!reducedMotion) tAccum += dt;
            mx += (tx - mx) * (1 - Math.exp(-dt * 4));
            my += (ty - my) * (1 - Math.exp(-dt * 4));
            hover += (thover - hover) * (1 - Math.exp(-dt * 2.5));
            gl.viewport(0, 0, mistCanvas.width, mistCanvas.height);
            gl.useProgram(prog);
            gl.uniform2f(uRes, mistCanvas.width, mistCanvas.height);
            gl.uniform1f(uTime, tAccum);
            gl.uniform2f(uMouse, mx, my);
            gl.uniform1f(uHover, hover);
            gl.drawArrays(gl.TRIANGLES, 0, 3);
            if ((awake && !reducedMotion) || hover > 0.002) {
              mistRaf = requestAnimationFrame(renderMist);
            }
          };

          heroStage.addEventListener('pointermove', function (e) {
            const r = mistCanvas.getBoundingClientRect();
            tx = r.width ? (e.clientX - r.left) / r.width : 0.5;
            ty = r.height ? 1 - (e.clientY - r.top) / r.height : 0.5;
            thover = 1;
            if (!mistRaf && visible) mistRaf = requestAnimationFrame(renderMist);
          });
          heroStage.addEventListener('pointerleave', function () {
            thover = 0;
          });

          if ('IntersectionObserver' in window) {
            new IntersectionObserver(function (entries) {
              visible = entries[0].isIntersecting;
              if (visible && !mistRaf) mistRaf = requestAnimationFrame(renderMist);
            }).observe(heroStage);
          }
          mistRaf = requestAnimationFrame(renderMist);
          const wake = function () {
            if (awake) return;
            awake = true;
            if (!mistRaf && visible) mistRaf = requestAnimationFrame(renderMist);
          };
          ['pointermove', 'pointerdown', 'scroll', 'keydown'].forEach(function (type) {
            window.addEventListener(type, wake, { passive: true, once: true });
          });
        }
      }
    }
  }

  // 9. Compact Index Accordion + Filter + Keyboard '/' Search Shortcut
  const allCards = Array.from(document.querySelectorAll('.briefing-card'));
  const toggleAllBtn = document.getElementById('toggle-all-cards-btn');

  function setCardOpen(card, open) {
    card.classList.toggle('is-open', open);
    const trigger = card.querySelector('.card-summary-trigger');
    if (trigger) trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  function syncToggleAllLabel() {
    if (!toggleAllBtn) return;
    const visibleCards = allCards.filter(function (c) { return !c.classList.contains('hidden'); });
    const anyClosed = visibleCards.some(function (c) { return !c.classList.contains('is-open'); });
    toggleAllBtn.textContent = anyClosed ? '전체 펼치기 +' : '전체 접기 −';
  }

  function bindCard(card) {
    const trigger = card.querySelector('.card-summary-trigger');
    if (!trigger) return;
    trigger.addEventListener('click', function () {
      setCardOpen(card, !card.classList.contains('is-open'));
      syncToggleAllLabel();
    });
  }
  allCards.forEach(bindCard);

  if (toggleAllBtn) {
    toggleAllBtn.addEventListener('click', function () {
      const visibleCards = allCards.filter(function (c) { return !c.classList.contains('hidden'); });
      const shouldOpen = visibleCards.some(function (c) { return !c.classList.contains('is-open'); });
      visibleCards.forEach(function (c) { setCardOpen(c, shouldOpen); });
      syncToggleAllLabel();
    });
  }

  const searchInput = document.getElementById('search-input');
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && searchInput && document.activeElement !== searchInput) {
      const tag = (document.activeElement && document.activeElement.tagName) || '';
      if (tag !== 'INPUT' && tag !== 'TEXTAREA') {
        e.preventDefault();
        searchInput.focus();
      }
    }
  });

  // 9B. Live Monthly D-Day Readout (Auto-synced to KST Date)
  const ddayEl = document.getElementById('live-month-dday');
  if (ddayEl) {
    const kstNow = new Date(Date.now() + 9 * 3600 * 1000);
    const yr = kstNow.getUTCFullYear();
    const mo = kstNow.getUTCMonth() + 1;
    const dy = kstNow.getUTCDate();
    const lastDay = new Date(Date.UTC(yr, mo, 0)).getUTCDate();
    const left = Math.max(0, lastDay - dy);
    ddayEl.textContent = mo + '월 마감 ' + (left === 0 ? 'D-DAY' : 'D-' + left);
  }

  const chips = document.querySelectorAll('.filter-chip');
  const personaChips = document.querySelectorAll('[data-persona-chip]');
  const regionBtns = document.querySelectorAll('[data-region-filter]');
  const filterableCards = Array.from(document.querySelectorAll('[data-filter-card]'));
  const filterEmpty = document.getElementById('filter-empty-state');
  const visibleCounter = document.getElementById('visible-count-label');
  const loadMoreWrap = document.getElementById('load-more-wrap');
  const loadMoreBtn = document.getElementById('load-more-btn');

  if (filterableCards.length > 0) {
    let activeCat = 'ALL';
    let activePersona = 'ALL';
    let activeRegion = 'ALL';
    const PAGE_STEP = 12;
    let visibleLimit = PAGE_STEP;

    const feed = document.getElementById('cards-feed');
    const olderSrc = feed && feed.getAttribute('data-older-src');
    const totalCards = Number(feed && feed.getAttribute('data-total-cards')) || filterableCards.length;
    let olderRequest = null;
    let olderFailed = false;

    function withOlderCards(then) {
      if (!olderSrc || filterableCards.length >= totalCards) { then(); return; }
      if (!olderRequest) {
        olderRequest = fetch(olderSrc).then(function (res) {
          if (!res.ok) throw new Error(res.status);
          return res.text();
        }).then(function (markup) {
          const loaded = filterableCards.length;
          feed.insertAdjacentHTML('beforeend', markup);
          Array.from(feed.querySelectorAll('[data-filter-card]')).slice(loaded).forEach(function (card) {
            filterableCards.push(card);
            allCards.push(card);
            bindCard(card);
          });
          olderFailed = false;
        }).catch(function () {
          olderRequest = null;
          olderFailed = true;
        });
      }
      olderRequest.then(then);
    }

    function applyFilter(collapseAllOnFilter) {
      const query = (searchInput ? searchInput.value : '').trim().toLowerCase();
      const isDefaultFeed = (activeCat === 'ALL' && activePersona === 'ALL' && activeRegion === 'ALL' && !query);
      const matchedCards = [];

      filterableCards.forEach(function (card) {
        if (collapseAllOnFilter) setCardOpen(card, false);
        const cat = card.getAttribute('data-category') || '';
        const personas = (card.getAttribute('data-personas') || '').split(' ');
        const regionScope = card.getAttribute('data-region-scope') || 'national';
        const text = (card.getAttribute('data-search-text') || '').toLowerCase();

        const catMatch = activeCat === 'ALL' || cat === activeCat;
        const personaMatch = activePersona === 'ALL' || personas.indexOf(activePersona) !== -1;
        const regionMatch = activeRegion === 'ALL' || regionScope === activeRegion;
        const queryMatch = !query || text.indexOf(query) !== -1;

        if (catMatch && personaMatch && regionMatch && queryMatch) {
          matchedCards.push(card);
        } else {
          card.classList.add('hidden');
        }
      });

      const effectiveLimit = isDefaultFeed ? visibleLimit : matchedCards.length;
      matchedCards.forEach(function (card, index) {
        if (index < effectiveLimit) {
          card.classList.remove('hidden');
        } else {
          card.classList.add('hidden');
        }
      });

      if (visibleCounter) {
        visibleCounter.textContent = String(isDefaultFeed ? totalCards : matchedCards.length).padStart(2, '0') + ' ITEMS';
      }
      if (filterEmpty) {
        filterEmpty.classList.toggle('hidden', matchedCards.length > 0);
      }
      const foreignerCallout = document.getElementById('foreigner-hub-callout');
      if (foreignerCallout) {
        foreignerCallout.classList.toggle('hidden', activeCat !== '국내거주 외국인');
      }
      if (loadMoreWrap && loadMoreBtn) {
        const remaining = (isDefaultFeed ? totalCards : matchedCards.length) - Math.min(effectiveLimit, matchedCards.length);
        if (olderFailed) {
          loadMoreWrap.classList.remove('hidden');
          loadMoreBtn.textContent = '지난 브리핑을 불러오지 못했습니다. 다시 시도';
        } else if (isDefaultFeed && remaining > 0) {
          loadMoreWrap.classList.remove('hidden');
          loadMoreBtn.textContent = '지난 브리핑 더 불러오기 (+' + remaining + ')';
        } else {
          loadMoreWrap.classList.add('hidden');
        }
      }
      syncToggleAllLabel();
    }

    chips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        chips.forEach(function (c) { c.classList.remove('active'); });
        chip.classList.add('active');
        activeCat = chip.getAttribute('data-chip') || 'ALL';
        withOlderCards(function () { applyFilter(true); });
      });
    });

    personaChips.forEach(function (pBtn) {
      pBtn.addEventListener('click', function () {
        personaChips.forEach(function (b) { b.classList.remove('active'); });
        pBtn.classList.add('active');
        activePersona = pBtn.getAttribute('data-persona-chip') || 'ALL';
        withOlderCards(function () { applyFilter(true); });
      });
    });

    regionBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        regionBtns.forEach(function (b) { b.classList.remove('active'); });
        btn.classList.add('active');
        activeRegion = btn.getAttribute('data-region-filter') || 'ALL';
        withOlderCards(function () { applyFilter(true); });
      });
    });

    if (loadMoreBtn) {
      loadMoreBtn.addEventListener('click', function () {
        if (!olderFailed) visibleLimit += PAGE_STEP;
        withOlderCards(function () { applyFilter(false); });
      });
    }

    if (searchInput) {
      searchInput.addEventListener('input', function () { withOlderCards(function () { applyFilter(false); }); });
    }

    applyFilter(false);
  }

  // 10. Bilingual Expat & Gangwon Hub Controls (EN / KR / BOTH + Audience + Topic Chips)
  const hubRoot = document.querySelector('[data-hub-root]');
  if (hubRoot) {
    const langBtns = document.querySelectorAll('[data-lang-btn]');
    const audienceBtns = document.querySelectorAll('[data-hub-audience-btn]');
    const hubChips = document.querySelectorAll('[data-hub-chip]');
    const hubCards = document.querySelectorAll('[data-hub-card]');
    const hubCounter = document.getElementById('hub-count-readout');
    let activeAudience = 'all';
    let activeTopic = 'ALL';

    function applyHubFilter() {
      let visibleCount = 0;
      hubCards.forEach(function (card) {
        const topic = card.getAttribute('data-hub-topic') || '';
        const audience = card.getAttribute('data-hub-audience') || 'resident';
        const topicMatch = activeTopic === 'ALL' || topic === activeTopic;
        const audienceMatch =
          activeAudience === 'all' ||
          audience === 'both' ||
          audience === activeAudience;
        const show = topicMatch && audienceMatch;
        card.classList.toggle('hidden', !show);
        if (show) visibleCount += 1;
      });
      if (hubCounter) {
        hubCounter.textContent = String(visibleCount).padStart(2, '0') + ' GUIDES';
      }
      syncToggleAllLabel();
    }

    langBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        langBtns.forEach(function (b) { b.classList.remove('active'); });
        btn.classList.add('active');
        hubRoot.setAttribute('data-hub-root', btn.getAttribute('data-lang-btn') || 'both');
      });
    });

    audienceBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        audienceBtns.forEach(function (b) { b.classList.remove('active'); });
        btn.classList.add('active');
        activeAudience = btn.getAttribute('data-hub-audience-btn') || 'all';
        applyHubFilter();
      });
    });

    hubChips.forEach(function (chip) {
      chip.addEventListener('click', function () {
        hubChips.forEach(function (c) { c.classList.remove('active'); });
        chip.classList.add('active');
        activeTopic = chip.getAttribute('data-hub-chip') || 'ALL';
        applyHubFilter();
      });
    });
  }

  // 11. Annual Tax & Benefit Calendar Controls (toolkit.html)
  const calBar = document.getElementById('cal-month-bar');
  if (calBar) {
    const calBtns = document.querySelectorAll('[data-cal-month]');
    const calCards = Array.from(document.querySelectorAll('[data-cal-card]'));
    const calHeading = document.getElementById('cal-active-heading');
    const calCounter = document.getElementById('cal-count-readout');

    function selectCalendarMonth(targetMonth) {
      calBtns.forEach(function (b) {
        b.classList.toggle('active', b.getAttribute('data-cal-month') === targetMonth);
      });
      let shown = 0;
      calCards.forEach(function (card) {
        setCardOpen(card, false);
        const months = (card.getAttribute('data-cal-months') || '').split(',');
        const show = targetMonth === 'ALL' || months.indexOf(targetMonth) !== -1;
        card.classList.toggle('hidden', !show);
        if (show) shown += 1;
      });
      if (calHeading) {
        calHeading.textContent = targetMonth === 'ALL' ? '1~12월 연중 전체 체크리스트' : (targetMonth + '월 필수 체크리스트');
      }
      if (calCounter) {
        calCounter.textContent = String(shown).padStart(2, '0') + (targetMonth === 'ALL' ? ' TOTAL ITEMS' : (' ITEMS IN ' + targetMonth + '월'));
      }
      syncToggleAllLabel();
    }

    calBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        selectCalendarMonth(btn.getAttribute('data-cal-month') || 'ALL');
      });
    });

    const liveKstMonth = String(new Date(Date.now() + 9 * 3600 * 1000).getUTCMonth() + 1);
    selectCalendarMonth(liveKstMonth);
  }
})();
"""


PERSONA_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "youth",
        (
            "청년",
            "대학생",
            "유학생",
            "취업준비",
            "구직",
            "신혼",
            "출산",
            "육아",
            "영아",
            "아동",
            "자녀",
            "임산부",
            "학자금",
            "장학",
            "19세",
            "34세",
            "39세",
        ),
    ),
    (
        "biz",
        (
            "소상공인",
            "자영업",
            "사업자",
            "창업",
            "프리랜서",
            "n잡",
            "노란우산",
            "간이과세",
            "부가가치세",
            "종합소득세",
            "법인",
            "중소기업",
            "소기업",
            "수출",
            "고용주",
            "폐업",
        ),
    ),
    (
        "senior",
        (
            "어르신",
            "노인",
            "시니어",
            "은퇴",
            "퇴직",
            "중장년",
            "고령",
            "60세",
            "65세",
            "기초연금",
            "국민연금",
            "피부양자",
            "요양",
            "치매",
        ),
    ),
    (
        "worker",
        (
            "직장인",
            "근로자",
            "근로소득",
            "임직원",
            "재직자",
            "연말정산",
            "고용보험",
            "실업급여",
            "월세",
            "전세",
            "임차인",
            "임대차",
            "주택",
            "세대주",
            "소유자",
            "운전자",
            "가입자",
            "납세자",
        ),
    ),
)

UNIVERSAL_PERSONA_KEYWORDS = ("전 국민", "전국민", "누구나", "모든 국민", "전 세대")


def _infer_card_personas(card: BriefingCard) -> str:
    """카드의 대상자·요약·카테고리 텍스트에서 상황별 페르소나 코드를 결정론적으로 추출합니다."""
    haystack = " ".join(
        [
            card.category,
            " ".join(card.target_tags),
            card.headline,
            card.eligibility,
            card.one_line_summary,
        ]
    ).lower()

    if any(kw in haystack for kw in UNIVERSAL_PERSONA_KEYWORDS):
        return "worker biz youth senior"

    matched: list[str] = []
    if card.category == "소상공인·창업":
        matched.append("biz")

    for code, keywords in PERSONA_RULES:
        if code not in matched and any(kw in haystack for kw in keywords):
            matched.append(code)

    if not matched:
        matched.append("worker")
    return " ".join(matched)


def _render_card_html(card: BriefingCard, idx: int, issue_date: str | None = None) -> str:
    cat_code = CATEGORY_CODES.get(card.category, "POLICY")
    is_national = card.region == "전국"
    region_scope = "national" if is_national else "local"
    personas_str = _infer_card_personas(card)
    region_badge_html = (
        '<span class="region-badge region-national">전국 공통</span>'
        if is_national
        else f'<span class="region-badge region-local">지역 · {html.escape(card.region)}</span>'
    )
    tags_html = "".join(
        f'<span class="target-tag">#{html.escape(tag)}</span>' for tag in card.target_tags
    )
    points_html = "".join(
        f"<li>{html.escape(pt)}</li>" for pt in card.key_points
    )
    date_badge = (
        f'<span class="date-mono-tag">{html.escape(issue_date)}</span>'
        if issue_date
        else ""
    )
    editor_insight = (
        card.editor_comment.strip()
        or _build_default_editor_comment(card.category, card.region, card.source_name)
    )
    searchable_blob = " ".join(
        [
            card.region,
            "전국 공통" if is_national else f"{card.region} 지역",
            card.category,
            cat_code,
            " ".join(card.target_tags),
            card.headline,
            card.one_line_summary,
            card.eligibility,
            " ".join(card.key_points),
            editor_insight,
            card.source_name,
        ]
    )

    return f"""
    <article class="briefing-card" data-filter-card="1" data-category="{html.escape(card.category)}" data-personas="{personas_str}" data-region-scope="{region_scope}" data-region-name="{html.escape(card.region)}" data-search-text="{html.escape(searchable_blob)}">
      <button class="card-summary-trigger" type="button" aria-expanded="false">
        <span class="card-index-col">{idx:02d}</span>
        <div class="card-summary-main">
          <div class="card-meta-row">
            {region_badge_html}
            <span class="cat-badge"><span class="cat-code">{cat_code}</span>{html.escape(card.category)}</span>
            {tags_html}
            {date_badge}
          </div>
          <h2 class="card-headline">{html.escape(card.headline)}</h2>
          <p class="card-preview-line">{html.escape(card.one_line_summary)}</p>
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
              <span class="dossier-kicker">EXECUTIVE SUMMARY</span>
              <p class="dossier-summary-text">{html.escape(card.one_line_summary)}</p>
            </div>
            <div class="dossier-grid">
              <div class="dossier-col">
                <div class="dossier-title">01 / KEY PROVISIONS</div>
                <ul class="key-points-list">
                  {points_html}
                </ul>
              </div>
              <div class="dossier-meta-stack">
                <div class="dossier-col">
                  <div class="dossier-title">02 / ELIGIBILITY</div>
                  <p>{html.escape(card.eligibility)}</p>
                </div>
                <div class="dossier-col">
                  <div class="dossier-title">03 / HOW TO APPLY</div>
                  <p>{html.escape(card.action_guide)}</p>
                </div>
              </div>
            </div>
            <div class="dossier-insight">
              <div class="dossier-insight-head">
                <span class="dossier-insight-badge">EDITOR'S INSIGHT</span>
                <span class="dossier-insight-label">04 / 에디터 실전 해설</span>
              </div>
              <p>{html.escape(editor_insight)}</p>
            </div>
            <div class="card-footer">
              <span class="source-agency">SOURCE &middot; {html.escape(card.source_name)}</span>
              <a class="source-btn" href="{html.escape(card.source_url)}" target="_blank" rel="noopener noreferrer">
                공식 원문 열기 &#8599;
              </a>
            </div>
          </div>
        </div>
      </div>
    </article>
    """


def _render_sponsor_banner(root_prefix: str = "") -> str:
    """강화도 맛집 Horses PIZZA & BURGER 매거진형 로컬 다이닝 배너."""
    return f"""
    <section class="sponsor-banner-wrap" aria-label="추천 로컬 다이닝 안내" data-reveal>
      <div class="sponsor-eyebrow-row">
        <span>CURATED LOCAL DINING &middot; AD</span>
        <span>GANGHWA-DO &middot; AMERICAN DINER</span>
      </div>
      <a class="sponsor-card" href="https://naver.me/5nh6qTFM" target="_blank" rel="noopener noreferrer sponsored">
        <div class="horses-art-tile" aria-hidden="true">
          <div class="horses-logo-stack">
            <img class="horses-logo-img" src="{root_prefix}assets/horses-logo.png" alt="Horses 로고" width="126" height="55" loading="lazy" />
            <span class="horses-neon-sub">BURGER &middot; PIZZA &middot; COFFEE</span>
          </div>
          <img class="horses-mascot-img" src="{root_prefix}assets/horses-mascot.png" alt="Horses 마스코트" width="49" height="104" loading="lazy" />
        </div>
        <div class="sponsor-body">
          <div class="sponsor-badges">
            <span class="sponsor-hot-pill">강화도 노을 맛집</span>
            <span class="sponsor-sub-pill">AMERICAN DINER</span>
            <span class="sponsor-meta-note">넓은 전용 주차 &middot; 연중무휴</span>
          </div>
          <h3 class="sponsor-headline">Horses PIZZA &amp; BURGER — 강화도 아메리칸 수제버거 &amp; 피자</h3>
          <p class="sponsor-desc">
            강화 속노랑 고구마 피자 &middot; 리얼 크리스피 치킨 &amp; 통새우 수제버거 &middot; 크리스피 치킨 &amp; 커피 (인천 강화군 불은면 중앙로 540)
          </p>
        </div>
        <span class="sponsor-cta-pill">
          <span class="sponsor-naver-dot" aria-hidden="true"></span>
          <span>네이버 지도 · 메뉴 보기 &#8599;</span>
        </span>
      </a>
    </section>
    """


def _render_closing_band(config: AppConfig, total_issues: int, root_prefix: str = "") -> str:
    year = datetime.now(KST).year
    return f"""
    <footer class="closing-band" data-reveal>
      <div class="closing-top">
        <div class="closing-Pitch">
          <div style="font-size:1.25rem;font-weight:740;letter-spacing:-0.02em;">
            Every policy that matters, <span class="closing-serif">distilled</span> at dawn.
          </div>
          <p>{html.escape(config.site_subtitle)}</p>
        </div>
        <a class="pill-action" href="#top" style="background:transparent;border-color:rgba(243,239,230,0.22);color:#f3efe6;">맨 위로 이동 &#8593;</a>
      </div>
      <div class="wordmark-fit-box" aria-hidden="true">
        <span class="fitted-wordmark" id="fitted-wordmark">POLICY BRIEF.</span>
      </div>
      <div class="closing-colophon">
        <span>&copy; {year} {html.escape(config.site_title)}</span>
        <nav aria-label="사이트 정보 및 약관" style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;">
          <a href="{root_prefix}about.html" style="color:rgba(243,239,230,0.82);text-decoration:underline;text-underline-offset:3px;">소개 (About)</a>
          <a href="{root_prefix}privacy.html" style="color:rgba(243,239,230,0.82);text-decoration:underline;text-underline-offset:3px;">개인정보처리방침 (Privacy)</a>
          <a href="{root_prefix}contact.html" style="color:rgba(243,239,230,0.82);text-decoration:underline;text-underline-offset:3px;">문의하기 (Contact)</a>
        </nav>
        <span>PUBLISHED DAILY AT 07:17 KST &middot; {total_issues:02d} EDITIONS ARCHIVED</span>
      </div>
    </footer>
    """


def _build_json_ld(title: str, desc: str, url: str, lang: str, config: AppConfig) -> str:
    """검색·AI 검색용 구조화 데이터. 브리핑 글은 BlogPosting, 나머지는 WebPage."""
    publisher = {"@type": "Organization", "name": config.site_title, "url": f"{config.site_url}/"}
    data = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "description": desc,
        "url": url,
        "inLanguage": lang,
        "isPartOf": {"@type": "WebSite", "name": config.site_title, "url": f"{config.site_url}/"},
        "publisher": publisher,
    }
    if "/posts/" in url:
        data.update(
            {
                "@type": "BlogPosting",
                "headline": title.split(" | ")[0][:110],
                "datePublished": url.rsplit("/", 1)[-1].removesuffix(".html"),
                "image": f"{config.site_url}/assets/og.png",
                "author": publisher,
            }
        )
    # "</script>"가 끼어들지 못하게 "<"를 이스케이프합니다
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def _build_llms_txt(issues: list[DailyIssue], config: AppConfig) -> str:
    """AI 검색이 사이트를 요약해 읽을 수 있는 안내 파일 (llmstxt.org 형식)."""
    lines = [
        f"# {config.site_title}",
        "",
        f"> {config.site_subtitle}",
        "",
        "각 항목은 공식 기관 원문 링크를 함께 제공합니다. 최종 요건은 원문에서 확인해야 합니다.",
        "",
        "## 주요 페이지",
        f"- [홈]({config.site_url}/): 최신 브리핑과 검색·필터",
        f"- [환급·달력]({config.site_url}/toolkit.html): 미환급금 조회와 연간 세금·지원금 달력",
        f"- [English guide]({config.site_url}/foreigners.html): benefits and travel guide for foreigners in Korea",
        f"- [소개]({config.site_url}/about.html)",
        "",
        "## 최근 브리핑",
    ]
    lines += [f"- [{i.date} {i.issue_title}]({config.site_url}/posts/{i.date}.html)" for i in issues[:15]]
    return "\n".join(lines) + "\n"


def _render_layout(
    *,
    page_title: str,
    meta_desc: str,
    canonical_url: str,
    root_prefix: str,
    config: AppConfig,
    body_html: str,
    total_issues: int = 1,
    is_english_page: bool = False,
    active_nav: str = "",
) -> str:
    css_ver = hashlib.sha256(STYLE_CSS.encode("utf-8")).hexdigest()[:8]
    js_ver = hashlib.sha256(APP_JS.encode("utf-8")).hexdigest()[:8]
    html_lang = "en" if is_english_page else "ko"
    toolkit_active_cls = " is-active" if active_nav == "toolkit" else ""
    grants_active_cls = " is-active" if active_nav == "grants" else ""
    finance_active_cls = " is-active" if active_nav == "finance" else ""
    if config.site_title.startswith("데일리 "):
        brand_title_html = (
            '<span class="brand-prefix">데일리 </span>'
            + html.escape(config.site_title[4:])
        )
    else:
        brand_title_html = html.escape(config.site_title)
    if is_english_page:
        lang_toggle_html = (
            f'<a class="lang-switch-pill" href="/" aria-label="한국어 메인 페이지로 전환">'
            '<span class="lang-opt is-active">English</span>'
            '<span class="lang-opt">Korean</span>'
            "</a>"
        )
    else:
        lang_toggle_html = (
            f'<a class="lang-switch-pill" href="{root_prefix}foreigners.html" aria-label="Switch to English Guide">'
            '<span class="lang-opt">English</span>'
            '<span class="lang-opt is-active">Korean</span>'
            "</a>"
        )
    return f"""<!DOCTYPE html>
<html lang="{html_lang}" id="top">
<head>
  <script async src="https://www.googletagmanager.com/gtm.js?id=GTM-PDP67D77"></script>
  <script>window.clarity=window.clarity||function(){{(window.clarity.q=window.clarity.q||[]).push(arguments);}};</script>
  <script async src="https://www.clarity.ms/tag/zsaf28ebrr"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    document.documentElement.classList.add('js');
  </script>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="google-site-verification" content="WNeliHvJiYr8f5ap7gdINqKD2b3sm8LRc7n4EWnV0GM" />
  <meta name="naver-site-verification" content="a11534c7d8f9561bf80e0cce91f68e696a94ace6" />
  <meta name="naver-site-verification" content="74649f431110e6416a3ad5f3b2340bf39f52c404" />
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}" />
  <meta property="og:type" content="{'article' if '/posts/' in canonical_url else 'website'}" />
  <meta property="og:site_name" content="{html.escape(config.site_title)}" />
  <meta property="og:locale" content="{'en_US' if is_english_page else 'ko_KR'}" />
  <meta property="og:image" content="{html.escape(config.site_url)}/assets/og.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <script type="application/ld+json">{_build_json_ld(page_title, meta_desc, canonical_url, html_lang, config)}</script>
  <meta property="og:title" content="{html.escape(page_title)}" />
  <meta property="og:description" content="{html.escape(meta_desc)}" />
  <meta property="og:url" content="{html.escape(canonical_url)}" />
  <link rel="canonical" href="{html.escape(canonical_url)}" />
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='12' fill='%23c93b14'/%3E%3C/svg%3E" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500;600&display=swap" media="print" onload="this.media='all'" />
  <noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500;600&display=swap" /></noscript>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" media="print" onload="this.media='all'" />
  <noscript><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" /></noscript>
  <link rel="stylesheet" href="{root_prefix}assets/style.css?v={css_ver}" />
</head>
<body>
  <nav class="site-nav">
    <div class="container nav-inner">
      <a class="brand-wrap" href="/">
        <span class="brand-dot"></span>
        <span class="brand-link">{brand_title_html}</span>
        <span class="brand-edition-tag">MORNING DISPATCH</span>
      </a>
      <div class="header-actions">
        <span class="hud-readout" id="scroll-pct-readout" aria-hidden="true">INDEX 00%</span>
        {lang_toggle_html}
        <a class="pill-action{toolkit_active_cls}" href="{root_prefix}toolkit.html">환급·달력</a>
        <a class="pill-action{grants_active_cls}" href="{root_prefix}grants/">지원사업</a>
        <a class="pill-action{finance_active_cls}" href="{root_prefix}finance/">금융·절세</a>
        <a class="pill-action nav-archive-link" href="/#archive-section">ARCHIVE</a>
        <button class="pill-action" id="theme-toggle" type="button">DARK</button>
      </div>
    </div>
    <div class="scroll-progress-track" aria-hidden="true">
      <div class="scroll-progress-bar" id="scroll-progress-bar"></div>
    </div>
  </nav>

  <main class="container">
    {body_html}
    {_render_closing_band(config, total_issues, root_prefix=root_prefix)}
  </main>

  <script src="{root_prefix}assets/app.js?v={js_ver}"></script>
</body>
</html>
"""


def _build_rss_xml(issues: list[DailyIssue], config: AppConfig) -> str:
    items_xml: list[str] = []
    for issue in issues[:20]:
        link = f"{config.site_url}/posts/{issue.date}.html"
        dt = datetime.strptime(issue.date, "%Y-%m-%d").replace(
            hour=7, minute=17, tzinfo=KST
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
    urls = [
        f"  <url><loc>{html.escape(config.site_url)}/</loc></url>",
        f"  <url><loc>{html.escape(config.site_url)}/grants/</loc></url>",
        f"  <url><loc>{html.escape(config.site_url)}/finance/</loc></url>",
        f"  <url><loc>{html.escape(config.site_url)}/toolkit.html</loc></url>",
        f"  <url><loc>{html.escape(config.site_url)}/foreigners.html</loc></url>",
        f"  <url><loc>{html.escape(config.site_url)}/about.html</loc></url>",
        f"  <url><loc>{html.escape(config.site_url)}/privacy.html</loc></url>",
        f"  <url><loc>{html.escape(config.site_url)}/contact.html</loc></url>",
    ]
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


HOME_CARD_LIMIT = 12


def build_static_site(
    issues: list[DailyIssue],
    config: AppConfig,
    output_dir: Path = SITE_OUTPUT_DIR,
    grants_payload: dict | None = None,
    grants_diagnostics: dict | None = None,
) -> Path:
    """저장된 전체 DailyIssue를 바탕으로 정적 웹사이트(site/)를 생성합니다."""
    assets_dir = output_dir / "assets"
    posts_out_dir = output_dir / "posts"
    grants_out_dir = output_dir / "grants"
    assets_dir.mkdir(parents=True, exist_ok=True)
    posts_out_dir.mkdir(parents=True, exist_ok=True)
    grants_out_dir.mkdir(parents=True, exist_ok=True)

    today_kst = datetime.now(KST).date()
    if grants_payload is None:
        grants_payload, auto_diag = collect_and_update_grants(
            config,
            prev_grants_path=grants_out_dir / "grants.json",
            demo=False,
            today_kst=today_kst,
        )
        if grants_diagnostics is None:
            grants_diagnostics = auto_diag
    if grants_diagnostics is None:
        grants_diagnostics = {
            "grants_validation_dropped": {"invalid_url": 0, "invalid_date": 0, "expired": 0, "duplicate": 0},
            "grants_source_failed": [],
            "grants_last_success": grants_payload.get("generated_at"),
            "grants_count": int(grants_payload.get("total_count", len(grants_payload.get("items", [])))),
        }

    (output_dir / ".nojekyll").write_text("", encoding="utf-8")
    (output_dir / "google86308375d6fd1dc3.html").write_text(
        "google-site-verification: google86308375d6fd1dc3.html\n",
        encoding="utf-8",
    )
    parsed_host = urllib.parse.urlparse(config.site_url).hostname or ""
    if parsed_host and not parsed_host.endswith(".github.io") and parsed_host != "example.github.io":
        (output_dir / "CNAME").write_text(f"{parsed_host}\n", encoding="utf-8")
    (assets_dir / "style.css").write_text(STYLE_CSS, encoding="utf-8")
    (assets_dir / "app.js").write_text(APP_JS, encoding="utf-8")
    static_media_dir = DATA_DIR / "assets"
    if static_media_dir.is_dir():
        for src_file in static_media_dir.iterdir():
            if src_file.is_file():
                shutil.copy2(src_file, assets_dir / src_file.name)

    total_issues = len(issues)
    today_kst = datetime.now(KST).date()

    # 1. 개별 날짜 포스트 페이지 생성
    for i, issue in enumerate(issues):
        vol_num = total_issues - i
        national_count = sum(1 for c in issue.cards if c.region == "전국")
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
        <section class="hero-stage" id="hero-stage">
          <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
          <div class="hero-grain" aria-hidden="true"></div>
          <div class="hero-content">
            <div class="hero-hud-bar">
              <span class="hero-live-badge"><span class="pulse-dot"></span>EDITION VOL.{vol_num:02d} &middot; {html.escape(issue.date)}</span>
              <button class="pill-action" id="copy-link-btn" type="button" style="border-color:rgba(245,241,232,0.22);color:#f5f1e8;">SHARE LINK &#8599;</button>
            </div>
            <div class="hero-grid">
              <div>
                <p class="hero-kicker">Daily Policy &amp; Life Intelligence</p>
                <h1 class="issue-main-title">{html.escape(issue.issue_title)}</h1>
                <p class="issue-opening-note">{html.escape(issue.opening_note)}</p>
              </div>
              <aside class="hero-spec-card">
                <p class="spec-label">DISPATCH TELEMETRY</p>
                <div class="spec-rows">
                  <div class="spec-row"><span class="spec-key">엄선 브리핑</span><span class="spec-val">{len(issue.cards):02d} ITEMS</span></div>
                  <div class="spec-row"><span class="spec-key">전국 공통 비중</span><span class="spec-val">{national_count:02d} / {len(issue.cards):02d}</span></div>
                  <div class="spec-row"><span class="spec-key">출처 검증</span><span class="spec-val">100% OFFICIAL</span></div>
                </div>
                <button class="hero-cta-pill" id="hero-jump-btn" type="button">
                  <span>이 호의 브리핑 바로 읽기</span>
                  <span aria-hidden="true">&darr;</span>
                </button>
              </aside>
            </div>
          </div>
        </section>

        <div class="feed-header-row" id="cards-feed" data-reveal>
          <div class="feed-header-left">
            <span class="section-mono-title">DISPATCH LEDGER</span>
            <span class="feed-hint">항목을 클릭하면 세부 요건과 원문 링크가 펼쳐집니다</span>
          </div>
          <div class="feed-header-right">
            <span class="count-readout">{len(issue.cards):02d} ITEMS</span>
            <button class="expand-all-btn" id="toggle-all-cards-btn" type="button">전체 펼치기 +</button>
          </div>
        </div>

        <section class="ledger-feed" data-reveal>
          {cards_html}
        </section>

        <div class="disclaimer-box" data-reveal>
          본 브리핑은 공공데이터포털 및 관계 부처 공식 발표 원문을 기반으로 교차 검증되었습니다.
          개인별 소득·재산·연령·체류자격에 따른 최종 요건은 각 항목의 공식 원문 링크에서 확인하시기 바랍니다.
        </div>

        {_render_sponsor_banner("../")}

        <nav class="post-nav" data-reveal>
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
            total_issues=total_issues,
        )
        (posts_out_dir / f"{issue.date}.html").write_text(post_html, encoding="utf-8")

    # 2. 메인 인덱스 페이지 생성
    if issues:
        latest = issues[0]
        latest_nat_count = sum(1 for c in latest.cards if c.region == "전국")
        feed_cards = [
            _render_card_html(card, idx)
            for idx, card in enumerate(latest.cards, start=1)
        ] + [
            _render_card_html(card, idx, issue_date=older.date)
            for older in issues[1:15]
            for idx, card in enumerate(older.cards, start=1)
        ]
        # 홈은 첫 화면 분량만 싣고, 나머지는 '더 불러오기·검색·필터' 때 app.js가 가져옵니다
        first_count = max(HOME_CARD_LIMIT, len(latest.cards))
        home_cards_html = "\n".join(feed_cards[:first_count])
        older_cards_html = "\n".join(feed_cards[first_count:])
        (assets_dir / "older-cards.html").write_text(older_cards_html, encoding="utf-8")
        older_ver = hashlib.sha256(older_cards_html.encode("utf-8")).hexdigest()[:8]
        total_visible_cards = sum(len(iss.cards) for iss in issues[:15])
        hub_banners_html = render_hub_duo_banners(today_kst)

        archive_items_html = "\n".join(
            f"""
            <a class="archive-item" href="posts/{html.escape(iss.date)}.html">
              <span class="vol-badge">VOL.{total_issues - idx_iss:02d}</span>
              <div>
                <div class="archive-item-title">{html.escape(iss.issue_title)}</div>
                <div class="archive-item-sub">{html.escape(" / ".join(c.category for c in iss.cards))}</div>
              </div>
              <span class="archive-date">{html.escape(iss.date)} &#8599;</span>
            </a>
            """
            for idx_iss, iss in enumerate(issues)
        )

        new_grants_cnt, closing_grants_cnt = compute_grants_briefing_stats(grants_payload, today_kst)
        index_body = f"""
        <section class="hero-stage" id="hero-stage">
          <canvas class="hero-mist-canvas" id="hero-mist-canvas" aria-hidden="true"></canvas>
          <div class="hero-grain" aria-hidden="true"></div>
          <div class="hero-content">
            <div class="hero-hud-bar">
              <span class="hero-live-badge"><span class="pulse-dot"></span>LIVE DISPATCH &middot; VOL.{total_issues:02d} &middot; {html.escape(latest.date)}</span>
              <span class="hero-clock" id="live-kst-clock" aria-hidden="true">SEOUL 07:17:00 KST</span>
            </div>
            <div class="hero-grid">
              <div>
                <p class="hero-kicker">Daily Policy, Tax &amp; Free Course Intelligence</p>
                <h1 class="issue-main-title">{html.escape(latest.issue_title)}</h1>
                <p class="issue-opening-note">{html.escape(latest.opening_note)}</p>
              </div>
              <aside class="hero-spec-card">
                <p class="spec-label">TODAY'S EDITION SPEC</p>
                <div class="spec-rows">
                  <div class="spec-row"><span class="spec-key">오늘의 큐레이션</span><span class="spec-val">{len(latest.cards):02d} BRIEFINGS</span></div>
                  <div class="spec-row"><span class="spec-key">전국 공통 해당</span><span class="spec-val">{latest_nat_count:02d} / {len(latest.cards):02d} ITEMS</span></div>
                  <div class="spec-row"><span class="spec-key">아카이브 누적</span><span class="spec-val">VOL.{total_issues:02d}</span></div>
                </div>
                <button class="hero-cta-pill" id="hero-jump-btn" type="button">
                  <span>브리핑 인덱스 열기</span>
                  <span aria-hidden="true">&darr;</span>
                </button>
              </aside>
            </div>
          </div>
        </section>

        {hub_banners_html}

        <section class="command-console" id="briefing-console" aria-label="브리핑 검색·상황별·지역 및 분야 필터">
          <div class="filter-top-row">
            <div class="search-wrap">
              <svg class="search-glyph" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6">
                <circle cx="7" cy="7" r="4.8" />
                <path d="M10.6 10.6L14 14" stroke-linecap="round" />
              </svg>
              <input
                type="search"
                id="search-input"
                class="search-input"
                placeholder="키워드 또는 지역 검색 (예: 연말정산, 고향사랑, 무료강좌, 인제, 서울...)"
              />
              <span class="search-kbd" aria-hidden="true">/</span>
            </div>
            <div class="region-segmented" role="group" aria-label="적용 지역 필터">
              <button class="region-btn active" type="button" data-region-filter="ALL">전체 지역</button>
              <button class="region-btn" type="button" data-region-filter="national">전국 공통만</button>
              <button class="region-btn" type="button" data-region-filter="local">지자체 한정</button>
            </div>
          </div>
          <div class="console-filter-group">
            <span class="console-row-label">내 상황</span>
            <div class="chip-row" role="group" aria-label="대상자 상황별 필터">
              <button class="persona-chip active" type="button" data-persona-chip="ALL">전체 대상</button>
              <button class="persona-chip" type="button" data-persona-chip="worker">직장인·일반</button>
              <button class="persona-chip" type="button" data-persona-chip="biz">사장님·프리랜서</button>
              <button class="persona-chip" type="button" data-persona-chip="youth">청년·신혼·육아</button>
              <button class="persona-chip" type="button" data-persona-chip="senior">중장년·어르신</button>
            </div>
          </div>
          <div class="console-filter-group">
            <span class="console-row-label">분야별</span>
            <div class="chip-row" role="group" aria-label="정책 분야별 필터">
              <button class="filter-chip active" type="button" data-chip="ALL"><span class="chip-dot"></span>전체</button>
              <button class="filter-chip" type="button" data-chip="세금·절세"><span class="chip-dot"></span>세금·절세</button>
              <button class="filter-chip" type="button" data-chip="지원금·혜택"><span class="chip-dot"></span>지원금·혜택</button>
              <button class="filter-chip" type="button" data-chip="소상공인·창업"><span class="chip-dot"></span>소상공인·창업</button>
              <button class="filter-chip" type="button" data-chip="무료강좌·교육"><span class="chip-dot"></span>무료강좌·교육</button>
              <button class="filter-chip" type="button" data-chip="국내거주 외국인"><span class="chip-dot"></span>국내거주 외국인</button>
              <button class="filter-chip" type="button" data-chip="해외진출·체류"><span class="chip-dot"></span>해외진출·체류</button>
              <button class="filter-chip" type="button" data-chip="법규·제도"><span class="chip-dot"></span>법규·제도</button>
              <button class="filter-chip" type="button" data-chip="금융·생활"><span class="chip-dot"></span>금융·생활</button>
            </div>
          </div>
        </section>

        <div class="feed-header-row">
          <div class="feed-header-left">
            <span class="section-mono-title">CURATED INDEX</span>
            <span class="feed-hint">클릭하면 세부 요건이 펼쳐집니다</span>
          </div>
          <div class="feed-header-right">
            <span class="count-readout" id="visible-count-label">{total_visible_cards:02d} ITEMS</span>
            <button class="expand-all-btn" id="toggle-all-cards-btn" type="button">전체 펼치기 +</button>
          </div>
        </div>

        <a id="foreigner-hub-callout" class="disclaimer-box hidden" href="foreigners.html" style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:14px;text-decoration:none;border-color:var(--accent);">
          <span><strong style="color:var(--accent);">한·영 상설 외국인 종합 가이드</strong> &middot; 국내거주 외국인(건보 감면·세금특례·강원도민증)과 해외·방한 예정자(K-ETA·부가세 환급·디지털 노마드·여행 핫플) 정책을 한눈에 비교해 보세요.</span>
          <span style="font-weight:700;color:var(--accent);white-space:nowrap;">English / Korean 가이드 보기 &rarr;</span>
        </a>

        <div class="hub-duo-grid" style="margin:0 0 14px;">
          <a class="disclaimer-box" href="grants/" style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin:0;text-decoration:none;">
            <span>오늘 지원사업 <strong>{new_grants_cnt}건</strong> &middot; 이번 주 마감 <strong>{closing_grants_cnt}건</strong></span>
            <span style="font-weight:700;color:var(--accent);white-space:nowrap;">지원사업 보기 &rarr;</span>
          </a>
          <a class="disclaimer-box" href="finance/" style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin:0;text-decoration:none;">
            <span>IRP &middot; ISA &middot; 노란우산 &middot; 청년도약</span>
            <span style="font-weight:700;color:var(--accent);white-space:nowrap;">금융·절세 혜택 &rarr;</span>
          </a>
        </div>

        <section id="cards-feed" class="ledger-feed" data-total-cards="{total_visible_cards}" data-older-src="assets/older-cards.html?v={older_ver}">
          {home_cards_html}
        </section>

        <div id="load-more-wrap" class="load-more-wrap hidden">
          <button id="load-more-btn" class="load-more-btn" type="button">지난 브리핑 더 불러오기</button>
        </div>

        <div id="filter-empty-state" class="disclaimer-box hidden">
          선택하신 검색어·상황·지역·분야에 해당하는 브리핑이 없습니다. 다른 필터를 선택해 보세요.
        </div>

        {_render_sponsor_banner("")}

        <div class="section-divider" id="archive-section" data-reveal>
          <h2>아카이브 레저</h2>
          <span class="count-readout">{total_issues:02d} VOLUMES</span>
        </div>
        <section class="archive-list" data-reveal>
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
        total_issues=total_issues,
    )
    (output_dir / "index.html").write_text(index_html, encoding="utf-8")

    # 2-A. 잠자는 내 돈(미환급금) 통합 조회 · 1~12월 연간 달력 · 고향사랑기부제 & 강원·인제 워케이션 허브 생성
    toolkit_html = _render_layout(
        page_title=f"잠자는 내 돈 6대 통합 조회 · 1~12월 세금 달력 · 고향사랑기부제 & 인제 워케이션 | {config.site_title}",
        meta_desc=(
            "수수료 0원 정부·공공기관 공식 미환급금 6대 통합 조회(국세·지방세·건보료·휴면예금·카드포인트·통신비), "
            "1~12월 연간 세무·지원금 달력, 고향사랑기부제 10만 원 전액 세액공제(+3만 원 답례품) 및 강원·인제 워케이션 가이드."
        ),
        canonical_url=f"{config.site_url}/toolkit.html",
        root_prefix="",
        config=config,
        body_html=render_toolkit_hub_body(today_kst) + _render_sponsor_banner(""),
        total_issues=total_issues,
        active_nav="toolkit",
    )
    (output_dir / "toolkit.html").write_text(toolkit_html, encoding="utf-8")

    # 2-B. 외국인·강원(인제)·디지털노마드 상시 한·영(EN/KR) 허브 페이지 생성 (Google 영문 SEO 타겟)
    foreigners_html = _render_layout(
        page_title=f"Korea Foreigner Benefits, Tax Cuts & Gangwon-Inje Workation Guide (2026) | {config.site_title}",
        meta_desc=(
            "2026 official bilingual guide (English/Korean) for foreigners in Korea: Visa-specific subsidies & NHIS cuts, "
            "Gangwon Benefit Easy digital resident card (Inje & Gangwon resorts/cafes), permanent F-1-D Digital Nomad Visa "
            "(1x GNI outside Seoul), and 50% engineer / 19% flat tax incentives."
        ),
        canonical_url=f"{config.site_url}/foreigners.html",
        root_prefix="",
        config=config,
        body_html=render_foreigner_hub_body(),
        total_issues=total_issues,
        is_english_page=True,
    )
    (output_dir / "foreigners.html").write_text(foreigners_html, encoding="utf-8")

    # 2-C. 애드센스 심사용 필수 페이지 3종 (소개 / 쿠키 고지 포함 개인정보처리방침 / 문의하기) 생성
    about_html = _render_layout(
        page_title=f"소개 (About) | {config.site_title}",
        meta_desc=f"{config.site_title}의 운영 취지, 공식 출처 교차 검증 파이프라인 및 에디터 해설 원칙을 안내합니다.",
        canonical_url=f"{config.site_url}/about.html",
        root_prefix="",
        config=config,
        body_html=render_about_page_body(config, total_issues),
        total_issues=total_issues,
    )
    (output_dir / "about.html").write_text(about_html, encoding="utf-8")

    privacy_html = _render_layout(
        page_title=f"개인정보처리방침 및 쿠키 고지 (Privacy Policy) | {config.site_title}",
        meta_desc=f"{config.site_title}의 개인정보처리방침, Google Analytics 및 AdSense 제3자 광고 쿠키 사용 및 거부 안내.",
        canonical_url=f"{config.site_url}/privacy.html",
        root_prefix="",
        config=config,
        body_html=render_privacy_page_body(config),
        total_issues=total_issues,
    )
    (output_dir / "privacy.html").write_text(privacy_html, encoding="utf-8")

    contact_html = _render_layout(
        page_title=f"문의하기 (Contact) | {config.site_title}",
        meta_desc=f"{config.site_title} 정정 요청, 정책·여행 제보 및 로컬 파트너십 문의 안내.",
        canonical_url=f"{config.site_url}/contact.html",
        root_prefix="",
        config=config,
        body_html=render_contact_page_body(config),
        total_issues=total_issues,
    )
    (output_dir / "contact.html").write_text(contact_html, encoding="utf-8")

    # 2-D. 맞춤 지원사업 공고 (기업마당 · K-Startup) 정적 JSON + 필터 페이지 생성
    (grants_out_dir / "grants.json").write_text(
        json.dumps(grants_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    grants_html = _render_layout(
        page_title=f"맞춤 지원사업 공고 (기업마당 · K-Startup) | {config.site_title}",
        meta_desc="중소벤처기업부 기업마당과 창업진흥원 K-Startup의 최신 지원사업 공고를 업종·지역·대상·마감일별로 맞춤 검색하세요.",
        canonical_url=f"{config.site_url}/grants/",
        root_prefix="../",
        config=config,
        body_html=render_grants_page_body(grants_payload, today_kst),
        total_issues=total_issues,
        active_nav="grants",
    )
    (grants_out_dir / "index.html").write_text(grants_html, encoding="utf-8")

    # 2-E. 맞춤 금융·절세 혜택 (IRP·ISA·노란우산·청년도약·지자체 통장) 페이지 생성
    finance_out_dir = output_dir / "finance"
    finance_out_dir.mkdir(parents=True, exist_ok=True)
    finance_html = _render_layout(
        page_title=f"맞춤 금융·절세 혜택 (IRP · ISA · 노란우산 · 청년도약) | {config.site_title}",
        meta_desc="연령대·직업군·지역별로 IRP 세액공제, ISA 비과세, 노란우산공제, 청년도약계좌, 비과세 종합저축 혜택을 한눈에 비교하세요.",
        canonical_url=f"{config.site_url}/finance/",
        root_prefix="../",
        config=config,
        body_html=render_finance_hub_body(),
        total_issues=total_issues,
        active_nav="finance",
    )
    (finance_out_dir / "index.html").write_text(finance_html, encoding="utf-8")

    # 3. RSS 2.0 & Sitemap & robots.txt & JSON API 생성
    (output_dir / "feed.xml").write_text(_build_rss_xml(issues, config), encoding="utf-8")
    (output_dir / "sitemap.xml").write_text(
        _build_sitemap_xml(issues, config), encoding="utf-8"
    )
    (output_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {config.site_url}/sitemap.xml\n",
        encoding="utf-8",
    )
    (output_dir / "llms.txt").write_text(_build_llms_txt(issues, config), encoding="utf-8")
    issues_records: list[dict] = [iss.to_dict() for iss in issues[:30]]
    issues_records.append(
        {
            "record_type": "grants_diagnostics",
            "grants_validation_dropped": grants_diagnostics.get("grants_validation_dropped", {}),
            "grants_source_failed": grants_diagnostics.get("grants_source_failed", []),
        }
    )
    (output_dir / "issues.json").write_text(
        json.dumps(issues_records, ensure_ascii=False, indent=2),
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
        "grants_last_success": grants_diagnostics.get("grants_last_success"),
        "grants_count": grants_diagnostics.get("grants_count", 0),
        "recent_7_harness_runs": recent_runs,
    }
    (output_dir / "status.json").write_text(
        json.dumps(status_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return output_dir
