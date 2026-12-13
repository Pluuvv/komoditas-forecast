"""Risk & Regime page - monthly, reads B1/B2 tables only (no training)."""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table
from app._theme import (
    TOKENS,
    apply_theme,
    icon_svg,
    render_card_header,
    render_paginated_table,
    render_sidebar_status,
    style_plotly,
)
from src.monthly_analytics import latest_regime, drawdown_pct, rolling_volatility, regime_from_expanding_median

st.set_page_config(page_title="Stratum - Risiko & Regime", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="Risiko & Regime Volatilitas",
    subtitle="Regime volatilitas bulanan, volatilitas rolling, drawdown, dan konteks harga IDR.",
    badge_text="Risk Monitor",
    show_header=False,
)

prices = get_monthly_table("commodity_prices_monthly")
fx = get_monthly_table("fx_usdidr_monthly")
regime_metrics = get_monthly_table("regime_metrics")
if not regime_metrics.empty and "run_date" in regime_metrics.columns:
    regime_metrics = regime_metrics[regime_metrics["run_date"] == regime_metrics["run_date"].max()].copy()
regime_coefs = get_monthly_table("regime_lr_coefs")
if not regime_coefs.empty and "run_date" in regime_coefs.columns:
    regime_coefs = regime_coefs[regime_coefs["run_date"] == regime_coefs["run_date"].max()].copy()
regime_prob = get_monthly_table("regime_prob")
if not regime_prob.empty and "run_date" in regime_prob.columns:
    regime_prob = regime_prob[regime_prob["run_date"] == regime_prob["run_date"].max()].copy()

if prices.empty:
    st.warning("Data harga bulanan belum tersedia. Jalankan `python pipeline/run_monthly.py`.")
    st.stop()

render_sidebar_status("Risiko", f"{prices['series_id'].nunique()} seri | data bulanan")

hero_left, hero_right = st.columns([1.76, 1.04], gap="small")

with hero_left:
    with st.container(border=True):
        hero_html = (
            f'<div class="ds-home-hero-inner">'
            f'<div class="ds-home-hero-top">'
            f'<div style="flex:1 1 340px;min-width:0;">'
            f'<h1 class="ds-topbar-title" style="margin:0;font-size:clamp(1.1rem,1.1vw+0.42rem,1.35rem);">Risiko & Regime Volatilitas</h1>'
            f'<p class="ds-topbar-sub" style="margin:0.3rem 0 0 0;">Regime volatilitas bulanan, volatilitas rolling, drawdown, dan konteks harga IDR.</p>'
            f'</div>'
            f'<span class="ds-pill"><span class="ds-pill-dot"></span>Risk Monitor</span>'
            f'</div>'
            f'</div>'
        )
        st.markdown(hero_html, unsafe_allow_html=True)
        name = st.selectbox("Pilih komoditas", list(COMMODITIES_MONTHLY.keys()))

meta = COMMODITIES_MONTHLY[name]
sid = meta["series_id"]

sub = prices[prices["series_id"] == sid][["obs_date", "value"]].copy()
sub["obs_date"] = pd.to_datetime(sub["obs_date"])
sub = sub.sort_values("obs_date").reset_index(drop=True)
sub["log_ret"] = np.log(sub["value"] / sub["value"].shift(1))
sub["vol_6m"] = rolling_volatility(sub["log_ret"], 6)
sub["drawdown_pct"] = drawdown_pct(sub["value"])
sub["regime"] = regime_from_expanding_median(sub["log_ret"], window=6, min_history=60)
reg = latest_regime(sub[["obs_date", "value"]], value_col="value")
current_regime = reg.get("regime") or "N/A"
current_vol = reg.get("vol_6m")
current_dd = reg.get("drawdown_pct")
last_price = float(sub["value"].iloc[-1])

vol_txt = f"{current_vol:.4f}" if current_vol is not None else "-"
dd_txt = f"{current_dd:+.2f}%" if current_dd is not None else "-"

prob_row = regime_prob[regime_prob["series_id"] == sid].copy() if not regime_prob.empty and "series_id" in regime_prob.columns else pd.DataFrame()
prob_val = float(prob_row["prob_high_next"].iloc[0]) if not prob_row.empty else None
target_month_txt = ""
if not prob_row.empty and "target_month" in prob_row.columns:
    target_month_txt = pd.to_datetime(prob_row["target_month"].iloc[0]).strftime("%b %Y")
prob_sub = f"{html.escape(name)}"
if prob_val is not None:
    prob_sub = f"{html.escape(name)} · Peluang Tinggi {prob_val * 100:.1f}%"

with hero_right:
    kpi_html = (
        f'<div class="ds-kpi-grid-2x2">'
        f'<div class="ds-kpi-featured">'
        f'<div class="k-lbl"><span>Regime Terkini</span><span class="ds-kpi-icon" style="background:rgba(255,255,255,0.16);color:#FFFFFF;">{icon_svg("shield", 14, "#FFFFFF")}</span></div>'
        f'<div><div class="k-val">{html.escape(str(current_regime))}</div><div class="k-sub">{prob_sub}</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Volatilitas 6M</span><span class="ds-kpi-icon" style="background:#F3FBEA;color:#0F5B2E;">{icon_svg("activity", 14, "#0F5B2E")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.5rem;">{vol_txt}</div><div class="k-sub">Std log-return</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Drawdown Puncak</span><span class="ds-kpi-icon" style="background:#FEF2F2;color:#B91C1C;">{icon_svg("arrow-down-right", 14, "#B91C1C")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.5rem;color:#B91C1C;">{dd_txt}</div><div class="k-sub">Dari puncak historis</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Harga Terakhir</span><span class="ds-kpi-icon" style="background:#EEF2F6;color:#0D2922;">{icon_svg("layers", 14, "#0D2922")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.5rem;">{last_price:,.2f}</div><div class="k-sub">{html.escape(meta["unit"])}</div></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

# Row 2a: Probability of next-month high-volatility regime (Random Forest)
if not regime_prob.empty and "prob_high_next" in regime_prob.columns:
    rp = regime_prob.dropna(subset=["prob_high_next"]).copy()
    rp = rp.sort_values("prob_high_next")
    rp["is_selected"] = rp["series_id"] == sid
    bar_colors = [TOKENS["primary_dark"] if x else "#CBD5E1" for x in rp["is_selected"]]
    fig_prob = go.Figure(
        go.Bar(
            x=rp["prob_high_next"],
            y=rp["commodity"],
            orientation="h",
            marker_color=bar_colors,
            text=[f"{v * 100:.1f}%" for v in rp["prob_high_next"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}<br>Peluang regime tinggi: %{x:.1%}<extra></extra>",
        )
    )
    fig_prob.add_vline(x=0.5, line_dash="dash", line_color="#B91C1C", line_width=1.2)
    fig_prob.add_annotation(x=0.5, y=1.02, yref="paper", text="Ambang 50%", showarrow=False, font=dict(color="#B91C1C", size=11))
    fig_prob.update_layout(
        title=f"Peluang Regime Tinggi Bulan Depan · target {target_month_txt or '-'}",
        xaxis=dict(range=[0, 1.08], tickformat=".0%", title=None),
        yaxis=dict(title=None),
    )
    style_plotly(fig_prob, height=max(260, 34 * len(rp) + 90))
    with st.container(border=True):
        render_card_header(
            "Probabilitas",
            "Probabilitas Regime Tinggi (bulan depan)",
            "Skor Random Forest terpilih untuk peluang volatilitas tinggi pada bulan berikutnya. Batang hijau menandai komoditas yang sedang dipilih.",
            view_type="Prediksi Klasifikasi",
            icon_name="shield",
        )
        st.plotly_chart(fig_prob, use_container_width=True, config={"displayModeBar": False})

# Row 2: Unified Card — Cross-Commodity Correlation Matrix + IDR Context side-by-side
p_piv = prices.pivot_table(index="obs_date", columns="commodity", values="value", aggfunc="mean").sort_index()
log_ret_df = np.log(p_piv / p_piv.shift(1)).dropna(how="all")
corr_mat = log_ret_df.corr().round(2)
fig_corr = px.imshow(
    corr_mat,
    text_auto=".2f",
    aspect="auto",
    zmin=-1.0,
    zmax=1.0,
    color_continuous_scale=[[0.0, "#B91C1C"], [0.5, "#F8FAFC"], [1.0, "#0F5B2E"]],
    title="Matriks Korelasi Log-Return (6 Komoditas)",
    labels=dict(color="Korelasi"),
)
style_plotly(fig_corr, height=340)
fig_corr.update_layout(xaxis_title=None, yaxis_title=None)

with st.container(border=True):
    render_card_header(
        "Korelasi & Konteks",
        f"Matriks Korelasi Antar-Komoditas & Harga IDR · {name}",
        "Korelasi log-return bulanan lintas komoditas dan konversi historis harga seri terpilih ke IDR.",
        view_type="Matriks & Tren",
        icon_name="grid",
    )
    col_corr, col_idr = st.columns([1.05, 1.15], gap="small")
    with col_corr:
        st.plotly_chart(fig_corr, use_container_width=True, config={"displayModeBar": False})
    with col_idr:
        if not fx.empty:
            fx2 = fx[["obs_date", "fx_mean"]].copy()
            fx2["obs_date"] = pd.to_datetime(fx2["obs_date"])
            idr = sub.merge(fx2, on="obs_date", how="left")
            idr["value_idr"] = idr["value"] * idr["fx_mean"]
            fig_idr = go.Figure()
            fig_idr.add_trace(go.Scatter(x=idr["obs_date"], y=idr["value_idr"], mode="lines", name="Harga (IDR)", line=dict(color=TOKENS["primary_dark"], width=2)))
            fig_idr.update_layout(title=f"Harga dalam IDR · {name}", xaxis_title=None, yaxis_title="IDR")
            style_plotly(fig_idr, height=340)
            st.plotly_chart(fig_idr, use_container_width=True, config={"displayModeBar": False})

# Row 3: Unified Card — Rolling Volatility & Historical Drawdown side-by-side
fig_v = go.Figure()
fig_v.add_trace(go.Scatter(x=sub["obs_date"], y=sub["vol_6m"], mode="lines", name="Volatilitas rolling 6M", line=dict(color=TOKENS["primary_dark"], width=2)))
med = sub["vol_6m"].expanding().median()
fig_v.add_trace(go.Scatter(x=sub["obs_date"], y=med, mode="lines", name="Median ekspanding", line=dict(color=TOKENS["neutral"], width=1.8, dash="dot")))
fig_v.update_layout(title="Volatilitas Rolling 6 Bulan vs Median", xaxis_title=None, yaxis_title="Std log-return")
style_plotly(fig_v, height=340)

fig_d = go.Figure()
fig_d.add_trace(go.Scatter(x=sub["obs_date"], y=sub["drawdown_pct"], mode="lines", name="Drawdown %", line=dict(color="#B91C1C", width=2), fill="tozeroy", fillcolor="rgba(185,28,28,0.08)"))
fig_d.update_layout(title="Drawdown dari Puncak Historis", xaxis_title=None, yaxis_title="Drawdown (%)")
style_plotly(fig_d, height=340)

with st.container(border=True):
    render_card_header(
        "Analisis Volatilitas",
        f"Volatilitas Rolling 6M & Drawdown · {name}",
        "Perbandingan gejolak bulanan terhadap median ekspanding historis dan penurunan dari puncak.",
        view_type="Risiko Pasar",
        icon_name="activity",
    )
    colA, colB = st.columns(2, gap="small")
    with colA:
        st.plotly_chart(fig_v, use_container_width=True, config={"displayModeBar": False})
    with colB:
        st.plotly_chart(fig_d, use_container_width=True, config={"displayModeBar": False})

show = sub[["obs_date", "value", "vol_6m", "regime", "drawdown_pct"]].sort_values("obs_date", ascending=False).copy()
show["obs_date"] = show["obs_date"].dt.date
render_paginated_table(
    show,
    key_prefix=f"reg_hist_{sid}",
    page_size=10,
    eyebrow="Regime Table",
    title="Tabel Regime Bulanan (terbaru)",
    subtitle="Riwayat volatilitas rolling 6M, label regime, dan drawdown.",
    view_type="Detail Data",
    icon_name="table",
)

if not regime_metrics.empty:
    rm = regime_metrics[regime_metrics["series_id"] == sid].copy() if "series_id" in regime_metrics.columns else regime_metrics.copy()
    if not rm.empty:
        showm = [c for c in ["model", "auc", "balanced_accuracy", "n_train", "n_test", "positive_rate_test", "run_date"] if c in rm.columns]
        render_paginated_table(
            rm[showm].sort_values(["balanced_accuracy", "auc"], ascending=False),
            key_prefix=f"reg_eval_{sid}",
            page_size=10,
            eyebrow="Evaluation",
            title="Evaluasi Klasifikasi Regime",
            subtitle="Ranking menggunakan ROC-AUC dan Balanced Accuracy pada split kronologis.",
            view_type="Audit Model",
            icon_name="shield",
        )

if not regime_coefs.empty:
    rc = regime_coefs[regime_coefs["series_id"] == sid].copy() if "series_id" in regime_coefs.columns else regime_coefs.copy()
    if not rc.empty:
        rc = rc.sort_values("coef")
        figc = px.bar(rc, x="coef", y="feature", orientation="h", color="coef", color_continuous_scale=["#DC2626", "#E5E7EB", "#0F5B2E"])
        style_plotly(figc, height=400)
        figc.update_layout(margin=dict(l=30, r=20, t=14, b=36))
        with st.container(border=True):
            render_card_header(
                "Interpretation",
                "Koefisien Logistic Regression (arah pengaruh)",
                "Arah asosiasi fitur lag/rolling terhadap peluang regime Tinggi.",
                view_type="Interpretasi",
                icon_name="activity",
            )
            st.plotly_chart(figc, use_container_width=True, config={"displayModeBar": False})
