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
}

html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    color: var(--stratum-text);
}

.stApp {
    background:
        radial-gradient(900px 420px at 8% -5%, rgba(180, 240, 75, 0.28), transparent 60%),
        radial-gradient(700px 360px at 92% 0%, rgba(15, 91, 46, 0.10), transparent 60%),
        radial-gradient(500px 260px at 50% 100%, rgba(253, 230, 138, 0.18), transparent 65%),
        linear-gradient(180deg, #F4F6F3 0%, #ECEFEA 45%, #E8EBE7 100%) !important;
}

.block-container {
    padding-top: 1rem !important;
    padding-bottom: 2rem !important;
    max-width: 1400px;
}

[data-testid="stColumn"], .ds-panel, .ds-ticker-strip, .ds-hero-dark {
    min-width: 0;
    box-sizing: border-box;
}

/* Vertical rhythm (avoid over-tight global spacing that breaks chart/markdown layout) */
[data-testid="stVerticalBlock"] { gap: 0.9rem; }
[data-testid="stElementContainer"] { margin-bottom: 0; }
div[data-testid="stPlotlyChart"] { margin-top: 0.1rem; margin-bottom: 0.2rem; }
div[data-testid="stMetric"] { padding: 0.1rem 0; }

/* Prevent Streamlit columns from visually overlapping on narrow widths */
@media (max-width: 1100px) {
  [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 0.75rem !important; }
  [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    flex: 1 1 calc(50% - 0.75rem) !important;
    min-width: 280px !important;
  }
}
@media (max-width: 700px) {
  [data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    flex: 1 1 100% !important;
    min-width: 100% !important;
  }
}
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

/* Hide Streamlit chrome */
footer, #MainMenu, [data-testid="stAppDeployButton"], [data-testid="stToolbar"] { display: none !important; }
header[data-testid="stHeader"] {
    background: transparent !important;
    height: 0rem !important;
    min-height: 0rem !important;
    z-index: 0 !important;
}
[data-testid="stDecoration"] { display: none !important; }
[data-testid="stExpandSidebarButton"], [data-testid="collapsedControl"] { display: none !important; }

/* Sidebar disembunyikan (status dipindah ke halaman) */
section[data-testid="stSidebar"] { display: none !important; }
[data-testid="stSidebarCollapsedControl"] { display: none !important; }

/* Top Bar */
.ds-topbar {
    background: rgba(255, 255, 255, 0.72);
    border: 1px solid rgba(255,255,255,0.82);
    border-radius: 14px;
    padding: 0.8rem 1.15rem;
    margin: 0 0 0.75rem 0;
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.06), inset 0 1px 0 rgba(255,255,255,0.9);
    backdrop-filter: blur(18px) saturate(125%);
    -webkit-backdrop-filter: blur(18px) saturate(125%);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
    position: relative;
    z-index: 5;
}
.ds-brand { display:flex; align-items:center; gap:0.85rem; }
.ds-logo-mark {
    height: 44px; width: auto; min-width: 44px;
    background: transparent;
    display:flex; align-items:center; justify-content:flex-start;
    overflow: visible;
    flex: 0 0 auto;
}
.ds-logo-mark img { height: 40px; width: auto; max-width: 240px; object-fit: contain; display:block; }
.ds-logo-mark.logo-square img { width: 44px; height: 44px; }
.ds-logo-mark span { color:#0F5B2E; font-weight:800; font-size:1rem; line-height:1; }
.ds-brand-name { display:none; }
.ds-topbar-title {
    margin: 0;
    font-size: clamp(1.05rem, 1.2vw + 0.55rem, 1.35rem);
    font-weight: 700;
    color: var(--stratum-text);
    letter-spacing: -0.02em;
}
.ds-topbar-sub {
    margin: 0.28rem 0 0 0;
    font-size: 0.9rem;
    color: #5F6B76;
    font-weight: 500;
}
.ds-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.42rem 0.9rem;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 600;
    background: #F3FBEA;
    color: #1F6A37;
    border: 1px solid rgba(132, 204, 22, 0.35);
    white-space: nowrap;
}
.ds-pill-dot { width: 8px; height: 8px; border-radius: 50%; background: #84CC16; box-shadow: 0 0 0 3px rgba(132,204,22,0.12); }

/* Nav pills (st.page_link) */
.nav-pills {
    margin: 0 0 1rem 0;
    padding: 0.2rem 0 0.2rem 0;
    position: relative;
    z-index: 4;
    background: transparent;
}
.nav-pills [data-testid="stHorizontalBlock"] { gap: 0.75rem !important; align-items: stretch; }
.nav-pills [data-testid="stPageLink"] a {
    background: rgba(255,255,255,0.58) !important;
    border: 1px solid rgba(255,255,255,0.75) !important;
    border-radius: 10px !important;
    padding: 0.55rem 0.85rem !important;
    box-shadow: 0 2px 8px rgba(15,23,42,0.03) !important;
    color: #5F6B76 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    text-align: center;
    justify-content: center;
    min-height: 42px;
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
}
.nav-pills [data-testid="stPageLink"] a p { color: inherit !important; font-weight: 600 !important; }
.nav-pills [data-testid="stPageLink"] a:hover {
    border-color: rgba(15,91,46,0.20) !important;
    background: rgba(255,255,255,0.82) !important;
    color: #1A1A1A !important;
    transform: translateY(-1px);
}
.nav-pills [data-testid="stPageLink"] a[aria-current="page"] {
    background: linear-gradient(180deg, #C7EE63 0%, #B6E44F 100%) !important;
    border-color: #A6D447 !important;
    color: #1A1A1A !important;
    box-shadow: 0 8px 18px rgba(132,204,22,0.18) !important;
}

/* Panels / cards */
.ds-panel {
    background: rgba(255,255,255,0.68);
    border: 1px solid rgba(255,255,255,0.78);
    border-radius: 18px;
    padding: 0.95rem 1rem;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.05);
    margin-bottom: 0.75rem;
    backdrop-filter: blur(14px) saturate(115%);
    -webkit-backdrop-filter: blur(14px) saturate(115%);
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
    background: linear-gradient(135deg, rgba(255,255,255,0.72) 0%, rgba(243,251,234,0.72) 45%, rgba(255,247,230,0.58) 100%);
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
    background: linear-gradient(155deg, #0F5B2E 0%, #164D2A 100%);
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

/* Native Streamlit components */
[data-testid="stMetric"] {
    background: rgba(255,255,255,0.58);
    border: 1px solid rgba(255,255,255,0.72);
    border-radius: 20px;
    padding: 0.85rem 1rem;
    box-shadow: var(--shadow-card);
    backdrop-filter: blur(14px) saturate(115%);
    -webkit-backdrop-filter: blur(14px) saturate(115%);
}
[data-testid="stDataFrame"], .stPlotlyChart {
    background: rgba(255,255,255,0.58);
    border: 1px solid rgba(255,255,255,0.72);
    border-radius: 20px;
    padding: 0.45rem;
    box-shadow: var(--shadow-card);
    max-width: 100%;
    overflow-x: auto;
    backdrop-filter: blur(14px) saturate(115%);
    -webkit-backdrop-filter: blur(14px) saturate(115%);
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

@media (max-width: 900px) {
    .ds-topbar { padding: 0.8rem 0.9rem; }
    .block-container { padding-left: 0.8rem !important; padding-right: 0.8rem !important; }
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
        ]]

    # Entrypoint is a file inside pages/ (direct run). Sibling pages are relative.
    # Home may not be linkable as ../Home.py in all Streamlit versions; try both.
    return [[
        ("../Home.py", "Home"),
        ("1_Forecast.py", "Forecast"),
        ("2_Model_Comparison.py", "Akurasi Model"),
        ("3_Direction_Classifier.py", "Risiko & Regime"),
        ("4_ASEANstats.py", "ASEAN & Komoditas"),
    ], [
        ("Home.py", "Home"),
        ("pages/1_Forecast.py", "Forecast"),
        ("pages/2_Model_Comparison.py", "Akurasi Model"),
        ("pages/3_Direction_Classifier.py", "Risiko & Regime"),
        ("pages/4_ASEANstats.py", "ASEAN & Komoditas"),
    ]]


def render_nav() -> None:
    """Horizontal top navigation (pill) using st.page_link."""
    st.markdown('<div class="nav-pills">', unsafe_allow_html=True)
    cols = st.columns(5)
    candidates = _nav_pages()
    # pick first candidate set where the first link works
    pages = candidates[0]
    for cand in candidates:
        try:
            # dry-run check by resolving against current main script dir is not exposed;
            # so attempt render with fallback per-link.
            pages = cand
            break
        except Exception:
            continue
    for col, (path, label) in zip(cols, pages):
        with col:
            try:
                st.page_link(path, label=label)
            except Exception:
                # fallback: try alternate form
                alt = path.replace("pages/", "") if path.startswith("pages/") else f"pages/{path}" if path.endswith('.py') and '/' not in path and path != 'Home.py' else path
                if alt == path and path == "Home.py":
                    alt = "../Home.py"
                elif alt == path and path == "../Home.py":
                    alt = "Home.py"
                try:
                    st.page_link(alt, label=label)
                except Exception:
                    st.markdown(f"<div style='padding:0.72rem 1rem;border:1px solid rgba(17,17,17,0.12);border-radius:12px;background:rgba(255,255,255,0.58);color:#6B7280;font-weight:600;text-align:center'>{html.escape(label)}</div>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


def apply_theme(title: str, subtitle: str, badge_text: str | None = None) -> None:
    """Inject Stratum design system CSS, topbar, and horizontal nav."""
    st.markdown(_CUSTOM_CSS, unsafe_allow_html=True)

    badge_html = (
        f'<span class="ds-pill"><span class="ds-pill-dot"></span>{html.escape(badge_text)}</span>'
        if badge_text
        else ""
    )
    logo_src = _logo_data_uri()
    wide_exists = (ROOT_DIR / "Stratum Data Layers Logo.png").exists()
    mark_class = "ds-logo-mark" + ("" if wide_exists else " logo-square")
    logo_inner = (
        f'<img src="{logo_src}" alt="Stratum logo" />' if logo_src else '<span style="font-weight:800;color:#0F5B2E;font-size:1.2rem;">STRATUM</span>'
    )
    st.markdown(
        f"""
        <div class="ds-topbar">
            <div class="ds-brand">
                <div class="{mark_class}">{logo_inner}</div>
            </div>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
    render_nav()


def render_sidebar_status(status_title: str, status_detail: str) -> None:
    """Compatibility no-op: sidebar is hidden in Stratum layout."""
    return

def style_plotly(fig, height: int | None = None):
    """Apply clean, warm/glass-friendly styling harmonized with Stratum tokens."""
    layout_kwargs = dict(
        autosize=True,
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#243B2F", size=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.0)",
        margin=dict(l=16, r=16, t=44, b=18),
        title_font=dict(size=14, color=TOKENS["primary_dark"], family="Plus Jakarta Sans, sans-serif"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(255,255,255,0)",
            font=dict(size=11, color="#52606D"),
        ),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#163A2A", font_color="#F8FAF7", font_size=12, bordercolor="#163A2A"),
    )
    if height is not None:
        layout_kwargs["height"] = height
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        showgrid=False,
        linecolor="rgba(17,17,17,0.10)",
        tickfont=dict(color="#64748B"),
        title_font=dict(color="#64748B"),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor="rgba(15, 91, 46, 0.08)",
        zeroline=False,
        tickfont=dict(color="#64748B"),
        title_font=dict(color="#64748B"),
    )
    # soften lines for a cleaner look
    fig.update_traces(line=dict(width=2.4), selector=dict(mode="lines"))
    return fig
