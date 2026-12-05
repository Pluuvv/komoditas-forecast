"""Page 1: Commodity Price Forecast with 95% Confidence Interval."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import COMMODITIES
from app._loader import get_table
from app._theme import CHART_PALETTE, TOKENS, apply_theme, render_sidebar_status, style_plotly

st.set_page_config(page_title="Forecast Harga Komoditas", page_icon="🌿", layout="wide")
apply_theme(
    title="Forecast Harga Komoditas (14 Hari Perdagangan)",
    subtitle="Proyeksi harga ke depan dengan interval kepercayaan 95% berbasis data historis dan kurs USD/IDR.",
    badge_text="Horizon: 14 Hari",
)

prices_df = get_table("prices")
forecasts_df = get_table("forecasts")

if prices_df.empty or forecasts_df.empty:
    st.warning("Data forecast belum tersedia. Jalankan `python pipeline/run_daily.py`.")
    st.stop()

render_sidebar_status("Data Forecast Aktif", f"{forecasts_df['commodity'].nunique()} komoditas • 6 model")

col1, col2, col3 = st.columns([2, 2, 1])
commodity = col1.selectbox("Pilih Komoditas", list(COMMODITIES.keys()))
avail_models = sorted(forecasts_df[forecasts_df["commodity"] == commodity]["model"].unique())
selected_models = col2.multiselect("Pilih Model Forecast", avail_models, default=avail_models[:3])
lookback_days = col3.selectbox("Histori Tampil", [60, 120, 250, 500], index=1)

hist = prices_df[prices_df["commodity"] == commodity].sort_values("date").tail(lookback_days)
fc_sub = forecasts_df[(forecasts_df["commodity"] == commodity) & (forecasts_df["model"].isin(selected_models))].sort_values("date")

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=hist["date"],
    y=hist["close"],
    mode="lines",
    name="Aktual (Histori)",
    line=dict(color=TOKENS["forest_900"], width=2.4),
))

for idx, m in enumerate(selected_models):
    m_df = fc_sub[fc_sub["model"] == m]
    if m_df.empty:
        continue
    color = CHART_PALETTE[(idx + 1) % len(CHART_PALETTE)]
    fig.add_trace(go.Scatter(
        x=m_df["date"],
        y=m_df["yhat"],
        mode="lines+markers",
        name=f"Forecast: {m}",
        line=dict(color=color, width=2.2, dash="dash"),
        marker=dict(size=5),
    ))
    if len(selected_models) == 1:
        fig.add_trace(go.Scatter(
            x=pd.concat([m_df["date"], m_df["date"][::-1]]),
            y=pd.concat([m_df["upper"], m_df["lower"][::-1]]),
            fill="toself",
            fillcolor="rgba(13, 148, 136, 0.14)",
            line=dict(color="rgba(255,255,255,0)"),
            name=f"95% PI ({m})",
            showlegend=True,
        ))

unit = COMMODITIES[commodity]["unit"]
fig.update_layout(
    title=f"{commodity} ({unit}) — Histori {lookback_days} Hari & Forecast 14 Hari ke Depan",
    xaxis_title="Tanggal",
    yaxis_title=f"Harga ({unit})",
    hovermode="x unified",
)
style_plotly(fig, height=460)
st.plotly_chart(fig, width="stretch")
st.caption("Tip: Pilih 1 model untuk menampilkan pita interval kepercayaan 95% (lower–upper).")

st.markdown("#### Tabel Nilai Prediksi")
st.dataframe(fc_sub[["model", "date", "yhat", "lower", "upper"]], width="stretch", hide_index=True)
