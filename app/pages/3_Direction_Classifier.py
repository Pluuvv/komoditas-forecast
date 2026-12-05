"""Page 3: Direction Classifier (Up vs Down) + Confusion Matrix + Feature Importance."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import COMMODITIES
from app._loader import get_table
from app._theme import TOKENS, apply_theme, render_sidebar_status, style_plotly

st.set_page_config(page_title="Direction Classifier", page_icon="🌿", layout="wide")
apply_theme(
    title="Klasifikasi Arah Harga Besok (Naik vs Turun)",
    subtitle="Target biner: 1 = Harga besok naik, 0 = Harga besok turun/tetap. Split 80/20 strictly chronological (tanpa acak).",
    badge_text="Split 80/20 Kronologis",
)

clf_df = get_table("clf_metrics")
fi_df = get_table("feature_importance")

if clf_df.empty:
    st.warning("Data metrik klasifikasi belum tersedia. Jalankan `python pipeline/run_daily.py`.")
    st.stop()

render_sidebar_status("Classifier Siap", f"{clf_df['model'].nunique()} model klasifikasi • RF Feature Importance")

commodity = st.selectbox("Pilih Komoditas", list(COMMODITIES.keys()))
sub = clf_df[clf_df["commodity"] == commodity].sort_values("f1", ascending=False).reset_index(drop=True)

st.markdown(f"#### Perbandingan 5 Model Klasifikasi — {commodity}")
display_cols = [c for c in ["model", "accuracy", "precision", "recall", "f1", "roc_auc", "train_accuracy"] if c in sub.columns]
st.dataframe(sub[display_cols], width="stretch", hide_index=True)

col1, col2 = st.columns(2, gap="medium")

with col1:
    chosen_model = st.selectbox("Lihat Confusion Matrix untuk Model:", sub["model"].tolist())
    row = sub[sub["model"] == chosen_model].iloc[0]
    cm = np.array(json.loads(row["confusion_matrix"]))

    fig_cm = go.Figure(data=go.Heatmap(
        z=cm,
        x=["Pred: Turun (0)", "Pred: Naik (1)"],
        y=["Aktual: Turun (0)", "Aktual: Naik (1)"],
        text=cm,
        texttemplate="%{text}",
        colorscale=[[0, TOKENS["cream_100"]], [0.5, TOKENS["emerald_600"]], [1, TOKENS["forest_900"]]],
    ))
    fig_cm.update_layout(title=f"Confusion Matrix — {chosen_model} ({commodity})")
    style_plotly(fig_cm, height=380)
    st.plotly_chart(fig_cm, width="stretch")

with col2:
    st.markdown("#### Top 12 Feature Importance (Random Forest)")
    if not fi_df.empty:
        fi_sub = fi_df[fi_df["commodity"] == commodity].head(12).sort_values("importance")
        fig_fi = px.bar(
            fi_sub, x="importance", y="feature", orientation="h",
            color_discrete_sequence=[TOKENS["emerald_600"]],
        )
        style_plotly(fig_fi, height=380)
        st.plotly_chart(fig_fi, width="stretch")
