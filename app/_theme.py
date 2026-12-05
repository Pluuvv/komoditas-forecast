"""Centralized Design System: Light Trading Terminal (Warm Cream + Forest Green + Emerald + Gold)."""

from __future__ import annotations

import html
import streamlit as st

TOKENS = {
    "forest_900": "#0B3D2E",
    "forest_800": "#14532D",
    "forest_700": "#166534",
    "emerald_600": "#0D9488",
    "emerald_500": "#10B981",
    "emerald_100": "#D1FAE5",
    "cream_50": "#F7F9F3",
    "cream_100": "#F0F2E9",
    "white": "#FFFFFF",
    "gold_500": "#E9C46A",
    "gold_600": "#D4A017",
    "gold_text": "#926B0C",
    "earth_500": "#A47148",
    "slate_900": "#0F172A",
    "slate_600": "#475569",
    "slate_300": "#CBD5E1",
    "slate_100": "#F1F5F9",
    "danger": "#DC2626",
    "danger_bg": "#FEE2E2",
}

CHART_PALETTE = [
    TOKENS["forest_900"],
    TOKENS["emerald_600"],
    TOKENS["gold_600"],
    TOKENS["earth_500"],
    TOKENS["emerald_500"],
    TOKENS["slate_600"],
]

_CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --forest-900: #0B3D2E;
    --forest-800: #14532D;
    --emerald-600: #0D9488;
    --emerald-500: #10B981;
    --emerald-100: #D1FAE5;
    --cream-50: #F7F9F3;
    --cream-100: #F0F2E9;
    --surface: #FFFFFF;
    --gold-500: #E9C46A;
    --gold-600: #D4A017;
    --earth-500: #A47148;
    --text-main: #0F172A;
    --text-muted: #475569;
    --border-hairline: rgba(11, 61, 46, 0.10);
    --shadow-card: 0 1px 3px rgba(15, 23, 42, 0.04), 0 1px 2px rgba(15, 23, 42, 0.02);
}

html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    background-color: var(--cream-50) !important;
    color: var(--text-main);
}

.block-container {
    padding-top: 1.25rem !important;
    padding-bottom: 2rem !important;
    max-width: 1480px;
    width: 100%;
    box-sizing: border-box;
}

/* Ensure flex/grid children never force horizontal overflow */
[data-testid="stColumn"], .ds-panel, .ds-ticker-strip, .ds-watch-row, .ds-hero-dark {
    min-width: 0;
    box-sizing: border-box;
}

/* Hide Streamlit footer, menu & deploy button while keeping sidebar expand/collapse button visible */
footer, #MainMenu, [data-testid="stAppDeployButton"] {
    display: none !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}
[data-testid="stExpandSidebarButton"], [data-testid="collapsedControl"] {
    color: var(--forest-900) !important;
    background: var(--surface) !important;
    border: 1px solid var(--border-hairline) !important;
    border-radius: 10px !important;
    box-shadow: var(--shadow-card) !important;
}

/* Forest 900 Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0B3D2E 0%, #082F23 100%) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
section[data-testid="stSidebar"] * {
    color: #ECFDF5 !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"]::before {
    content: "🌿 ASEAN Commodity\\A CRISP-DM Forecast & Trade";
    white-space: pre-line;
    display: block;
    padding: 0.9rem 1rem 0.85rem 1rem;
    margin: 0 0.5rem 0.65rem 0.5rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    font-size: 0.95rem;
    font-weight: 700;
    line-height: 1.45;
    color: #FFFFFF;
}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
    border-radius: 10px;
    margin: 2px 8px;
    padding: 0.45rem 0.75rem;
    transition: background-color 0.15s ease;
}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
    background-color: rgba(255, 255, 255, 0.08) !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {
    background-color: rgba(13, 148, 136, 0.28) !important;
    border: 1px solid rgba(233, 196, 106, 0.35);
    font-weight: 600 !important;
}

/* Top Terminal Bar */
.ds-topbar {
    background: var(--surface);
    border: 1px solid var(--border-hairline);
    border-radius: 14px;
    padding: 0.9rem 1.25rem;
    margin-bottom: 0.95rem;
    box-shadow: var(--shadow-card);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
}
.ds-topbar-title {
    margin: 0;
    font-size: clamp(1.08rem, 1.3vw + 0.55rem, 1.35rem);
    font-weight: 700;
    color: var(--forest-900);
    letter-spacing: -0.02em;
    overflow-wrap: anywhere;
}
.ds-topbar-sub {
    margin: 0.18rem 0 0 0;
    font-size: clamp(0.78rem, 0.4vw + 0.68rem, 0.875rem);
    color: var(--text-muted);
    overflow-wrap: anywhere;
}
.ds-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.3rem 0.7rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    background: var(--emerald-100);
    color: var(--forest-900);
    border: 1px solid rgba(13, 148, 136, 0.22);
    white-space: nowrap;
}
.ds-pill-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--emerald-500);
}

/* Terminal Panel Card */
.ds-panel {
    background: var(--surface);
    border: 1px solid var(--border-hairline);
    border-radius: 14px;
    padding: 0.95rem 1.05rem;
    box-shadow: var(--shadow-card);
    margin-bottom: 0.75rem;
}
.ds-panel-hdr {
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-muted);
    margin-bottom: 0.65rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

/* Ticker Header Strip (Center Column Top) */
.ds-ticker-strip {
    background: var(--surface);
    border: 1px solid var(--border-hairline);
    border-radius: 14px;
    padding: 0.85rem 1.1rem;
    box-shadow: var(--shadow-card);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.8rem;
    margin-bottom: 0.65rem;
}
.ds-ticker-sym {
    font-size: clamp(1rem, 0.8vw + 0.7rem, 1.2rem);
    font-weight: 700;
    color: var(--forest-900);
}
.ds-ticker-meta {
    font-size: 0.78rem;
    color: var(--text-muted);
}
.ds-ticker-stats {
    display: flex;
    gap: 0.75rem 1.25rem;
    flex-wrap: wrap;
}
.ds-stat-lbl {
    font-size: 0.7rem;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.ds-stat-val {
    font-size: clamp(0.88rem, 0.5vw + 0.72rem, 1rem);
    font-weight: 700;
    color: var(--text-main);
    font-variant-numeric: tabular-nums;
}

/* Watchlist Row Cards */
.ds-watch-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.35rem 0.5rem;
    padding: 0.55rem 0.7rem;
    border-radius: 10px;
    border: 1px solid var(--border-hairline);
    background: var(--surface);
    margin-bottom: 0.42rem;
    font-variant-numeric: tabular-nums;
}
.ds-watch-row.active {
    background: var(--cream-100);
    border-color: var(--emerald-600);
    box-shadow: inset 3px 0 0 var(--forest-900);
}
.ds-watch-name {
    font-size: 0.84rem;
    font-weight: 700;
    color: var(--text-main);
}
.ds-watch-sub {
    font-size: 0.7rem;
    color: var(--text-muted);
}
.ds-watch-price {
    font-size: 0.86rem;
    font-weight: 700;
    color: var(--text-main);
    text-align: right;
}
.ds-up { color: #047857; font-weight: 600; font-size: 0.74rem; }
.ds-down { color: #B91C1C; font-weight: 600; font-size: 0.74rem; }

/* Dark Forest Signal & Forecast Panel (Right Column) */
.ds-hero-dark {
    background: linear-gradient(155deg, #0B3D2E 0%, #14532D 100%);
    color: #FFFFFF;
    border-radius: 14px;
    padding: 1.05rem 1.15rem;
    box-shadow: 0 8px 20px rgba(11, 61, 46, 0.14);
    border: 1px solid rgba(233, 196, 106, 0.28);
    margin-bottom: 0.75rem;
}
.ds-hero-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.55rem;
}
.ds-hero-eyebrow {
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #A7F3D0;
}
.ds-hero-badge {
    font-size: 0.68rem;
    font-weight: 700;
    padding: 0.16rem 0.5rem;
    border-radius: 999px;
    background: rgba(233, 196, 106, 0.2);
    color: #E9C46A;
    border: 1px solid rgba(233, 196, 106, 0.45);
}
.ds-hero-main {
    font-size: clamp(1.15rem, 1vw + 0.85rem, 1.45rem);
    font-weight: 700;
    color: #FFFFFF;
    margin: 0.1rem 0;
    font-variant-numeric: tabular-nums;
    overflow-wrap: anywhere;
}
.ds-hero-sub {
    font-size: 0.79rem;
    color: #D1FAE5;
    margin-bottom: 0.8rem;
}
.ds-hero-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
    gap: 0.6rem;
    border-top: 1px solid rgba(255, 255, 255, 0.14);
    padding-top: 0.7rem;
}
.ds-hero-stat-label {
    font-size: 0.68rem;
    color: #A7F3D0;
}
.ds-hero-stat-val {
    font-size: 0.94rem;
    font-weight: 700;
    color: #E9C46A;
    font-variant-numeric: tabular-nums;
}

/* Native Streamlit metric, dataframe, chart, button polish */
[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid var(--border-hairline);
    border-radius: 14px;
    padding: 0.85rem 1rem;
    box-shadow: var(--shadow-card);
}
[data-testid="stDataFrame"], .stPlotlyChart {
    background: var(--surface);
    border: 1px solid var(--border-hairline);
    border-radius: 14px;
    padding: 0.45rem;
    box-shadow: var(--shadow-card);
    max-width: 100%;
    overflow-x: auto;
}

/* Responsive Breakpoints (Compact Desktop, Tablet, Mobile & Browser Zoom 125%-200%) */
@media (max-width: 1199px) {
    [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 0.85rem !important;
    }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 1 1 260px !important;
        min-width: 240px !important;
    }
}
@media (max-width: 767px) {
    .block-container {
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 1 1 100% !important;
        min-width: 100% !important;
    }
    .ds-topbar, .ds-ticker-strip {
        padding: 0.8rem 0.9rem;
    }
}
.stSelectbox > div > div, .stMultiSelect > div > div {
    border-radius: 10px !important;
    border-color: var(--border-hairline) !important;
    background-color: var(--surface) !important;
}
.stButton > button {
    border-radius: 10px !important;
    border: 1px solid var(--border-hairline) !important;
    font-weight: 600 !important;
    font-size: 0.8rem !important;
}
.stAlert {
    border-radius: 12px !important;
    border: 1px solid var(--border-hairline) !important;
}
.ds-sidebar-box {
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 0.75rem 0.85rem;
    margin-top: 1rem;
    font-size: 0.78rem;
    line-height: 1.45;
}
</style>
"""


def apply_theme(title: str, subtitle: str, badge_text: str | None = None) -> None:
    """Inject design system CSS and clean topbar (brand header sits above sidebar nav via CSS)."""
    st.markdown(_CUSTOM_CSS, unsafe_allow_html=True)

    badge_html = (
        f'<span class="ds-pill"><span class="ds-pill-dot"></span>{html.escape(badge_text)}</span>'
        if badge_text
        else ""
    )
    st.markdown(
        f"""
        <div class="ds-topbar">
            <div>
                <h1 class="ds-topbar-title">{html.escape(title)}</h1>
                <p class="ds-topbar-sub">{html.escape(subtitle)}</p>
            </div>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_status(status_title: str, status_detail: str) -> None:
    """Render a clean system status card in the sidebar."""
    with st.sidebar:
        st.markdown(
            f"""
            <div class="ds-sidebar-box">
                <div style="font-weight: 600; color: #E9C46A; margin-bottom: 0.25rem;">● {html.escape(status_title)}</div>
                <div style="color: #D1FAE5; font-size: 0.74rem;">{html.escape(status_detail)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def style_plotly(fig, height: int | None = None):
    """Apply clean, grid-light styling harmonized with Forest/Emerald/Cream tokens."""
    layout_kwargs = dict(
        autosize=True,
        font=dict(family="Plus Jakarta Sans, sans-serif", color=TOKENS["slate_900"], size=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=12, r=12, t=48, b=16),
        title_font=dict(size=14, color=TOKENS["forest_900"], family="Plus Jakarta Sans, sans-serif"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(255,255,255,0)",
        ),
        hoverlabel=dict(bgcolor=TOKENS["forest_900"], font_color="#FFFFFF", font_size=12),
    )
    if height is not None:
        layout_kwargs["height"] = height
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(showgrid=False, linecolor=TOKENS["slate_300"], tickfont=dict(color=TOKENS["slate_600"]))
    fig.update_yaxes(
        showgrid=True,
        gridcolor="rgba(15, 23, 42, 0.06)",
        zeroline=False,
        tickfont=dict(color=TOKENS["slate_600"]),
    )
    return fig
