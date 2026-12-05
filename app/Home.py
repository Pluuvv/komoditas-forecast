"""
Home / Executive Overview for Dashboard Forecasting Harga Komoditas & Perdagangan ASEAN.
Summarizes key KPIs across all pages with direct navigation shortcuts.
"""

import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import COMMODITIES
from app._loader import get_asean_trade, get_table
from app._theme import CHART_PALETTE, apply_theme, render_sidebar_status, style_plotly

st.set_page_config(
    page_title="ASEAN Commodity — Executive Overview",
    page_icon="🌿",
    layout="wide",
)

prices_df = get_table("prices")
fx_df = get_table("fx_usdidr")
forecasts_df = get_table("forecasts")
metrics_df = get_table("metrics")
clf_df = get_table("clf_metrics")
asean_df = get_asean_trade()

latest_dt = str(prices_df["date"].max().date()) if not prices_df.empty else "—"
apply_theme(
    title="Executive Overview — Komoditas Global & Perdagangan ASEAN",
    subtitle="Ringkasan harga terkini, tren multi-komoditas, performa model CRISP-DM, dan perdagangan mineral ASEAN.",
    badge_text=f"Update Terakhir: {latest_dt}",
)

if prices_df.empty:
    st.warning("Data cache belum tersedia. Jalankan `python pipeline/run_daily.py` terlebih dahulu.")
    st.stop()

min_dt = prices_df["date"].min().date()
max_dt = prices_df["date"].max().date()
render_sidebar_status(
    "Pipeline Siap",
    f"{len(prices_df):,} baris harga ({min_dt} s.d. {max_dt}) • 5 Komoditas • 10 Negara ASEAN",
)

# ==================== ROW 1: 5 COMMODITY KPI CARDS ====================
st.markdown("#### Harga Penutupan Terkini")
kpi_cols = st.columns(len(COMMODITIES))
for idx, (name, meta) in enumerate(COMMODITIES.items()):
    sub = prices_df[prices_df["commodity"] == name].sort_values("date")
    if len(sub) >= 2:
        last_val = float(sub["close"].iloc[-1])
        prev_val = float(sub["close"].iloc[-2])
        pct = ((last_val - prev_val) / prev_val) * 100.0
    elif len(sub) == 1:
        last_val, pct = float(sub["close"].iloc[-1]), 0.0
    else:
        last_val, pct = 0.0, 0.0

    pct_cls = "ds-up" if pct >= 0 else "ds-down"
    arrow = "▲" if pct >= 0 else "▼"
    kpi_cols[idx].markdown(
        f"""
        <div class="ds-panel" style="margin-bottom:0.4rem;">
            <div class="ds-panel-hdr" style="margin-bottom:0.35rem;">
                <span>{html.escape(name)}</span>
                <span>{html.escape(meta['ticker'])}</span>
            </div>
            <div class="ds-stat-val" style="font-size:1.25rem;">{last_val:,.2f}</div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-top:0.3rem;">
                <span class="ds-watch-sub">{html.escape(meta['unit'])}</span>
                <span class="{pct_cls}">{arrow} {pct:+.2f}%</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ==================== ROW 2: COMPACT MULTI-COMMODITY TREND ====================
hdr_l, hdr_r = st.columns([2, 1.2])
hdr_l.markdown("#### Tren Harga Relatif Multi-Komoditas (Indeks Base = 100)")
tf = hdr_r.radio("Rentang", ["3M", "6M", "1Y", "3Y", "ALL"], index=2, horizontal=True, label_visibility="collapsed")

tf_offsets = {
    "3M": pd.DateOffset(months=3),
    "6M": pd.DateOffset(months=6),
    "1Y": pd.DateOffset(years=1),
    "3Y": pd.DateOffset(years=3),
}
cutoff = pd.Timestamp(min_dt) if tf == "ALL" else max(pd.Timestamp(min_dt), pd.Timestamp(max_dt) - tf_offsets[tf])

filtered = prices_df[prices_df["date"] >= cutoff].copy()
filtered["indexed_price"] = filtered.groupby("commodity")["close"].transform(lambda s: (s / s.iloc[0]) * 100.0)

fig = px.line(
    filtered,
    x="date",
    y="indexed_price",
    color="commodity",
    color_discrete_sequence=CHART_PALETTE,
    labels={"date": "Tanggal", "indexed_price": "Indeks (Base = 100)", "commodity": "Komoditas"},
)
fig.update_layout(hovermode="x unified", legend_title_text="Komoditas", xaxis_title=None)
style_plotly(fig, height=340)
st.plotly_chart(fig, width="stretch")

# ==================== ROW 3: 4 SUMMARY & SHORTCUT CARDS ====================
st.markdown("#### Ringkasan Modul & Akses Cepat")

# Prepare concise metrics for each subpage
fc_headline, fc_sub = "14 Hari", "Proyeksi 6 model + interval 95%"
if not forecasts_df.empty and not metrics_df.empty:
    gold_best = metrics_df[metrics_df["commodity"] == "Gold"].sort_values("RMSE")
    if not gold_best.empty:
        gm = str(gold_best.iloc[0]["model"])
        gfc = forecasts_df[(forecasts_df["commodity"] == "Gold") & (forecasts_df["model"] == gm)].sort_values("date")
        if not gfc.empty:
            fc_headline = f"${float(gfc['yhat'].iloc[-1]):,.1f}"
            fc_sub = f"Target 14H Gold ({gm}) • 5 komoditas tersedia"

mc_headline, mc_sub = "—", "5-Fold Chronological Rolling CV"
if not metrics_df.empty:
    agg_fc = metrics_df.groupby("model", as_index=False)[["MASE", "MAPE"]].mean().sort_values("MASE")
    mc_headline = str(agg_fc.iloc[0]["model"])
    mc_sub = f"MASE terendah {agg_fc.iloc[0]['MASE']:.3f} • MAPE {agg_fc.iloc[0]['MAPE']:.2f}%"

clf_headline, clf_sub = "—", "Split 80/20 kronologis (Naik vs Turun)"
if not clf_df.empty:
    top_clf = clf_df.sort_values("f1", ascending=False).iloc[0]
    clf_headline = f"{float(top_clf['accuracy']) * 100:.1f}%"
    clf_sub = f"Top: {top_clf['model']} ({top_clf['commodity']}, F1 {float(top_clf['f1']):.2f})"

as_headline, as_sub = "2008–2023", "Perdagangan mineral & batu bara"
if not asean_df.empty:
    tot_tr = asean_df["total_trade_usd_thousand"].sum() / 1e9
    top_rep = asean_df.groupby("reporter_name")["total_trade_usd_thousand"].sum().idxmax()
    as_headline = f"${tot_tr:,.2f}T"
    as_sub = f"Total dagang 10 negara ASEAN • Terbesar: {top_rep}"

cards = [
    ("Forecast 14 Hari", "Proyeksi", fc_headline, fc_sub, "pages/1_Forecast.py", "Buka Halaman Forecast →"),
    ("Model Comparison", "Rolling CV", mc_headline, mc_sub, "pages/2_Model_Comparison.py", "Buka Perbandingan Model →"),
    ("Direction Classifier", "Klasifikasi", clf_headline, clf_sub, "pages/3_Direction_Classifier.py", "Buka Direction Classifier →"),
    ("ASEAN Trade", "WITS / OWID", as_headline, as_sub, "pages/4_ASEANstats.py", "Buka Eksplorasi ASEAN →"),
]

c_cols = st.columns(4, gap="medium")
for col, (title, badge, val, desc, target, link_lbl) in zip(c_cols, cards):
    with col:
        st.markdown(
            f"""
            <div class="ds-hero-dark" style="margin-bottom:0.45rem;">
                <div class="ds-hero-top">
                    <span class="ds-hero-eyebrow">{html.escape(title)}</span>
                    <span class="ds-hero-badge">{html.escape(badge)}</span>
                </div>
                <div class="ds-hero-main">{html.escape(val)}</div>
                <div class="ds-hero-sub" style="margin-bottom:0;">{html.escape(desc)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link(target, label=link_lbl, use_container_width=True)
