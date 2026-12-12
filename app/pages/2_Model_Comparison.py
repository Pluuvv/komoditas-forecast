"""Accuracy page - monthly (reads B1/B2 tables only)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table, get_forecast_log
from app._theme import CHART_PALETTE, apply_theme, render_paginated_table, render_sidebar_status, style_plotly

st.set_page_config(page_title="Stratum - Akurasi Model", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="Akurasi Model (vs Naive)",
    subtitle="Perbandingan performa model bulanan dari hasil evaluasi rolling-origin (B2). Tanpa training di halaman ini.",
    badge_text="Evaluasi Bulanan",
)

metrics = get_monthly_table("metrics_monthly")
fc_live = get_forecast_log("live")
fc_back = get_forecast_log("backtest")
prices = get_monthly_table("commodity_prices_monthly")
fresh = get_monthly_table("data_freshness")

render_sidebar_status("Akurasi", f"metrics_monthly: {len(metrics)} baris | backtest: {len(fc_back)} baris")
if not fresh.empty:
    with st.container(border=True):
        st.caption("Umur data per seri: " + ", ".join([f"{r.commodity} ({int(r.age_days)} hari)" for r in fresh.itertuples()]))

name_map = {v['series_id']: k for k,v in COMMODITIES_MONTHLY.items()}

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Evaluation</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Tabel Rasio MAE vs Naive (B2)</div><div style="font-size:0.76rem;color:#64748B;margin-top:0.15rem;">Bandingkan performa model terhadap baseline Naive per komoditas dan horizon.</div></div>', unsafe_allow_html=True)
if metrics.empty:
    st.warning("Tabel `metrics_monthly` belum tersedia di cache ini. Jalankan `python pipeline/run_b2_monthly_eval.py` setelah B1 siap.")
else:
    m = metrics.copy()
    if 'series_id' in m.columns:
        m['commodity'] = m['series_id'].map(name_map).fillna(m['series_id'])
    # show horizon filter
    hsel = st.multiselect("Horizon (bulan)", sorted(m['horizon'].unique().tolist()) if 'horizon' in m.columns else [1,3,6], default=[1,3,6])
    mf = m[m['horizon'].isin(hsel)] if hsel and 'horizon' in m.columns else m
    show_cols = [c for c in ["commodity","model","horizon","mae_ratio_mean","mae_ratio_std","win_rate_vs_naive","coverage_95","n","mae_mean"] if c in mf.columns]
    render_paginated_table(
        mf[show_cols].sort_values([c for c in ['commodity','horizon','mae_ratio_mean'] if c in show_cols]),
        key_prefix="acc_metrics",
        page_size=10,
    )
    st.caption("Interpretasi: rasio MAE < 1 berarti lebih baik dari Naive. Win-rate = proporsi origin di mana model lebih baik dari Naive. Coverage 95% = proporsi aktual y masuk interval (nominal 95%; bila jauh dari 95% berarti interval belum terkalibrasi).")
    if "mae_ratio_mean" in mf.columns:
        fig = px.bar(mf.sort_values(["commodity","horizon","mae_ratio_mean"]), x="model", y="mae_ratio_mean", color="commodity",
                     barmode="group", facet_col="horizon" if mf['horizon'].nunique()>1 else None,
                     color_discrete_sequence=CHART_PALETTE,
                     title="Rasio MAE / Naive (lebih kecil lebih baik; < 1 = lebih baik dari Naive)")
        fig.add_hline(y=1.0, line_dash="dash", line_color="#111111")
        style_plotly(fig, height=380)
        st.plotly_chart(fig, use_container_width=True)

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Live</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Track Record Live</div></div>', unsafe_allow_html=True)
st.caption("Track record live = forecast kind=live yang tanggal targetnya sudah punya realisasi. Digabung dengan harga aktual saat dibaca (bukan ditulis ke log).")
if fc_live.empty or prices.empty:
    st.info("Belum ada data live/price untuk menghitung track record.")
else:
    live = fc_live.copy()
    live["target_date"] = pd.to_datetime(live["target_date"])
    pr = prices[["series_id","obs_date","value"]].copy()
    pr["obs_date"] = pd.to_datetime(pr["obs_date"])
    merged = live.merge(pr, left_on=["series_id","target_date"], right_on=["series_id","obs_date"], how="left")
    merged['commodity'] = merged['series_id'].map(name_map).fillna(merged['series_id'])
    realized = merged.dropna(subset=["value"]).copy()
    if realized.empty:
        st.info("Belum ada realisasi untuk forecast live (target bulan masih di depan). Ini normal; track record akan terisi setelah bulan target lewat dan data harga aktual masuk.")
    else:
        realized["abs_error"] = (realized["yhat"] - realized["value"]).abs()
        realized["pct_error"] = ((realized["yhat"] - realized["value"]).abs() / realized["value"].abs()) * 100
        render_paginated_table(
            realized[["commodity","model","horizon","target_date","yhat","value","abs_error","pct_error"]].sort_values("target_date", ascending=False),
            key_prefix="acc_live",
            page_size=10,
        )

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Historical</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Backtest (Historis)</div></div>', unsafe_allow_html=True)
st.caption("Label jelas: ini hasil backtest/CV historis (kind=backtest), bukan track record live.")
if fc_back.empty:
    st.info("Belum ada baris `kind=backtest` di `forecast_log` pada cache ini. Jalankan `python pipeline/run_b2_monthly_eval.py`.")
else:
    b = fc_back.copy()
    b['commodity'] = b['series_id'].map(name_map).fillna(b['series_id'])
    render_paginated_table(b, key_prefix="acc_backtest", page_size=10)
