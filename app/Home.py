"""
Home / Overview page for Dashboard Forecasting Harga Komoditas.
Reads strictly from precomputed local cache or Neon Postgres (never trains heavy models).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import COMMODITIES
from src.db import load_table

st.set_page_config(
    page_title="Commodity Forecast & ASEAN Trade Dashboard",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Dashboard Forecasting Harga Komoditas & Perdagangan ASEAN")
st.caption("Pipeline terpadu: yfinance + Kurs USD/IDR + Rolling Time-Series CV + Direction Classifier + ASEAN Trade (WITS/UN Comtrade)")

prices_df = load_table("prices")
metrics_df = load_table("metrics")
clf_df = load_table("clf_metrics")

if prices_df.empty:
    st.warning("Data cache belum tersedia. Jalankan `python pipeline/run_daily.py` terlebih dahulu.")
    st.stop()

# Top KPI cards for each commodity
st.subheader("Harga Penutupan Terkini")
cols = st.columns(len(COMMODITIES))
for idx, (name, meta) in enumerate(COMMODITIES.items()):
    sub = prices_df[prices_df["commodity"] == name].sort_values("date")
    if len(sub) >= 2:
        last_val = float(sub["close"].iloc[-1])
        prev_val = float(sub["close"].iloc[-2])
        pct = ((last_val - prev_val) / prev_val) * 100.0
        cols[idx].metric(
            label=f"{name} ({meta['unit']})",
            value=f"{last_val:,.2f}",
            delta=f"{pct:+.2f}%",
        )

st.divider()

# Normalized multi-commodity trend (Base = 100)
st.subheader("Perbandingan Tren Harga Relatif (Indeks = 100 pada Awal Rentang)")
min_dt = prices_df["date"].min().date()
max_dt = prices_df["date"].max().date()
start_filter = st.slider(
    "Pilih Tanggal Awal Grafik",
    min_value=min_dt,
    max_value=max_dt,
    value=max(min_dt, (pd.Timestamp(max_dt) - pd.DateOffset(years=3)).date()),
)

filtered = prices_df[prices_df["date"] >= pd.Timestamp(start_filter)].copy()
filtered["indexed_price"] = filtered.groupby("commodity")["close"].transform(lambda s: (s / s.iloc[0]) * 100.0)

fig = px.line(
    filtered,
    x="date",
    y="indexed_price",
    color="commodity",
    labels={"date": "Tanggal", "indexed_price": "Indeks Harga (Base = 100)", "commodity": "Komoditas"},
    height=420,
)
fig.update_layout(hovermode="x unified", legend_title_text="Komoditas")
st.plotly_chart(fig, use_container_width=True)

# Summary table: Best Forecasting Model & Best Direction Classifier per commodity
col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Model Forecasting Terbaik (RMSE Terendah)")
    if not metrics_df.empty:
        best_fc = metrics_df.sort_values("RMSE").groupby("commodity", as_index=False).first()
        st.dataframe(best_fc[["commodity", "model", "MAE", "RMSE", "MAPE", "MASE"]], use_container_width=True, hide_index=True)

with col_b:
    st.subheader("Direction Classifier Terbaik (F1 Tertinggi)")
    if not clf_df.empty:
        best_clf = clf_df.sort_values("f1", ascending=False).groupby("commodity", as_index=False).first()
        st.dataframe(best_clf[["commodity", "model", "accuracy", "precision", "recall", "f1"]], use_container_width=True, hide_index=True)

st.info(
    f"Total observasi harga harian tersimpan: **{len(prices_df):,} baris** "
    f"({min_dt} s.d. {max_dt}). Gunakan menu sidebar di kiri untuk membuka halaman Forecast, "
    f"Perbandingan Model, Direction Classifier, dan Perdagangan Komoditas ASEAN."
)
