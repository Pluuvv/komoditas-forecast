"""Forecast page - monthly (reads B1 tables only)."""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table, get_forecast_log
from app._theme import (
    TOKENS,
    apply_theme,
    icon_svg,
    render_card_header,
    render_paginated_table,
    render_sidebar_status,
    style_plotly,
)

st.set_page_config(page_title="Stratum - Forecast", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="Forecast Komoditas (1-6 Bulan)",
    subtitle="Proyeksi harga bulanan komoditas strategis beserta rentang interval ketidakpastian.",
    badge_text="Horizon: 1-6 Bulan",
    show_header=False,
)

prices = get_monthly_table("commodity_prices_monthly")
fc = get_forecast_log("live")

if prices.empty:
    st.warning("Data harga bulanan belum tersedia. Jalankan `python pipeline/run_monthly.py`.")
    st.stop()

render_sidebar_status("Forecast Live", f"{fc['series_id'].nunique() if not fc.empty else 0} seri | {fc['model'].nunique() if not fc.empty else 0} model")
metrics = get_monthly_table("metrics_monthly")

hero_left, hero_right = st.columns([1.76, 1.04], gap="small")

with hero_left:
    with st.container(border=True):
        hero_html = (
            f'<div class="ds-home-hero-inner">'
            f'<div class="ds-home-hero-top">'
            f'<div style="flex:1 1 340px;min-width:0;">'
            f'<h1 class="ds-topbar-title" style="margin:0;font-size:clamp(1.1rem,1.1vw+0.42rem,1.35rem);">Forecast Komoditas (1–6 Bulan)</h1>'
            f'<p class="ds-topbar-sub" style="margin:0.3rem 0 0 0;">Proyeksi harga bulanan komoditas strategis beserta rentang interval ketidakpastian.</p>'
            f'</div>'
            f'<span class="ds-pill"><span class="ds-pill-dot"></span>Horizon: 1–6 Bulan</span>'
            f'</div>'
            f'</div>'
        )
        st.markdown(hero_html, unsafe_allow_html=True)
        c_sel1, c_sel2, c_sel3 = st.columns([1.3, 1.15, 1.15], vertical_alignment="bottom")
        with c_sel1:
            name = st.selectbox("Pilih komoditas", list(COMMODITIES_MONTHLY.keys()))
        meta = COMMODITIES_MONTHLY[name]
        sid = meta["series_id"]
        models = sorted(fc[fc["series_id"] == sid]["model"].unique().tolist()) if not fc.empty else []
        if not models:
            st.info("Belum ada forecast live untuk seri ini. Jalankan pipeline terlebih dahulu.")
            st.stop()
        with c_sel3:
            horizon = st.slider("Horizon (bulan)", 1, 6, 6)

        default_model = "Naive" if "Naive" in models else models[0]
        if metrics is not None and not metrics.empty:
            mm = metrics[(metrics["series_id"] == sid) & (metrics["horizon"] == horizon)]
            if not mm.empty and "mae_ratio_mean" in mm.columns:
                best = mm.sort_values("mae_ratio_mean").iloc[0]
                best_model = str(best["model"])
                if best_model in models:
                    default_model = best_model if float(best["mae_ratio_mean"]) < 1.0 else ("Naive" if "Naive" in models else best_model)
        with c_sel2:
            model = st.selectbox("Pilih model", models, index=models.index(default_model), key=f"model_{sid}_{horizon}")

hist = prices[prices["series_id"] == sid][["obs_date", "value"]].copy()
hist["obs_date"] = pd.to_datetime(hist["obs_date"])
hist = hist.sort_values("obs_date").tail(120)

fc_s = fc[(fc["series_id"] == sid) & (fc["model"] == model)].copy()
for c in ["data_vintage", "target_date", "run_date"]:
    if c in fc_s.columns:
        fc_s[c] = pd.to_datetime(fc_s[c], errors="coerce")
if fc_s.empty:
    st.warning("Tidak ada baris forecast untuk pilihan ini.")
    st.stop()

latest_vintage = fc_s["data_vintage"].max() if "data_vintage" in fc_s.columns else None
sub = fc_s.copy()
if pd.notna(latest_vintage):
    sub = sub[sub["data_vintage"] == latest_vintage]
sub = sub[sub["horizon"] <= horizon].sort_values("target_date")
sub = sub.drop_duplicates(subset=["target_date", "horizon"], keep="last")

if sub.empty:
    st.warning("Tidak ada baris forecast untuk pilihan ini.")
    st.stop()

last_price = float(hist["value"].iloc[-1]) if not hist.empty else None
last_target = sub.iloc[-1]
expected_change = ((float(last_target["yhat"]) - last_price) / last_price * 100.0) if last_price else None
method = str(last_target.get("interval_method", ""))

last_price_txt = f"{last_price:,.2f}" if last_price is not None else "-"
fc_val_txt = f"{float(last_target['yhat']):,.2f}"
exp_chg_txt = f"{expected_change:+.2f}%" if expected_change is not None else "-"
exp_color = "#166534" if (expected_change is not None and expected_change >= 0) else "#B91C1C"

with hero_right:
    kpi_html = (
        f'<div class="ds-kpi-grid-3">'
        f'<div class="ds-kpi-featured">'
        f'<div class="k-lbl"><span>Harga Terakhir · {html.escape(name)}</span><span class="ds-kpi-icon" style="background:rgba(255,255,255,0.16);color:#FFFFFF;">{icon_svg("layers", 14, "#FFFFFF")}</span></div>'
        f'<div><div class="k-val">{last_price_txt} <span style="font-size:0.85rem;font-weight:600;color:#C5D9D1;">{html.escape(meta["unit"])}</span></div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Forecast {int(last_target["horizon"])}M ({html.escape(model)})</span><span class="ds-kpi-icon" style="background:#F3FBEA;color:#0F5B2E;">{icon_svg("trending-up", 14, "#0F5B2E")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.45rem;">{fc_val_txt}</div><div class="k-sub">{html.escape(meta["unit"])}</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Perubahan Proyeksi</span><span class="ds-kpi-icon" style="background:#EEF2F6;color:#0D2922;">{icon_svg("activity", 14, "#0D2922")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.45rem;color:{exp_color};">{exp_chg_txt}</div><div class="k-sub">vs harga terakhir</div></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

fig = go.Figure()
fig.add_trace(go.Scatter(x=hist["obs_date"], y=hist["value"], mode="lines", name="Aktual", line=dict(color=TOKENS["primary_dark"], width=2.4)))
fig.add_trace(go.Scatter(x=sub["target_date"], y=sub["yhat"], mode="lines+markers", name=f"Forecast: {model}", line=dict(color=TOKENS["primary"], width=2.4, dash="dash"), marker=dict(size=6)))
if "lower" in sub.columns and "upper" in sub.columns:
    fig.add_trace(
        go.Scatter(
            x=pd.concat([sub["target_date"], sub["target_date"][::-1]]),
            y=pd.concat([sub["upper"], sub["lower"][::-1]]),
            fill="toself",
            fillcolor="rgba(180,240,75,0.18)",
            line=dict(color="rgba(255,255,255,0)"),
            name=f"Interval ({method or 'nominal'})",
            hoverinfo="skip",
        )
    )
fig.update_layout(xaxis_title=None, yaxis_title=f"Harga ({meta['unit']})", hovermode="x unified")
style_plotly(fig, height=450)
fig.update_layout(margin=dict(l=30, r=20, t=18, b=52))

with st.container(border=True):
    render_card_header(
        "Proyeksi Harga",
        f"Grafik Histori & Forecast · {name}",
        f"Proyeksi {horizon} bulan ke depan beserta pita interval ({method or 'nominal'}).",
        view_type="Tren Waktu",
        icon_name="trending-up",
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

if metrics is not None and not metrics.empty:
    m_latest = metrics[metrics["run_date"] == metrics["run_date"].max()].copy() if "run_date" in metrics.columns else metrics.copy()
    m_eval = m_latest[(m_latest["series_id"] == sid) & (m_latest["horizon"] == horizon)].copy()
    if not m_eval.empty:
        eval_cols = [c for c in ["model", "mae_ratio_mean", "win_rate_vs_naive", "coverage_95", "mae_mean", "n"] if c in m_eval.columns]
        render_paginated_table(
            m_eval[eval_cols].sort_values("mae_ratio_mean" if "mae_ratio_mean" in eval_cols else eval_cols[0]),
            key_prefix=f"fc_eval_{sid}_{horizon}",
            page_size=6,
            eyebrow="Evaluasi Model",
            title=f"Perbandingan Model · {name} (Horizon {horizon}M)",
            subtitle="Rasio MAE terhadap Naive, win-rate, dan coverage 95% pada evaluasi rolling-origin.",
            view_type="Audit Model",
            icon_name="check-circle",
        )

cols = ["model", "horizon", "target_date", "yhat", "lower", "upper", "data_vintage", "interval_method", "interval_level"]
show = sub[[c for c in cols if c in sub.columns]].copy()
for c in ["target_date", "data_vintage"]:
    if c in show.columns:
        show[c] = pd.to_datetime(show[c], errors="coerce").dt.date

render_paginated_table(
    show,
    key_prefix=f"fc_{sid}_{model}",
    page_size=6,
    eyebrow="Detail",
    title="Tabel Forecast",
    subtitle="Baris proyeksi bulanan untuk horizon terpilih.",
    view_type="Detail Data",
    icon_name="table",
)
