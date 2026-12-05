"""Page 2: Forecasting Model Comparison (Rolling Time-Series CV) + Best Models Summary."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plotly.express as px
import streamlit as st

from src.config import COMMODITIES
from app._loader import get_table
from app._theme import CHART_PALETTE, apply_theme, render_sidebar_status, style_plotly

st.set_page_config(page_title="Perbandingan Model Forecasting", page_icon="🌿", layout="wide")
apply_theme(
    title="Perbandingan Model Forecasting (Rolling Cross-Validation)",
    subtitle="Evaluasi urut waktu (strictly chronological expanding-window CV, 5 fold × 14 hari perdagangan) & ringkasan model terbaik.",
    badge_text="5-Fold Chronological CV",
)

metrics_df = get_table("metrics")
clf_df = get_table("clf_metrics")

if metrics_df.empty:
    st.warning("Data metrik evaluasi belum tersedia. Jalankan `python pipeline/run_daily.py`.")
    st.stop()

render_sidebar_status("Evaluasi CV Siap", f"{metrics_df['model'].nunique()} model • MAE, RMSE, MAPE, MASE")

commodity = st.selectbox("Pilih Komoditas", list(COMMODITIES.keys()))
sub = metrics_df[metrics_df["commodity"] == commodity].sort_values("RMSE").reset_index(drop=True)

st.markdown(f"#### Tabel Metrik Evaluasi — {commodity}")
st.dataframe(sub[["model", "MAE", "RMSE", "MAPE", "MASE"]], width="stretch", hide_index=True)

c1, c2 = st.columns(2, gap="medium")
with c1:
    fig_rmse = px.bar(
        sub, x="model", y="RMSE", color="model", text_auto=".3f",
        color_discrete_sequence=CHART_PALETTE, title="RMSE (Lebih Kecil Lebih Baik)",
    )
    fig_rmse.update_layout(showlegend=False)
    style_plotly(fig_rmse, height=380)
    st.plotly_chart(fig_rmse, width="stretch")

with c2:
    fig_mase = px.bar(
        sub, x="model", y="MASE", color="model", text_auto=".3f",
        color_discrete_sequence=CHART_PALETTE, title="MASE (Relatif Terhadap Baseline Naive)",
    )
    fig_mase.update_layout(showlegend=False)
    style_plotly(fig_mase, height=380)
    st.plotly_chart(fig_mase, width="stretch")

st.markdown("#### Ringkasan Model Terbaik per Komoditas")
col_a, col_b = st.columns(2, gap="medium")
with col_a:
    st.markdown("**Model Forecasting Terbaik (RMSE Terendah)**")
    best_fc = metrics_df.sort_values("RMSE").groupby("commodity", as_index=False).first()
    st.dataframe(best_fc[["commodity", "model", "MAE", "RMSE", "MAPE", "MASE"]], width="stretch", hide_index=True)

with col_b:
    st.markdown("**Direction Classifier Terbaik (F1 Tertinggi)**")
    if not clf_df.empty:
        best_clf = clf_df.sort_values("f1", ascending=False).groupby("commodity", as_index=False).first()
        st.dataframe(best_clf[["commodity", "model", "accuracy", "precision", "recall", "f1"]], width="stretch", hide_index=True)
    else:
        st.info("Data metrik klasifikasi belum tersedia.")

st.markdown("#### Ringkasan Lintas Semua Komoditas (Rata-rata MAPE % & MASE)")
agg = metrics_df.groupby("model", as_index=False)[["MAPE", "MASE"]].mean().sort_values("MASE")
st.dataframe(agg, width="stretch", hide_index=True)

st.info(
    "**Catatan Ilmiah (Efisiensi Pasar):** Pada data harga finansial/komoditas harian, model sederhana seperti **Naive** "
    "atau **SARIMA** sering kali menyamai atau mengungguli model tree/boosting yang lebih kompleks (hipotesis *random walk* / "
    "*Efficient Market Hypothesis*). Ini adalah temuan valid dalam Data Science, bukan kegagalan pemodelan."
)
