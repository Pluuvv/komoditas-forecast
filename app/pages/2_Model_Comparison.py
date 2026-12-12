"""Accuracy page - monthly (reads B1/B2 tables only)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table, get_forecast_log
from app._theme import CHART_PALETTE, apply_theme, render_paginated_table, render_section_header, render_sidebar_status, style_plotly

st.set_page_config(page_title="Stratum - Akurasi Model", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="Akurasi Model (vs Naive)",
    subtitle="Perbandingan performa model bulanan dari hasil evaluasi rolling-origin lintas horizon.",
    badge_text="Evaluasi Bulanan",
)

metrics = get_monthly_table("metrics_monthly")
if not metrics.empty and "run_date" in metrics.columns:
    metrics = metrics[metrics["run_date"] == metrics["run_date"].max()].copy()
fc_live = get_forecast_log("live")
fc_back = get_forecast_log("backtest")
prices = get_monthly_table("commodity_prices_monthly")
fresh = get_monthly_table("data_freshness")

render_sidebar_status("Akurasi", f"metrics_monthly: {len(metrics)} baris | backtest: {len(fc_back)} baris")

name_map = {v['series_id']: k for k,v in COMMODITIES_MONTHLY.items()}

render_section_header(
    "Ringkasan Evaluasi",
    "Performa Model Lintas Komoditas",
    "Rasio MAE < 1 berarti model mengalahkan baseline Naive pada evaluasi rolling-origin.",
    view_type="KPI Utama",
    icon_name="layers",
)
if metrics.empty:
    st.warning("Tabel `metrics_monthly` belum tersedia di cache ini. Jalankan `python pipeline/run_b2_monthly_eval.py` setelah B1 siap.")
else:
    m = metrics.copy()
    if 'series_id' in m.columns:
        m['commodity'] = m['series_id'].map(name_map).fillna(m['series_id'])

    # Tier 1: Top Executive KPI Strip (FanRuan Hierarchy)
    m_non_naive = m[m["model"] != "Naive"].copy()
    best_h1 = m_non_naive[m_non_naive["horizon"] == 1].groupby("model")["mae_ratio_mean"].mean().sort_values() if not m_non_naive.empty else pd.Series(dtype=float)
    best_h3 = m_non_naive[m_non_naive["horizon"] == 3].groupby("model")["mae_ratio_mean"].mean().sort_values() if not m_non_naive.empty else pd.Series(dtype=float)
    avg_cov = float(m["coverage_95"].mean() * 100.0) if "coverage_95" in m.columns else 0.0
    t1, t2, t3 = st.columns(3, gap="medium")
    t1.metric("Terbaik Horizon 1M", str(best_h1.index[0]) if not best_h1.empty else "Naive", f"Rasio MAE {best_h1.iloc[0]:.3f}" if not best_h1.empty else None)
    t2.metric("Terbaik Horizon 3M", str(best_h3.index[0]) if not best_h3.empty else "Naive", f"Rasio MAE {best_h3.iloc[0]:.3f}" if not best_h3.empty else None)
    t3.metric("Coverage OOS Rata-rata", f"{avg_cov:.1f}%", "Target nominal: 95%")

    # Tier 2: Heatmap + Bar Comparison (FanRuan recommends Heatmap for multi-category executive scan)
    render_section_header(
        "Perbandingan Visual",
        "Heatmap & Grafik Rasio MAE vs Naive",
        "Hijau (< 1.0) menandakan error lebih rendah dari baseline Naive.",
        view_type="Heatmap & Grafik",
        icon_name="grid",
    )
    with st.container(border=True):
        hsel = st.multiselect("Filter Horizon (bulan)", sorted(m['horizon'].unique().tolist()) if 'horizon' in m.columns else [1,3,6], default=[1,3,6])
    mf = m[m['horizon'].isin(hsel)] if hsel and 'horizon' in m.columns else m

    if "mae_ratio_mean" in mf.columns and not mf.empty:
        col_hm, col_bar = st.columns([1.15, 1.35], gap="large")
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
            style_plotly(fig_hm, height=400)
            st.plotly_chart(fig_hm, use_container_width=True, config={"displayModeBar": False})
        with col_bar:
            fig = px.bar(
                mf.sort_values(["commodity","horizon","mae_ratio_mean"]),
                x="model",
                y="mae_ratio_mean",
                color="commodity",
                barmode="group",
                facet_col="horizon" if mf['horizon'].nunique()>1 else None,
                color_discrete_sequence=CHART_PALETTE,
                title="Rasio MAE / Naive per Horizon (< 1 = lebih baik dari Naive)",
            )
            fig.add_hline(y=1.0, line_dash="dash", line_color="#111111")
            style_plotly(fig, height=400)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # Tier 3: Structured Paginated Detail Table
    render_section_header(
        "Detail Data",
        "Tabel Metrik Evaluasi",
        "Rasio MAE, standar deviasi, win-rate, dan coverage aktual per komoditas dan horizon.",
        view_type="Detail Data",
        icon_name="table",
    )
    show_cols = [c for c in ["commodity","model","horizon","mae_ratio_mean","mae_ratio_std","win_rate_vs_naive","coverage_95","n","mae_mean"] if c in mf.columns]
    render_paginated_table(
        mf[show_cols].sort_values([c for c in ['commodity','horizon','mae_ratio_mean'] if c in show_cols]),
        key_prefix="acc_metrics",
        page_size=10,
    )

if not fc_live.empty and not prices.empty:
    live = fc_live.copy()
    live["target_date"] = pd.to_datetime(live["target_date"])
    pr = prices[["series_id","obs_date","value"]].copy()
    pr["obs_date"] = pd.to_datetime(pr["obs_date"])
    merged = live.merge(pr, left_on=["series_id","target_date"], right_on=["series_id","obs_date"], how="left")
    merged['commodity'] = merged['series_id'].map(name_map).fillna(merged['series_id'])
    realized = merged.dropna(subset=["value"]).copy()
    if not realized.empty:
        render_section_header(
            "Live",
            "Track Record Live",
            "Perbandingan proyeksi aktif yang bulan targetnya telah memiliki realisasi aktual.",
            view_type="Detail Data",
            icon_name="table",
        )
        realized["abs_error"] = (realized["yhat"] - realized["value"]).abs()
        realized["pct_error"] = ((realized["yhat"] - realized["value"]).abs() / realized["value"].abs()) * 100
        render_paginated_table(
            realized[["commodity","model","horizon","target_date","yhat","value","abs_error","pct_error"]].sort_values("target_date", ascending=False),
            key_prefix="acc_live",
            page_size=10,
        )

render_section_header(
    "Historical",
    "Backtest (Historis)",
    "Riwayat pengujian historis rolling-origin lintas seri dan model.",
    view_type="Detail Data",
    icon_name="table",
)
if fc_back.empty:
    st.info("Belum ada baris `kind=backtest` di `forecast_log` pada cache ini. Jalankan `python pipeline/run_b2_monthly_eval.py`.")
else:
    b = fc_back.copy()
    b['commodity'] = b['series_id'].map(name_map).fillna(b['series_id'])
    render_paginated_table(b, key_prefix="acc_backtest", page_size=10)
