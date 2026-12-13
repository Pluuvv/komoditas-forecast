"""Accuracy page - monthly (reads B1/B2 tables only)."""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table, get_forecast_log
from app._theme import (
    CHART_PALETTE,
    apply_theme,
    icon_svg,
    render_card_header,
    render_paginated_table,
    render_sidebar_status,
    style_plotly,
)

st.set_page_config(page_title="Stratum - Akurasi Model", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="Akurasi Model (vs Naive)",
    subtitle="Perbandingan performa model bulanan dari hasil evaluasi rolling-origin lintas horizon.",
    badge_text="Evaluasi Bulanan",
    show_header=False,
)

metrics = get_monthly_table("metrics_monthly")
if not metrics.empty and "run_date" in metrics.columns:
    metrics = metrics[metrics["run_date"] == metrics["run_date"].max()].copy()
fc_live = get_forecast_log("live")
fc_back = get_forecast_log("backtest")
prices = get_monthly_table("commodity_prices_monthly")

render_sidebar_status("Akurasi", f"metrics_monthly: {len(metrics)} baris | backtest: {len(fc_back)} baris")
name_map = {v["series_id"]: k for k, v in COMMODITIES_MONTHLY.items()}

if metrics.empty:
    st.warning("Tabel `metrics_monthly` belum tersedia di cache ini. Jalankan `python pipeline/run_b2_monthly_eval.py`.")
    st.stop()

m = metrics.copy()
if "series_id" in m.columns:
    m["commodity"] = m["series_id"].map(name_map).fillna(m["series_id"])

m_non_naive = m[m["model"] != "Naive"].copy()
best_h1 = m_non_naive[m_non_naive["horizon"] == 1].groupby("model")["mae_ratio_mean"].mean().sort_values() if not m_non_naive.empty else pd.Series(dtype=float)
best_h3 = m_non_naive[m_non_naive["horizon"] == 3].groupby("model")["mae_ratio_mean"].mean().sort_values() if not m_non_naive.empty else pd.Series(dtype=float)
avg_cov = float(m["coverage_95"].mean() * 100.0) if "coverage_95" in m.columns else 0.0

hero_left, hero_right = st.columns([1.76, 1.04], gap="small")

with hero_left:
    with st.container(border=True):
        hero_html = (
            f'<div class="ds-home-hero-inner">'
            f'<div class="ds-home-hero-top">'
            f'<div style="flex:1 1 340px;min-width:0;">'
            f'<h1 class="ds-topbar-title" style="margin:0;font-size:clamp(1.1rem,1.1vw+0.42rem,1.35rem);">Akurasi Model (vs Naive)</h1>'
            f'<p class="ds-topbar-sub" style="margin:0.3rem 0 0 0;">Perbandingan performa model bulanan dari hasil evaluasi rolling-origin lintas horizon.</p>'
            f'</div>'
            f'<span class="ds-pill"><span class="ds-pill-dot"></span>Evaluasi Bulanan</span>'
            f'</div>'
            f'</div>'
        )
        st.markdown(hero_html, unsafe_allow_html=True)
        hsel = st.multiselect(
            "Filter Horizon (bulan)",
            sorted(m["horizon"].unique().tolist()) if "horizon" in m.columns else [1, 3, 6],
            default=[1, 3, 6],
        )

with hero_right:
    b1_name = str(best_h1.index[0]) if not best_h1.empty else "Naive"
    b1_sub = f"Rasio MAE {best_h1.iloc[0]:.3f}" if not best_h1.empty else "Baseline"
    b3_name = str(best_h3.index[0]) if not best_h3.empty else "Naive"
    b3_sub = f"Rasio MAE {best_h3.iloc[0]:.3f}" if not best_h3.empty else "Baseline"
    kpi_html = (
        f'<div class="ds-kpi-grid-3">'
        f'<div class="ds-kpi-featured">'
        f'<div class="k-lbl"><span>Coverage OOS Rata-rata</span><span class="ds-kpi-icon" style="background:rgba(255,255,255,0.16);color:#FFFFFF;">{icon_svg("check-circle", 14, "#FFFFFF")}</span></div>'
        f'<div><div class="k-val">{avg_cov:.1f}% <span style="font-size:0.8rem;font-weight:600;color:#B4F04B;">target nominal 95%</span></div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Terbaik Horizon 1M</span><span class="ds-kpi-icon" style="background:#F3FBEA;color:#0F5B2E;">{icon_svg("trending-up", 14, "#0F5B2E")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.4rem;">{html.escape(b1_name)}</div><div class="k-sub">{html.escape(b1_sub)}</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Terbaik Horizon 3M</span><span class="ds-kpi-icon" style="background:#EEF2F6;color:#0D2922;">{icon_svg("layers", 14, "#0D2922")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.4rem;">{html.escape(b3_name)}</div><div class="k-sub">{html.escape(b3_sub)}</div></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

mf = m[m["horizon"].isin(hsel)] if hsel and "horizon" in m.columns else m

if "mae_ratio_mean" in mf.columns and not mf.empty:
    with st.container(border=True):
        render_card_header(
            "Perbandingan Visual",
            "Heatmap & Grafik Rasio MAE vs Naive",
            "Hijau (< 1.0) menandakan error lebih rendah dari baseline Naive.",
            view_type="Heatmap & Grafik",
            icon_name="grid",
        )
        col_hm, col_bar = st.columns([1.15, 1.35], gap="small")
        with col_hm:
            piv = mf.pivot_table(index="commodity", columns="model", values="mae_ratio_mean", aggfunc="mean").round(3)
            fig_hm = px.imshow(
                piv,
                text_auto=".3f",
                aspect="auto",
                color_continuous_scale=[[0.0, "#0F5B2E"], [0.45, "#B4F04B"], [0.65, "#FDE68A"], [1.0, "#DC2626"]],
                zmin=0.75,
                zmax=1.50,
                title="Matriks Rasio MAE (Rata-rata Horizon Terpilih)",
                labels=dict(x="Model", y="Komoditas", color="Rasio"),
            )
            style_plotly(fig_hm, height=390)
            st.plotly_chart(fig_hm, use_container_width=True, config={"displayModeBar": False})
        with col_bar:
            fig = px.bar(
                mf.sort_values(["commodity", "horizon", "mae_ratio_mean"]),
                x="model",
                y="mae_ratio_mean",
                color="commodity",
                barmode="group",
                facet_col="horizon" if mf["horizon"].nunique() > 1 else None,
                color_discrete_sequence=CHART_PALETTE,
                title="Rasio MAE / Naive per Horizon (< 1 lebih baik)",
            )
            fig.add_hline(y=1.0, line_dash="dash", line_color="#111111")
            style_plotly(fig, height=390)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

show_cols = [c for c in ["commodity", "model", "horizon", "mae_ratio_mean", "mae_ratio_std", "win_rate_vs_naive", "coverage_95", "n", "mae_mean"] if c in mf.columns]
render_paginated_table(
    mf[show_cols].sort_values([c for c in ["commodity", "horizon", "mae_ratio_mean"] if c in show_cols]),
    key_prefix="acc_metrics",
    page_size=10,
    eyebrow="Detail Data",
    title="Tabel Metrik Evaluasi",
    subtitle="Rasio MAE, standar deviasi, win-rate, dan coverage aktual per komoditas dan horizon.",
    view_type="Detail Data",
    icon_name="table",
)

if not fc_live.empty and not prices.empty:
    live = fc_live.copy()
    live["target_date"] = pd.to_datetime(live["target_date"])
    pr = prices[["series_id", "obs_date", "value"]].copy()
    pr["obs_date"] = pd.to_datetime(pr["obs_date"])
    merged = live.merge(pr, left_on=["series_id", "target_date"], right_on=["series_id", "obs_date"], how="left")
    merged["commodity"] = merged["series_id"].map(name_map).fillna(merged["series_id"])
    realized = merged.dropna(subset=["value"]).copy()
    if not realized.empty:
        realized["abs_error"] = (realized["yhat"] - realized["value"]).abs()
        realized["pct_error"] = ((realized["yhat"] - realized["value"]).abs() / realized["value"].abs()) * 100
        render_paginated_table(
            realized[["commodity", "model", "horizon", "target_date", "yhat", "value", "abs_error", "pct_error"]].sort_values("target_date", ascending=False),
            key_prefix="acc_live",
            page_size=10,
            eyebrow="Live",
            title="Track Record Live",
            subtitle="Perbandingan proyeksi aktif yang bulan targetnya telah memiliki realisasi aktual.",
            view_type="Detail Data",
            icon_name="table",
        )

if not fc_back.empty:
    b = fc_back.copy()
    b["commodity"] = b["series_id"].map(name_map).fillna(b["series_id"])
    render_paginated_table(
        b,
        key_prefix="acc_backtest",
        page_size=10,
        eyebrow="Historical",
        title="Backtest (Historis)",
        subtitle="Riwayat pengujian historis rolling-origin lintas seri dan model.",
        view_type="Detail Data",
        icon_name="table",
    )
