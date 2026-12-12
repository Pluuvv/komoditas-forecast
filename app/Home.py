"""
Home / Executive Overview - Stratum.
Reads monthly B1 tables (no model training).
"""
import html, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table, get_forecast_log
from app._theme import CHART_PALETTE, apply_theme, icon_svg, style_plotly
from src.monthly_analytics import pct_change_n, latest_regime

st.set_page_config(page_title="Stratum - Executive Overview", page_icon="S", layout="wide", initial_sidebar_state="auto")

# Muat freshness dulu (kecil) agar CSS/theme tampil cepat, lalu data utama.
fresh = get_monthly_table("data_freshness")
latest_dt = "-"
if not fresh.empty and "last_obs_date" in fresh.columns:
    latest_dt = str(pd.to_datetime(fresh["last_obs_date"]).max().date())

apply_theme(
    title="Executive Overview Pasar Komoditas",
    subtitle="Ringkasan harga bulanan 6 komoditas strategis dan konteks USD/IDR.",
    badge_text=f"Data terakhir: {latest_dt}",
    show_header=False,
)

prices = get_monthly_table("commodity_prices_monthly")
fx = get_monthly_table("fx_usdidr_monthly")
fc_log = get_forecast_log("live")
metrics = get_monthly_table("metrics_monthly")
if not metrics.empty and "run_date" in metrics.columns:
    metrics = metrics[metrics["run_date"] == metrics["run_date"].max()].copy()
regime_m = get_monthly_table("regime_metrics")
if not regime_m.empty and "run_date" in regime_m.columns:
    regime_m = regime_m[regime_m["run_date"] == regime_m["run_date"].max()].copy()
# ASEAN detail dimuat di halaman ASEAN agar Home tetap ringan

if prices.empty:
    st.warning("Data bulanan belum tersedia. Jalankan `python pipeline/run_monthly.py` terlebih dahulu.")
    st.stop()

prices["obs_date"] = pd.to_datetime(prices["obs_date"])
if not fx.empty:
    fx["obs_date"] = pd.to_datetime(fx["obs_date"])
if not fresh.empty:
    fresh["last_obs_date"] = pd.to_datetime(fresh["last_obs_date"])

n_series = prices["series_id"].nunique() if "series_id" in prices.columns else 0
min_dt = prices["obs_date"].min().date()
max_dt = prices["obs_date"].max().date()
status_detail = f"{len(prices):,} baris harga | {n_series} seri | {min_dt} s.d. {max_dt}"

latest_fx = "-"
if not fx.empty:
    fx_sorted = fx.dropna(subset=["fx_mean"]).sort_values("obs_date")
    if not fx_sorted.empty:
        latest_fx = f"{float(fx_sorted.iloc[-1]['fx_mean']):,.0f}"
n_live = fc_log["series_id"].nunique() if not fc_log.empty and "series_id" in fc_log.columns else 0
n_met_rows = len(metrics) if not metrics.empty else 0

# Top Row: Merged Header+Filter Card (Left) & 2x2 KPI Grid (Right) — identical column split with bottom row
hero_left, hero_right = st.columns([1.76, 1.04], gap="small", vertical_alignment="top")

with hero_left:
    with st.container(border=True):
        hero_header_html = (
            f'<div class="ds-home-hero-inner">'
            f'<div class="ds-home-hero-top">'
            f'<div style="flex:1 1 360px;min-width:0;">'
            f'<h1 class="ds-topbar-title" style="margin:0;font-size:clamp(1.1rem,1.1vw+0.42rem,1.35rem);">Executive Overview Pasar Komoditas</h1>'
            f'<p class="ds-topbar-sub" style="margin:0.3rem 0 0 0;">Ringkasan harga bulanan 6 komoditas strategis dan konteks USD/IDR.</p>'
            f'</div>'
            f'<span class="ds-pill"><span class="ds-pill-dot"></span>Data terakhir: {html.escape(str(latest_dt))}</span>'
            f'</div>'
            f'</div>'
        )
        st.markdown(hero_header_html, unsafe_allow_html=True)
        ctrl1, ctrl2 = st.columns([0.72, 1.48], vertical_alignment="center")
        with ctrl1:
            currency = st.radio("Mata uang", ["USD", "IDR"], horizontal=True)
        with ctrl2:
            tf = st.radio("Rentang indeks", ["1Y", "3Y", "5Y", "10Y", "ALL"], index=2, horizontal=True)

with hero_right:
    kpi_grid_html = (
        f'<div class="ds-kpi-grid-2x2">'
        f'<div class="ds-kpi-featured">'
        f'<div class="k-lbl"><span>Komoditas Aktif</span><span class="ds-kpi-icon" style="background:rgba(255,255,255,0.16);color:#FFFFFF;">{icon_svg("layers", 14, "#FFFFFF")}</span></div>'
        f'<div><div class="k-val">{n_series} Seri</div><div class="k-sub">Update: {html.escape(str(latest_dt))}</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Forecast Live</span><span class="ds-kpi-icon" style="background:#F3FBEA;color:#0F5B2E;">{icon_svg("trending-up", 14, "#0F5B2E")}</span></div>'
        f'<div><div class="k-val">{len(fc_log) if not fc_log.empty else 0}</div><div class="k-sub">{n_live} seri proyeksi 1–6M</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Evaluasi Model</span><span class="ds-kpi-icon" style="background:#EEF2F6;color:#0D2922;">{icon_svg("check-circle", 14, "#0D2922")}</span></div>'
        f'<div><div class="k-val">{n_met_rows}</div><div class="k-sub">Metrik rolling-origin</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Kurs USD/IDR</span><span class="ds-kpi-icon" style="background:#F3FBEA;color:#4D7C2F;">{icon_svg("globe", 14, "#4D7C2F")}</span></div>'
        f'<div><div class="k-val">{html.escape(latest_fx)}</div><div class="k-sub">IDR per 1 USD</div></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(kpi_grid_html, unsafe_allow_html=True)

df = prices.copy()
if currency == "IDR":
    if fx.empty:
        currency = "USD"
        df["display_value"] = df["value"]
    else:
        df = df.merge(fx[["obs_date", "fx_mean"]], on="obs_date", how="left")
        df["display_value"] = df["value"] * df["fx_mean"]
else:
    df["display_value"] = df["value"]

def _fmt_pct(v):
    if v is None:
        return '<span class="ds-watch-sub">-</span>'
    cls = "ds-up" if v >= 0 else "ds-down"
    svg = icon_svg("arrow-up-right", 12, "#166534") if v >= 0 else icon_svg("arrow-down-right", 12, "#B91C1C")
    return f'<span class="{cls}">{svg} {v:+.2f}%</span>'


_delta = "\u0394"
commodities = list(COMMODITIES_MONTHLY.keys())

col_chart, col_list = st.columns([1.76, 1.04], gap="small")

with col_chart:
    with st.container(border=True):
        chart_hdr_html = (
            f'<div class="ds-chart-card-hdr">'
            f'<div>'
            f'<div class="ds-section-eyebrow">Trend Index</div>'
            f'<div class="ds-section-title">Indeks Harga Relatif (Basis 100)</div>'
            f'<div class="ds-section-sub">Pergerakan relatif antar komoditas pada rentang waktu yang sama dengan titik awal indeks bernilai 100.</div>'
            f'</div>'
            f'<span class="ds-layer-badge">{icon_svg("trending-up", 13, "#12382E")}<span>Tren Waktu</span></span>'
            f'</div>'
        )
        st.markdown(chart_hdr_html, unsafe_allow_html=True)
        tf_offsets = {"1Y": pd.DateOffset(years=1), "3Y": pd.DateOffset(years=3), "5Y": pd.DateOffset(years=5), "10Y": pd.DateOffset(years=10)}
        max_dt = df["obs_date"].max()
        cutoff = df["obs_date"].min() if tf == "ALL" else max(df["obs_date"].min(), max_dt - tf_offsets[tf])
        filtered = df[df["obs_date"] >= cutoff].copy()
        if currency == "IDR":
            filtered = filtered.dropna(subset=["display_value"])
        if filtered.empty:
            st.info("Tidak ada data untuk rentang/filter ini.")
        else:
            filtered = filtered.sort_values(["commodity", "obs_date"])
            filtered["indexed"] = filtered.groupby("commodity")["display_value"].transform(lambda s: (s / s.iloc[0]) * 100.0)
            fig = px.line(
                filtered,
                x="obs_date",
                y="indexed",
                color="commodity",
                color_discrete_sequence=CHART_PALETTE,
                labels={"obs_date": "Tanggal", "indexed": "Indeks Basis 100", "commodity": "Komoditas"},
            )
            fig.update_traces(mode="lines", line=dict(width=2.6), hovertemplate="%{fullData.name}<br>%{x|%b %Y}: %{y:.2f}<extra></extra>")
            fig.update_yaxes(ticksuffix="")
            style_plotly(fig, height=442)
            fig.update_layout(showlegend=False, yaxis_title=None, xaxis_title=None, margin=dict(l=28, r=18, t=10, b=18))
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            legend_items = []
            for tr in fig.data:
                tr_color = getattr(getattr(tr, "line", None), "color", "#0F5B2E") or "#0F5B2E"
                tr_name = html.escape(str(getattr(tr, "name", "")))
                legend_items.append(
                    f'<div class="ds-legend-item">'
                    f'<span class="ds-legend-swatch" style="background:{html.escape(str(tr_color))};"></span>'
                    f'<span class="ds-legend-lbl">{tr_name}</span>'
                    f'</div>'
                )
            st.markdown(
                f'<div class="ds-legend-wrap"><div class="ds-legend-3x2">{"".join(legend_items)}</div></div>',
                unsafe_allow_html=True,
            )

with col_list:
    watch_cards_html = []
    for name in commodities:
        meta = COMMODITIES_MONTHLY[name]
        sub = df[df["commodity"] == name].sort_values("obs_date")
        if sub.empty:
            watch_cards_html.append(f'<div class="ds-panel"><div class="ds-panel-hdr"><span>{html.escape(name)}</span></div><div class="ds-watch-sub">Data tidak tersedia</div></div>')
            continue
        valid = sub.dropna(subset=["display_value"])
        if valid.empty:
            watch_cards_html.append(f'<div class="ds-panel"><div class="ds-panel-hdr"><span>{html.escape(name)}</span></div><div class="ds-watch-sub">Tidak ada nilai tampil (cek kurs USD/IDR).</div></div>')
            continue
        last = valid.iloc[-1]
        last_val = float(last["display_value"])
        pct1 = pct_change_n(sub["display_value"], 1)
        pct3 = pct_change_n(sub["display_value"], 3)
        reg = latest_regime(sub[["obs_date", "value"]].rename(columns={"obs_date": "obs_date", "value": "value"}), value_col="value")
        regime = reg.get("regime") or "N/A"
        age = "-"
        fr = fresh[fresh["series_id"] == meta["series_id"]] if not fresh.empty else pd.DataFrame()
        if not fr.empty:
            age = f"{int(fr['age_days'].iloc[0])} hari"
        unit = "IDR" if currency == "IDR" else meta["unit"]
        badge_bg = "#F3FBEA" if regime == "Rendah" else ("#FEF2F2" if regime == "Tinggi" else "#F3F4F6")
        badge_bd = "rgba(132,204,22,0.35)" if regime == "Rendah" else ("rgba(239,68,68,0.25)" if regime == "Tinggi" else "rgba(17,17,17,0.08)")
        val_txt = f"{last_val:,.2f}"
        card_html = (
            f'<div class="ds-panel">'
            f'<div style="display:flex;justify-content:space-between;gap:0.5rem;align-items:center;">'
            f'<div><div style="font-size:0.9rem;font-weight:700;color:#12382E;line-height:1.15;">{html.escape(name)}</div>'
            f'<div style="font-size:0.68rem;color:#64748B;margin-top:0.1rem;">{html.escape(meta["basket"])} · {html.escape(age)}</div></div>'
            f'<div style="text-align:right;"><div style="font-size:1.06rem;font-weight:800;color:#12382E;font-variant-numeric:tabular-nums;line-height:1.15;">{val_txt} '
            f'<span style="font-size:0.67rem;font-weight:600;color:#64748B;">{html.escape(unit)}</span></div></div></div>'
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;padding-top:0.4rem;border-top:1px solid rgba(15,23,42,0.06);">'
            f'<div style="display:flex;gap:0.75rem;font-size:0.73rem;">'
            f'<span><b style="color:#64748B;">{_delta}1M:</b> {_fmt_pct(pct1)}</span>'
            f'<span><b style="color:#64748B;">{_delta}3M:</b> {_fmt_pct(pct3)}</span></div>'
            f'<span style="font-size:0.66rem;font-weight:600;padding:0.14rem 0.5rem;border-radius:999px;background:{badge_bg};border:1px solid {badge_bd};color:#374151;white-space:nowrap;">Regime: {html.escape(str(regime))}</span>'
            f'</div></div>'
        )
        watch_cards_html.append(card_html)
    st.markdown(
        f'<div class="ds-watch-grid-6">{"".join(watch_cards_html)}</div>',
        unsafe_allow_html=True,
    )
