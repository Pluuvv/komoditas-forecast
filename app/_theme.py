"""Centralized Design System: Stratum — Layers of data. Depth of insight."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]


def _logo_data_uri() -> str:
    # Prefer wide horizontal logo for header (matches Stratum lockup); fallback to square.
    for name in ["Stratum Data Layers Logo.png", "Stratum Data Layers Logo (Square).png"]:
        path = ROOT_DIR / name
        if path.exists():
            b64 = base64.b64encode(path.read_bytes()).decode("utf-8")
            return f"data:image/png;base64,{b64}"
    return ""


TOKENS = {
    "slate_900": "#111111",
    "slate_600": "#475569",
    "slate_300": "#CBD5E1",
    "slate_100": "#F1F5F9",
    "surface": "#FFFFFF",
    "primary": "#B4F04B",
    "primary_dark": "#0F5B2E",
    "primary_border": "#84CC16",
    "neutral": "#6B7280",
    "warning": "#F59E0B",
    "error": "#EF4444",
    "success": "#10B981",
}

CHART_PALETTE = [
    TOKENS["primary_dark"],
    TOKENS["primary"],
    TOKENS["neutral"],
    TOKENS["slate_600"],
    TOKENS["slate_300"],
    TOKENS["slate_900"],
]

_CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --stratum-bg: #EEF1EC;
    --stratum-surface: rgba(255, 255, 255, 0.72);
    --stratum-surface-solid: #FFFFFF;
    --stratum-lime: #B4F04B;
    --stratum-lime-line: #84CC16;
    --stratum-green: #0F5B2E;
    --stratum-text: #111111;
    --stratum-muted: #4B5B67;
    --stratum-border: rgba(17, 17, 17, 0.10);
    --shadow-card: 0 8px 24px rgba(15, 23, 42, 0.06), 0 2px 6px rgba(15, 23, 42, 0.04);
    --glass-blur: blur(14px);
    --space-gap: 1rem;
    --card-pad-y: 1.1rem;
    --card-pad-x: 1.25rem;
    --card-radius: 16px;
}

html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    color: var(--stratum-text);
}

.stApp {
    background: #E6EAEF !important;
}

.block-container {
    padding-top: 1.6rem !important;
    padding-bottom: 2rem !important;
    padding-left: 1.8rem !important;
    padding-right: 1.8rem !important;
    max-width: 1420px;
}

[data-testid="stColumn"], .ds-panel, .ds-ticker-strip, .ds-hero-dark {
    min-width: 0;
    box-sizing: border-box;
}

/* Vertical & horizontal rhythm — single uniform gap between all cards and sections */
[data-testid="stVerticalBlock"] { gap: var(--space-gap) !important; }
[data-testid="stHorizontalBlock"] { gap: var(--space-gap) !important; }
.stMarkdown { margin-bottom: 0 !important; }
.stRadio [role="radiogroup"] { gap: 0.35rem !important; flex-wrap: wrap; }
.stRadio label[data-baseweb="radio"] {
    background: rgba(255,255,255,0.62);
    padding: 0.28rem 0.7rem;
    border-radius: 999px;
    border: 1px solid rgba(17,17,17,0.08);
    margin-right: 0 !important;
}
.stRadio label[data-baseweb="radio"] > div:first-child { display: none; }
.stRadio label[data-baseweb="radio"] p { font-size: 0.8rem; font-weight: 600; color: #475569; }
div[data-testid="stRadio"] > label { font-size: 0.74rem !important; font-weight: 700 !important; color: #52606D !important; text-transform: uppercase; letter-spacing: 0.04em; }

/* Hide Streamlit footer/menu, keep sidebar collapse button (☰) for responsive mobile */
footer, #MainMenu, [data-testid="stAppDeployButton"], [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none !important; }
header[data-testid="stHeader"] {
    background: transparent !important;
    height: 2.2rem !important;
    min-height: 2.2rem !important;
}

/* Dark Left Sidebar (Harmonized Forest-Slate Palette) */
section[data-testid="stSidebar"] {
    background: #0D2922 !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08);
    min-width: 245px !important;
    max-width: 260px !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding-top: 1.25rem !important;
    padding-left: 0.9rem !important;
    padding-right: 0.9rem !important;
}
/* Hide default Streamlit multipage nav list so our custom styled nav is clean */
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {
    display: none !important;
}
.ds-sb-profile {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: 0.6rem 0.5rem 1.1rem 0.5rem;
    margin-bottom: 0.85rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.14);
}
.ds-sb-avatar {
    width: 72px;
    height: 72px;
    border-radius: 50%;
    background: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.25);
    margin-bottom: 0.7rem;
    overflow: hidden;
    padding: 8px;
}
.ds-sb-avatar img { width: 100%; height: 100%; object-fit: contain; }
.ds-sb-name { font-size: 1rem; font-weight: 800; color: #FFFFFF !important; letter-spacing: 0.04em; }
.ds-sb-sub { font-size: 0.74rem; color: #A7C4BA !important; margin-top: 0.15rem; }

/* Sidebar Nav Links — force high-contrast light text on dark sidebar */
section[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 10px !important;
    padding: 0.58rem 0.85rem !important;
    color: #E2ECE8 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    justify-content: flex-start !important;
    margin-bottom: 0.22rem !important;
    transition: all 0.15s ease;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a *,
section[data-testid="stSidebar"] [data-testid="stPageLink"] a p,
section[data-testid="stSidebar"] [data-testid="stPageLink"] a span {
    color: #E2ECE8 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    margin: 0 !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background: rgba(255, 255, 255, 0.10) !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover * {
    color: #FFFFFF !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] {
    background: rgba(180, 240, 75, 0.16) !important;
    border-color: rgba(180, 240, 75, 0.45) !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] * {
    color: #B4F04B !important;
}

/* Main Top Page Header Bar */
.ds-main-hdr {
    background: #FFFFFF;
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: var(--card-radius);
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.75rem;
    padding: var(--card-pad-y) var(--card-pad-x);
    margin: 0;
}
.ds-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.34rem 0.85rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    background: #F3FBEA;
    color: #12382E;
    border: 1px solid rgba(132, 204, 22, 0.40);
    white-space: nowrap;
}
.ds-pill-dot { width: 7px; height: 7px; border-radius: 50%; background: #84CC16; box-shadow: 0 0 0 3px rgba(132,204,22,0.16); }

/* Dark Featured KPI Card (Matches Sidebar #0D2922 — Tier 1 Focal Point) */
.ds-kpi-featured {
    background: #0D2922;
    color: #FFFFFF;
    border: 1px solid rgba(13, 41, 34, 0.14);
    border-radius: var(--card-radius);
    padding: var(--card-pad-y) var(--card-pad-x);
    box-shadow: 0 10px 24px rgba(13, 41, 34, 0.20);
    height: 100%;
    margin: 0;
    box-sizing: border-box;
}
.ds-kpi-featured .k-lbl { font-size: 0.74rem; font-weight: 600; color: #C5D9D1; display: flex; justify-content: space-between; align-items: center; text-transform: uppercase; letter-spacing: 0.04em; }
.ds-kpi-featured .k-val { font-size: 1.85rem; font-weight: 800; color: #FFFFFF; margin-top: 0.45rem; font-variant-numeric: tabular-nums; line-height: 1.1; letter-spacing: -0.02em; }
.ds-kpi-featured .k-sub { font-size: 0.72rem; color: #B4F04B; margin-top: 0.4rem; font-weight: 600; }

.ds-kpi-white {
    background: #FFFFFF;
    color: #111111;
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: var(--card-radius);
    padding: var(--card-pad-y) var(--card-pad-x);
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045);
    height: 100%;
    margin: 0;
}
.ds-kpi-white .k-lbl { font-size: 0.74rem; font-weight: 600; color: #64748B; display: flex; justify-content: space-between; align-items: center; text-transform: uppercase; letter-spacing: 0.04em; }
.ds-kpi-white .k-val { font-size: 1.75rem; font-weight: 800; color: #111111; margin-top: 0.45rem; font-variant-numeric: tabular-nums; line-height: 1.1; letter-spacing: -0.02em; }
.ds-kpi-white .k-sub { font-size: 0.72rem; color: #64748B; margin-top: 0.4rem; }
.ds-kpi-icon { width: 26px; height: 26px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 0.76rem; font-weight: 800; }
.ds-kpi-grid-2x2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-template-rows: repeat(2, 1fr);
    gap: var(--space-gap);
    width: 100%;
    height: 252px;
    min-height: 252px;
    box-sizing: border-box;
}
.ds-kpi-grid-3 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-template-rows: repeat(2, 1fr);
    gap: var(--space-gap);
    width: 100%;
    height: 252px;
    min-height: 252px;
    box-sizing: border-box;
}
.ds-kpi-grid-3 > :first-child {
    grid-column: 1 / -1;
}
.ds-kpi-grid-3 .ds-kpi-featured,
.ds-kpi-grid-3 .ds-kpi-white,
.ds-kpi-grid-2x2 .ds-kpi-featured,
.ds-kpi-grid-2x2 .ds-kpi-white {
    padding: var(--card-pad-y) var(--card-pad-x);
    border-radius: var(--card-radius);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-sizing: border-box;
    height: 100%;
}
.ds-watch-grid-6 {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: repeat(6, 1fr);
    gap: var(--space-gap);
    width: 100%;
    height: 100%;
    min-height: 644px;
    box-sizing: border-box;
}
.ds-watch-grid-6 .ds-panel {
    height: 100% !important;
    margin: 0 !important;
    padding: 0.75rem var(--card-pad-x) !important;
    border-radius: var(--card-radius) !important;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-sizing: border-box;
}
.ds-home-hero-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 0.65rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid rgba(15, 23, 42, 0.08);
}
.ds-chart-card-hdr {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 0.75rem;
    padding-bottom: 0.65rem;
    border-bottom: 1px solid rgba(15, 23, 42, 0.07);
}
.ds-legend-wrap {
    padding: 0.9rem 0 0.4rem 0;
    border-top: 1px solid rgba(15, 23, 42, 0.07);
}
.ds-legend-3x2 {
    display: grid;
    grid-template-columns: repeat(3, auto);
    justify-content: center;
    gap: 0.55rem 2.6rem;
    width: fit-content;
    max-width: 100%;
    margin: 0 auto;
}
.ds-legend-item {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    min-width: 0;
    font-size: 0.78rem;
    font-weight: 600;
    color: #334155;
}
.ds-legend-swatch {
    width: 18px;
    height: 3.5px;
    border-radius: 999px;
    flex-shrink: 0;
}
.ds-legend-lbl {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* Native Streamlit container(border=True) in Streamlit 1.68+ styled as crisp white web card */
[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stLayoutWrapper"] > div[data-testid="stVerticalBlock"] {
    background: #FFFFFF !important;
    border: 1px solid rgba(15, 23, 42, 0.07) !important;
    border-radius: var(--card-radius) !important;
    padding: var(--card-pad-y) var(--card-pad-x) !important;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045) !important;
    margin-top: 0 !important;
    margin-bottom: 0 !important;
}
div[data-testid="stLayoutWrapper"] > div[data-testid="stVerticalBlock"] [data-testid="stHorizontalBlock"] {
    align-items: center !important;
}
/* Avoid double card padding when a column sits inside a container */
[data-testid="stColumn"] > div[data-testid="stVerticalBlock"] {
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    padding: 0 !important;
    box-shadow: none !important;
    margin: 0 !important;
}
/* Top hero row & chart/watchlist row: equal heights with zero overflow into neighboring sections */
[data-testid="stHorizontalBlock"]:has(.ds-home-hero-inner),
[data-testid="stHorizontalBlock"]:has(.ds-chart-card-hdr) {
    align-items: stretch !important;
}
/* Merged hero+filter card aligned flush top/bottom with right KPI grid */
div[data-testid="stLayoutWrapper"]:has(.ds-home-hero-inner),
div[data-testid="stVerticalBlockBorderWrapper"]:has(.ds-home-hero-inner) {
    margin-top: 0 !important;
    margin-bottom: 0 !important;
}
div[data-testid="stLayoutWrapper"]:has(.ds-home-hero-inner) > div[data-testid="stVerticalBlock"],
div[data-testid="stVerticalBlockBorderWrapper"]:has(.ds-home-hero-inner) > div[data-testid="stVerticalBlock"] {
    margin: 0 !important;
    padding: var(--card-pad-y) var(--card-pad-x) !important;
    height: 252px !important;
    min-height: 252px !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    box-sizing: border-box !important;
}
/* Home unified Trend Index card aligned top/bottom with Watchlist stack */
div[data-testid="stLayoutWrapper"]:has(.ds-chart-card-hdr) > div[data-testid="stVerticalBlock"],
div[data-testid="stVerticalBlockBorderWrapper"]:has(.ds-chart-card-hdr) > div[data-testid="stVerticalBlock"] {
    margin: 0 !important;
    padding: var(--card-pad-y) var(--card-pad-x) !important;
    height: 644px !important;
    min-height: 644px !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    box-sizing: border-box !important;
}
div[data-testid="stLayoutWrapper"]:has(.ds-chart-card-hdr) .stPlotlyChart,
div[data-testid="stVerticalBlockBorderWrapper"]:has(.ds-chart-card-hdr) .stPlotlyChart,
div[data-testid="stLayoutWrapper"]:has(.ds-unified-card-hdr) .stPlotlyChart,
div[data-testid="stVerticalBlockBorderWrapper"]:has(.ds-unified-card-hdr) .stPlotlyChart {
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
    padding: 0 !important;
    border-radius: 0 !important;
}
.ds-unified-card-hdr {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 0.75rem;
    padding-bottom: 0.65rem;
    border-bottom: 1px solid rgba(15, 23, 42, 0.07);
}

/* Page Title Banner below Navbar (Level 1 Hierarchy) */
.ds-page-hdr {
    padding: 0.35rem 0.2rem 0.75rem 0.2rem;
    margin-bottom: 0.5rem;
    border-bottom: 1px solid rgba(15, 91, 46, 0.09);
}
.ds-topbar-title {
    margin: 0;
    font-size: clamp(1.25rem, 1.5vw + 0.65rem, 1.7rem);
    font-weight: 800;
    color: var(--stratum-text);
    letter-spacing: -0.025em;
    line-height: 1.2;
}
.ds-topbar-sub {
    margin: 0.3rem 0 0 0;
    font-size: 0.9rem;
    color: #52606D;
    font-weight: 500;
    line-height: 1.45;
}

/* Panels / cards (Level 2 & 3 Hierarchy) */
.ds-panel {
    background: rgba(255, 255, 255, 0.88);
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: var(--card-radius);
    padding: var(--card-pad-y) var(--card-pad-x);
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045), 0 1px 3px rgba(15, 23, 42, 0.03);
    margin: 0;
    backdrop-filter: blur(14px) saturate(115%);
    -webkit-backdrop-filter: blur(14px) saturate(115%);
    transition: transform 0.16s ease, box-shadow 0.16s ease;
}
.ds-panel:hover {
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.07), 0 2px 6px rgba(15, 23, 42, 0.04);
}
.ds-section-hdr {
    background: #FFFFFF;
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: var(--card-radius);
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.75rem;
    margin: 0;
    padding: var(--card-pad-y) var(--card-pad-x);
}
.ds-layer-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.7rem;
    border-radius: 999px;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    background: #F4F7F5;
    color: #12382E;
    border: 1px solid rgba(18, 56, 46, 0.12);
    white-space: nowrap;
}
.ds-section-eyebrow {
    font-size: 0.68rem;
    font-weight: 700;
    color: #4D7C2F;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.12rem;
}
.ds-section-title {
    font-size: 1.08rem;
    font-weight: 800;
    color: #111111;
    letter-spacing: -0.015em;
    line-height: 1.25;
}
.ds-section-sub {
    font-size: 0.78rem;
    color: #64748B;
    margin-top: 0.12rem;
    line-height: 1.4;
}
.ds-panel-hdr {
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #52606D;
    margin-bottom: 0.65rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.5rem;
}
.ds-ticker-strip {
    background: rgba(255,255,255,0.58);
    border: 1px solid rgba(255,255,255,0.72);
    border-radius: 20px;
    padding: 0.85rem 1.1rem;
    box-shadow: var(--shadow-card);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.8rem;
    margin-bottom: 0.75rem;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
}
.ds-hero-warm {
    background: #FFFFFF;
    border: 1px solid rgba(255,255,255,0.78);
    border-radius: 18px;
    padding: 1rem 1.05rem;
    box-shadow: 0 8px 22px rgba(15,23,42,0.05);
    backdrop-filter: blur(16px) saturate(120%);
    -webkit-backdrop-filter: blur(16px) saturate(120%);
    margin-bottom: 0.85rem;
}
.ds-hero-warm h2 { margin:0 0 0.2rem 0; font-size:1.15rem; color:#183B2A; letter-spacing:-0.01em; line-height:1.25; }
.ds-hero-warm p { margin:0; color:#52606D; font-size:0.84rem; line-height:1.5; }
.ds-kpi-row { display:grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap:0.75rem; margin-top:0.85rem; }
.ds-kpi {
    background: rgba(255,255,255,0.62);
    border: 1px solid rgba(255,255,255,0.8);
    border-radius: 14px;
    padding: 0.72rem 0.85rem;
    box-shadow: 0 2px 8px rgba(15,23,42,0.03);
}
.ds-kpi-label { font-size:0.66rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#64748B; margin-bottom:0.2rem; }
.ds-kpi-value { font-size:1.05rem; font-weight:800; color:#163A2A; font-variant-numeric: tabular-nums; }
.ds-kpi-note { font-size:0.7rem; color:#6B7280; margin-top:0.15rem; line-height:1.35; }
.ds-ticker-sym { font-size: 1.1rem; font-weight: 700; color: var(--stratum-text); }
.ds-ticker-meta { font-size: 0.78rem; color: var(--stratum-muted); }
.ds-ticker-stats { display: flex; gap: 0.75rem 1.25rem; flex-wrap: wrap; }
.ds-stat-lbl { font-size: 0.7rem; color: var(--stratum-muted); text-transform: uppercase; letter-spacing: 0.04em; }
.ds-stat-val { font-size: 1rem; font-weight: 700; color: var(--stratum-text); font-variant-numeric: tabular-nums; }

/* Watchlist */
.ds-watch-row {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;
    gap: 0.35rem 0.5rem; padding: 0.55rem 0.7rem; border-radius: 14px;
    border: 1px solid var(--stratum-border); background: var(--stratum-surface); margin-bottom: 0.42rem;
    font-variant-numeric: tabular-nums;
}
.ds-watch-row.active { background: #F7FBF2; border-color: rgba(132,204,22,0.45); box-shadow: inset 3px 0 0 var(--stratum-green); }
.ds-watch-name { font-size: 0.84rem; font-weight: 700; color: var(--stratum-text); }
.ds-watch-sub { font-size: 0.7rem; color: var(--stratum-muted); }
.ds-watch-price { font-size: 0.86rem; font-weight: 700; color: var(--stratum-text); text-align: right; }
.ds-up { color: #166534; font-weight: 600; font-size: 0.74rem; }
.ds-down { color: #B91C1C; font-weight: 600; font-size: 0.74rem; }

/* Dark hero panel */
.ds-hero-dark {
    background: #0F5B2E;
    color: #FFFFFF;
    border-radius: 20px;
    padding: 1.05rem 1.15rem;
    box-shadow: 0 8px 20px rgba(15, 91, 46, 0.14);
    border: 1px solid rgba(180, 240, 75, 0.28);
    margin-bottom: 0.75rem;
}
.ds-hero-top { display:flex; justify-content:space-between; align-items:center; margin-bottom:0.55rem; gap:0.5rem; }
.ds-hero-eyebrow { font-size:0.7rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:#D9F99D; }
.ds-hero-badge { font-size:0.68rem; font-weight:700; padding:0.16rem 0.55rem; border-radius:999px; background: rgba(180,240,75,0.18); color:#D9F99D; border:1px solid rgba(180,240,75,0.35); }
.ds-hero-main { font-size: 1.35rem; font-weight:700; color:#FFFFFF; margin:0.1rem 0; font-variant-numeric: tabular-nums; overflow-wrap:anywhere; }
.ds-hero-sub { font-size:0.79rem; color:#EAF7D6; margin-bottom:0.8rem; }
.ds-hero-grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap:0.6rem; border-top:1px solid rgba(255,255,255,0.16); padding-top:0.7rem; }
.ds-hero-stat-label { font-size:0.68rem; color:#D9F99D; }
.ds-hero-stat-val { font-size:0.94rem; font-weight:700; color:#F7FEE7; font-variant-numeric: tabular-nums; }

/* Native Streamlit components (Card Hierarchy) */
[data-testid="stMetric"] {
    background: rgba(255, 255, 255, 0.88);
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: var(--card-radius);
    padding: var(--card-pad-y) var(--card-pad-x) !important;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045), 0 1px 3px rgba(15, 23, 42, 0.03);
    backdrop-filter: blur(14px) saturate(115%);
    -webkit-backdrop-filter: blur(14px) saturate(115%);
}
[data-testid="stMetricLabel"] p {
    font-size: 0.72rem !important;
    font-weight: 700 !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #52606D !important;
}
[data-testid="stMetricValue"] {
    font-size: 1.45rem !important;
    font-weight: 800 !important;
    color: #163A2A !important;
    font-variant-numeric: tabular-nums;
}
[data-testid="stDataFrame"] {
    background: #FFFFFF;
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: 18px;
    padding: 0.6rem;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045);
    max-width: 100%;
    overflow: visible !important;
}
/* Clean HTML paginated table — zero internal vertical scroll */
.ds-tbl-wrap {
    width: 100%;
    overflow-x: auto;
}
.ds-tbl {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.84rem;
    font-variant-numeric: tabular-nums;
}
.ds-tbl thead th {
    text-align: left;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #52606D;
    padding: 0.65rem 0.8rem;
    border-bottom: 2px solid rgba(15, 23, 42, 0.08);
    background: #F8FAFC;
    white-space: nowrap;
}
.ds-tbl tbody td {
    padding: 0.6rem 0.8rem;
    border-bottom: 1px solid rgba(15, 23, 42, 0.06);
    color: #111111;
    white-space: nowrap;
}
.ds-tbl tbody tr:hover {
    background: #F3FBEA;
}
[data-testid="stElementContainer"],
[data-testid="stFullScreenFrame"],
.stPrintGraphic {
    overflow: visible !important;
    height: auto !important;
}
.stPlotlyChart {
    background: #FFFFFF !important;
    border: 1px solid rgba(15, 23, 42, 0.07);
    border-radius: var(--card-radius);
    padding: var(--card-pad-y) var(--card-pad-x);
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.045);
    width: 100% !important;
    max-width: 100% !important;
    height: auto !important;
    overflow: visible !important;
    box-sizing: border-box !important;
}
.stPlotlyChart > div,
.stPlotlyChart .js-plotly-plot,
.stPlotlyChart .plot-container,
.stPlotlyChart .svg-container {
    overflow: visible !important;
    max-width: 100% !important;
}
.stPlotlyChart svg.main-svg {
    max-width: 100% !important;
}
.stSelectbox > div > div, .stMultiSelect > div > div {
    border-radius: 12px !important;
    border-color: rgba(17,17,17,0.10) !important;
    background-color: rgba(255,255,255,0.72) !important;
    backdrop-filter: blur(8px);
}
.stButton > button {
    border-radius: 12px !important;
    border: 1px solid rgba(17,17,17,0.10) !important;
    font-weight: 600 !important;
    background: rgba(255,255,255,0.72) !important;
}
.stAlert { border-radius: 14px !important; border: 1px solid rgba(17,17,17,0.08) !important; backdrop-filter: blur(8px); }
.ds-sidebar-box {
    background: rgba(255,255,255,0.58);
    border: 1px solid rgba(255,255,255,0.72);
    border-radius: 16px;
    padding: 0.8rem 0.9rem;
    margin-top: 0.75rem;
    font-size: 0.78rem;
    line-height: 1.45;
    box-shadow: var(--shadow-card);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
}

/* Outer Container + Inner Symmetrical Clickable Cards (Tentang / About) */
.ds-acc-stack {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    padding: 1.65rem 1.85rem;
    background: rgba(255, 255, 255, 0.50);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(15, 23, 42, 0.09);
    border-radius: 22px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.045);
    width: 100%;
    box-sizing: border-box;
}
details.ds-acc-card {
    background: #FFFFFF;
    border: 1px solid rgba(15, 23, 42, 0.08);
    border-radius: 15px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.035);
    transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.18s ease;
    overflow: hidden;
    margin: 0;
}
details.ds-acc-card:hover {
    border-color: rgba(15, 91, 46, 0.24);
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.06);
}
details.ds-acc-card[open] {
    border-color: rgba(132, 204, 22, 0.58);
    box-shadow: 0 10px 24px rgba(15, 91, 46, 0.08);
}
summary.ds-acc-summary {
    list-style: none;
    cursor: pointer;
    padding: 1.05rem 1.25rem;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.85rem;
    user-select: none;
    transition: background-color 0.18s ease;
}
summary.ds-acc-summary::-webkit-details-marker {
    display: none;
}
summary.ds-acc-summary:hover {
    background: #F8FAF7;
}
details.ds-acc-card[open] > summary.ds-acc-summary {
    background: #F5FAEE;
    border-bottom: 1px solid rgba(132, 204, 22, 0.25);
}
.ds-acc-left {
    display: flex;
    align-items: center;
    gap: 0.85rem;
    flex: 1 1 280px;
    min-width: 0;
}
.ds-acc-icon {
    width: 36px;
    height: 36px;
    border-radius: 11px;
    background: #F3FBEA;
    border: 1px solid rgba(132, 204, 22, 0.35);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.ds-acc-eyebrow {
    font-size: 0.66rem;
    font-weight: 700;
    color: #4D7C2F;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    margin-bottom: 0.12rem;
}
.ds-acc-title {
    font-size: 0.98rem;
    font-weight: 700;
    color: #12382E;
    line-height: 1.25;
}
.ds-acc-sub {
    font-size: 0.78rem;
    color: #64748B;
    margin-top: 0.14rem;
    line-height: 1.35;
}
.ds-acc-right {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    flex-shrink: 0;
}
.ds-acc-tag {
    font-size: 0.68rem;
    font-weight: 600;
    color: #12382E;
    background: #F1F5F9;
    border: 1px solid rgba(15, 23, 42, 0.08);
    padding: 0.22rem 0.58rem;
    border-radius: 999px;
    white-space: nowrap;
}
.ds-acc-chevron {
    width: 28px;
    height: 28px;
    border-radius: 999px;
    background: #F8FAFC;
    border: 1px solid rgba(15, 23, 42, 0.08);
    display: flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.2s ease;
}
details.ds-acc-card[open] .ds-acc-chevron {
    transform: rotate(180deg);
    background: #B4F04B;
    border-color: #84CC16;
}
.ds-acc-body {
    padding: 0.95rem 1.2rem 1.15rem 1.2rem;
    font-size: 0.86rem;
    line-height: 1.65;
    color: #334155;
    background: #FFFFFF;
}
@keyframes dsAccSlide {
    from { opacity: 0; transform: translateY(-6px); }
    to { opacity: 1; transform: translateY(0); }
}
details.ds-acc-card[open] .ds-acc-body {
    animation: dsAccSlide 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}
.ds-acc-body ul {
    margin: 0.4rem 0 0 0;
    padding-left: 1.2rem;
}
.ds-acc-body li {
    margin-bottom: 0.38rem;
}
.ds-acc-code {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.78rem;
    background: #F1F5F9;
    color: #0F5B2E;
    padding: 0.1rem 0.38rem;
    border-radius: 6px;
}

@media (max-width: 960px) {
    .ds-web-nav-wrap { position: static; padding: 0.65rem 0.8rem; }
    .ds-web-nav-wrap [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
    .ds-nav-right [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; justify-content: flex-start !important; }
    .ds-nav-right [data-testid="stColumn"] { flex: 1 1 auto !important; min-width: fit-content !important; }
    .ds-kpi-row { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    div[data-testid="stLayoutWrapper"]:has(.ds-home-hero-inner) > div[data-testid="stVerticalBlock"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.ds-home-hero-inner) > div[data-testid="stVerticalBlock"],
    div[data-testid="stLayoutWrapper"]:has(.ds-chart-card-hdr) > div[data-testid="stVerticalBlock"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.ds-chart-card-hdr) > div[data-testid="stVerticalBlock"],
    .ds-kpi-grid-2x2,
    .ds-kpi-grid-3,
    .ds-watch-grid-6 {
        height: auto !important;
        min-height: auto !important;
        grid-template-rows: none !important;
    }
    .block-container { padding-left: 0.8rem !important; padding-right: 0.8rem !important; }
    .ds-acc-stack { padding: 1.05rem; gap: 0.8rem; border-radius: 18px; }
    summary.ds-acc-summary { padding: 0.9rem 1rem; }
}
@media (max-width: 540px) {
    .ds-kpi-row { grid-template-columns: 1fr; }
    .ds-kpi-grid-2x2,
    .ds-kpi-grid-3 { grid-template-columns: 1fr; min-height: auto; }
    .ds-kpi-grid-3 > :first-child { grid-column: auto; }
    .ds-legend-3x2 { grid-template-columns: repeat(2, auto); gap: 0.5rem 1.4rem; }
    .ds-acc-stack { padding: 0.85rem; gap: 0.7rem; }
    .ds-acc-right { width: 100%; justify-content: flex-end; }
}
</style>
"""


def _nav_pages() -> list[list[tuple[str, str]]]:
    """Return candidate (path,label) lists for st.page_link.

    Streamlit requires paths relative to the entrypoint script.
    """
    from pathlib import Path as _Path
    main_script = ""
    main_parent = ""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        ctx = get_script_run_ctx()
        if ctx and getattr(ctx, "main_script_path", None):
            p = _Path(ctx.main_script_path)
            main_script = p.name.lower()
            main_parent = p.parent.name.lower()
    except Exception:
        pass

    # Entrypoint is app/Home.py (recommended)
    if main_script == "home.py" or main_parent != "pages":
        return [[
            ("Home.py", "Home"),
            ("pages/1_Forecast.py", "Forecast"),
            ("pages/2_Model_Comparison.py", "Akurasi Model"),
            ("pages/3_Direction_Classifier.py", "Risiko & Regime"),
            ("pages/4_ASEANstats.py", "ASEAN & Komoditas"),
            ("pages/5_Tentang.py", "Tentang"),
        ]]

    # Entrypoint is a file inside pages/ (direct run). Sibling pages are relative.
    # Home may not be linkable as ../Home.py in all Streamlit versions; try both.
    return [[
        ("../Home.py", "Home"),
        ("1_Forecast.py", "Forecast"),
        ("2_Model_Comparison.py", "Akurasi Model"),
        ("3_Direction_Classifier.py", "Risiko & Regime"),
        ("4_ASEANstats.py", "ASEAN & Komoditas"),
        ("5_Tentang.py", "Tentang"),
    ], [
        ("Home.py", "Home"),
        ("pages/1_Forecast.py", "Forecast"),
        ("pages/2_Model_Comparison.py", "Akurasi Model"),
        ("pages/3_Direction_Classifier.py", "Risiko & Regime"),
        ("pages/4_ASEANstats.py", "ASEAN & Komoditas"),
        ("pages/5_Tentang.py", "Tentang"),
    ]]


_LUCIDE_PATHS = {
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "trending-up": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "check-circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/>',
    "table": '<path d="M12 3v18"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M3 15h18"/>',
    "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "arrow-up-right": '<line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/>',
    "arrow-down-right": '<line x1="7" y1="7" x2="17" y2="17"/><polyline points="17 7 17 17 7 17"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "info": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
    "chevron-down": '<polyline points="6 9 12 15 18 9"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>',
    "cpu": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/>',
}


def icon_svg(name: str, size: int = 15, color: str = "currentColor") -> str:
    """Return a crisp inline Lucide SVG icon (zero emoji dependency)."""
    inner = _LUCIDE_PATHS.get(name, _LUCIDE_PATHS["grid"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" style="display:inline-block;vertical-align:middle;">'
        f'{inner}</svg>'
    )


def render_card_header(
    eyebrow: str,
    title: str,
    subtitle: str | None = None,
    view_type: str = "",
    icon_name: str = "grid",
) -> None:
    """Render an inline header inside a unified white card (merges section title with chart/table)."""
    sub_html = f'<div class="ds-section-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    badge_html = (
        f'<span class="ds-layer-badge">{icon_svg(icon_name, 13, "#12382E")}'
        f'<span>{html.escape(view_type)}</span></span>'
        if view_type
        else ""
    )
    st.markdown(
        f'<div class="ds-unified-card-hdr">'
        f'<div><div class="ds-section-eyebrow">{html.escape(eyebrow)}</div>'
        f'<div class="ds-section-title">{html.escape(title)}</div>{sub_html}</div>'
        f'{badge_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_section_header(
    eyebrow: str,
    title: str,
    subtitle: str | None = None,
    view_type: str = "",
    icon_name: str = "grid",
) -> None:
    """Render standardized 3-tier section header (FanRuan visual hierarchy)."""
    sub_html = f'<div class="ds-section-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    badge_html = (
        f'<span class="ds-layer-badge">{icon_svg(icon_name, 13, "#12382E")}'
        f'<span>{html.escape(view_type)}</span></span>'
        if view_type
        else ""
    )
    st.markdown(
        f'<div class="ds-section-hdr">'
        f'<div><div class="ds-section-eyebrow">{html.escape(eyebrow)}</div>'
        f'<div class="ds-section-title">{html.escape(title)}</div>{sub_html}</div>'
        f'{badge_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_accordion_cards(cards: list[dict]) -> None:
    """Render clickable accordion cards with CSS expand animation inside one container.

    Each item expects keys: eyebrow, title, subtitle, tag, icon, body_html, and optional open (bool).
    """
    blocks = []
    chevron = icon_svg("chevron-down", 15, "#12382E")
    for item in cards:
        is_open = " open" if item.get("open") else ""
        ic_svg = icon_svg(item.get("icon", "info"), 18, "#0F5B2E")
        eyebrow = html.escape(str(item.get("eyebrow", "")))
        title = html.escape(str(item.get("title", "")))
        sub = html.escape(str(item.get("subtitle", "")))
        tag = html.escape(str(item.get("tag", "")))
        body_html = str(item.get("body_html", ""))
        tag_html = f'<span class="ds-acc-tag">{tag}</span>' if tag else ""
        card_html = (
            f'<details class="ds-acc-card"{is_open}>'
            f'<summary class="ds-acc-summary">'
            f'<div class="ds-acc-left">'
            f'<div class="ds-acc-icon">{ic_svg}</div>'
            f'<div><div class="ds-acc-eyebrow">{eyebrow}</div>'
            f'<div class="ds-acc-title">{title}</div>'
            f'<div class="ds-acc-sub">{sub}</div></div>'
            f'</div>'
            f'<div class="ds-acc-right">{tag_html}<span class="ds-acc-chevron">{chevron}</span></div>'
            f'</summary>'
            f'<div class="ds-acc-body">{body_html}</div>'
            f'</details>'
        )
        blocks.append(card_html)
    st.markdown(f'<div class="ds-acc-stack">{"".join(blocks)}</div>', unsafe_allow_html=True)


def render_nav() -> None:
    """Render vertical navigation inside the dark left sidebar using Material vector icons."""
    candidates = _nav_pages()
    pages = candidates[0]
    material_icons = [
        ":material/home:",
        ":material/trending_up:",
        ":material/analytics:",
        ":material/shield:",
        ":material/public:",
        ":material/info:",
    ]
    for (path, label), icon in zip(pages, material_icons):
        try:
            st.page_link(path, label=label, icon=icon, use_container_width=True)
        except Exception:
            alt = path.replace("pages/", "") if path.startswith("pages/") else f"pages/{path}" if path.endswith(".py") and "/" not in path and path != "Home.py" else path
            if alt == path and path == "Home.py":
                alt = "../Home.py"
            elif alt == path and path == "../Home.py":
                alt = "Home.py"
            try:
                st.page_link(alt, label=label, icon=icon, use_container_width=True)
            except Exception:
                pass


def apply_theme(title: str, subtitle: str, badge_text: str | None = None, show_header: bool = True) -> None:
    """Inject Stratum mockup-style CSS: dark left sidebar + clean light canvas + cards."""
    st.markdown(_CUSTOM_CSS, unsafe_allow_html=True)

    logo_src = _logo_data_uri()
    avatar_inner = (
        f'<img src="{logo_src}" alt="Stratum" />'
        if logo_src
        else '<span style="font-weight:800;color:#0E2A38;font-size:1.3rem;">S</span>'
    )

    with st.sidebar:
        st.markdown(
            f"""
            <div class="ds-sb-profile">
                <div class="ds-sb-avatar">{avatar_inner}</div>
                <div class="ds-sb-name">STRATUM</div>
                <div class="ds-sb-sub">Commodity & Risk Monitor</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_nav()

    if show_header:
        badge_html = (
            f'<span class="ds-pill"><span class="ds-pill-dot"></span>{html.escape(badge_text)}</span>'
            if badge_text
            else ""
        )
        st.markdown(
            f"""
        <div class="ds-main-hdr">
            <div>
                <h1 class="ds-topbar-title">{html.escape(title)}</h1>
                <p class="ds-topbar-sub">{html.escape(subtitle)}</p>
            </div>
            {badge_html}
        </div>
        """,
            unsafe_allow_html=True,
        )


def render_paginated_table(
    df,
    key_prefix: str,
    page_size: int = 10,
    caption: str | None = None,
    eyebrow: str | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    view_type: str = "",
    icon_name: str = "table",
    in_container: bool = True,
) -> None:
    """Render a DataFrame as a crisp HTML table inside a paginated card (zero internal vertical scroll)."""
    import math
    import pandas as pd

    if df is None or df.empty:
        return

    total_rows = len(df)
    total_pages = max(1, math.ceil(total_rows / page_size))
    state_key = f"pg_{key_prefix}"
    if state_key not in st.session_state:
        st.session_state[state_key] = 1
    cur_page = max(1, min(int(st.session_state[state_key]), total_pages))
    st.session_state[state_key] = cur_page

    start = (cur_page - 1) * page_size
    end = min(start + page_size, total_rows)
    page_df = df.iloc[start:end].copy()

    def _fmt_cell(v):
        if pd.isna(v):
            return "—"
        if isinstance(v, pd.Timestamp):
            return str(v.date())
        if isinstance(v, float):
            return f"{v:,.4f}".rstrip("0").rstrip(".") if abs(v) < 10 else f"{v:,.2f}"
        return html.escape(str(v))

    ths = "".join(f"<th>{html.escape(str(c))}</th>" for c in page_df.columns)
    rows_html = []
    for _, row in page_df.iterrows():
        tds = "".join(f"<td>{_fmt_cell(row[c])}</td>" for c in page_df.columns)
        rows_html.append(f"<tr>{tds}</tr>")
    tbl_html = (
        f'<div class="ds-tbl-wrap"><table class="ds-tbl">'
        f'<thead><tr>{ths}</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        f'</table></div>'
    )

    def _render_inner():
        if eyebrow and title:
            render_card_header(eyebrow, title, subtitle, view_type=view_type, icon_name=icon_name)
        st.markdown(tbl_html, unsafe_allow_html=True)
        if total_pages > 1:
            c_info, c_prev, c_num, c_next = st.columns([3.0, 0.9, 1.2, 0.9], vertical_alignment="center")
            c_info.caption(f"Menampilkan baris {start + 1}–{end} dari {total_rows:,} data")
            if c_prev.button("← Prev", key=f"{state_key}_prev", disabled=(cur_page <= 1), use_container_width=True):
                st.session_state[state_key] = cur_page - 1
                st.rerun()
            c_num.markdown(
                f"<div style='text-align:center;font-size:0.8rem;font-weight:700;color:#12382E;'>Hal {cur_page} / {total_pages}</div>",
                unsafe_allow_html=True,
            )
            if c_next.button("Next →", key=f"{state_key}_next", disabled=(cur_page >= total_pages), use_container_width=True):
                st.session_state[state_key] = cur_page + 1
                st.rerun()
        elif caption:
            st.caption(caption)

    if in_container:
        with st.container(border=True):
            _render_inner()
    else:
        _render_inner()


def render_sidebar_status(status_title: str, status_detail: str) -> None:
    """Compatibility no-op: sidebar is hidden in Stratum layout."""
    return

def style_plotly(fig, height: int | None = None):
    """Apply clean, card-safe styling harmonized with Stratum tokens (zero title/legend overlap)."""
    layout_kwargs = dict(
        autosize=True,
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#243B2F", size=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.0)",
        margin=dict(l=20, r=20, t=58, b=72),
        title=dict(
            x=0.01,
            xanchor="left",
            y=0.96,
            yanchor="top",
            font=dict(size=14, color=TOKENS["primary_dark"], family="Plus Jakarta Sans, sans-serif"),
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.18,
            xanchor="left",
            x=0,
            bgcolor="rgba(255,255,255,0)",
            font=dict(size=11, color="#52606D"),
        ),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#0D2922", font_color="#F8FAF7", font_size=12, bordercolor="#0D2922"),
    )
    if height is not None:
        layout_kwargs["height"] = height
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        automargin=True,
        showgrid=False,
        linecolor="rgba(17,17,17,0.10)",
        tickfont=dict(color="#64748B"),
        title_font=dict(color="#64748B"),
    )
    fig.update_yaxes(
        automargin=True,
        showgrid=True,
        gridcolor="rgba(15, 91, 46, 0.08)",
        zeroline=False,
        tickfont=dict(color="#64748B"),
        title_font=dict(color="#64748B"),
    )
    fig.update_traces(line=dict(width=2.4), selector=dict(mode="lines"))
    return fig
