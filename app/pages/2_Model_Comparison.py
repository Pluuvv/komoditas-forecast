"""Page 2: Forecasting Model Comparison (Rolling Time-Series CV)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plotly.express as px
import streamlit as st

from src.config import COMMODITIES
from src.db import load_table

st.set_page_config(page_title="Perbandingan Model Forecasting", page_icon="📊", layout="wide")
st.title("📊 Perbandingan Model Forecasting (Rolling Cross-Validation)")
st.caption("Evaluasi urut waktu (strictly chronological expanding-window CV, 5 fold × 14 hari perdagangan).")

metrics_df = load_table("metrics")
if metrics_df.empty:
    st.warning("Data metrik evaluasi belum tersedia. Jalankan `python pipeline/run_daily.py`.")
    st.stop()

commodity = st.selectbox("Pilih Komoditas", list(COMMODITIES.keys()))
sub = metrics_df[metrics_df["commodity"] == commodity].sort_values("RMSE").reset_index(drop=True)

st.subheader(f"Tabel Metrik Evaluasi — {commodity}")
st.dataframe(sub[["model", "MAE", "RMSE", "MAPE", "MASE"]], use_container_width=True, hide_index=True)

c1, c2 = st.columns(2)
with c1:
    fig_rmse = px.bar(sub, x="model", y="RMSE", color="model", text_auto=".3f", title="RMSE (Lebih Kecil Lebih Baik)")
    fig_rmse.update_layout(showlegend=False)
    st.plotly_chart(fig_rmse, use_container_width=True)

with c2:
    fig_mase = px.bar(sub, x="model", y="MASE", color="model", text_auto=".3f", title="MASE (Relatif Terhadap Baseline Naive)")
    fig_mase.update_layout(showlegend=False)
    st.plotly_chart(fig_mase, use_container_width=True)

st.subheader("Ringkasan Lintas Semua Komoditas (Rata-rata MAPE % & MASE)")
agg = metrics_df.groupby("model", as_index=False)[["MAPE", "MASE"]].mean().sort_values("MASE")
st.dataframe(agg, use_container_width=True, hide_index=True)

st.info(
    "**Catatan Ilmiah (Efisiensi Pasar):** Pada data harga finansial/komoditas harian, model sederhana seperti **Naive** "
    "atau **SARIMA** sering kali menyamai atau mengungguli model tree/boosting yang lebih kompleks (hipotesis *random walk* / "
    "*Efficient Market Hypothesis*). Ini adalah temuan valid dalam Data Science, bukan kegagalan pemodelan."
)
