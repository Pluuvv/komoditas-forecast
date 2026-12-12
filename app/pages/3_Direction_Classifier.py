"""Risk & Regime page - monthly, reads B1/B2 tables only (no training)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table
from app._theme import CHART_PALETTE, TOKENS, apply_theme, render_paginated_table, render_sidebar_status, style_plotly
from src.monthly_analytics import latest_regime, drawdown_pct, rolling_volatility, regime_from_expanding_median

st.set_page_config(page_title="Stratum - Risiko & Regime", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="Risiko & Regime Volatilitas",
    subtitle="Regime volatilitas bulanan, volatilitas rolling, drawdown, dan konteks harga IDR. Dihitung transparan dari data harga.",
    badge_text="Risk Monitor",
)

prices = get_monthly_table("commodity_prices_monthly")
fx = get_monthly_table("fx_usdidr_monthly")
fresh = get_monthly_table("data_freshness")
regime_metrics = get_monthly_table("regime_metrics")
regime_coefs = get_monthly_table("regime_lr_coefs")

if prices.empty:
    st.warning("Data harga bulanan belum tersedia. Jalankan `python pipeline/run_monthly.py`.")
    st.stop()

render_sidebar_status("Risiko", f"{prices['series_id'].nunique()} seri | data bulanan")
with st.container(border=True):
    name = st.selectbox("Pilih komoditas", list(COMMODITIES_MONTHLY.keys()))
    if not fresh.empty:
        st.caption("Umur data per seri: " + ", ".join([f"{r.commodity} ({int(r.age_days)} hari)" for r in fresh.itertuples()]))
meta = COMMODITIES_MONTHLY[name]
sid = meta["series_id"]

sub = prices[prices["series_id"] == sid][["obs_date","value"]].copy()
sub["obs_date"] = pd.to_datetime(sub["obs_date"])
sub = sub.sort_values("obs_date").reset_index(drop=True)
sub["log_ret"] = np.log(sub["value"] / sub["value"].shift(1))
sub["vol_6m"] = rolling_volatility(sub["log_ret"], 6)
sub["drawdown_pct"] = drawdown_pct(sub["value"])
sub["regime"] = regime_from_expanding_median(sub["log_ret"], window=6, min_history=60)
reg = latest_regime(sub[["obs_date","value"]], value_col="value")
current_regime = reg.get("regime") or "N/A"
current_vol = reg.get("vol_6m")
current_dd = reg.get("drawdown_pct")

c1,c2,c3,c4 = st.columns(4)
c1.metric("Regime terkini", str(current_regime))
c2.metric("Volatilitas 6M (std log-ret)", f"{current_vol:.4f}" if current_vol is not None else "?")
c3.metric("Drawdown dari puncak", f"{current_dd:+.2f}%" if current_dd is not None else "?")
last_price = float(sub["value"].iloc[-1])
c4.metric("Harga terakhir (USD)", f"{last_price:,.2f} {meta['unit']}")

st.info("Regime ditentukan dengan aturan transparan (B2): **Tinggi** jika volatilitas rolling 6 bulan (std log-return) > median ekspanding historis (min. 60 bulan). Ini dihitung dari data harga; bukan klaim kausal.")

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Context</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Harga dalam IDR (konteks)</div></div>', unsafe_allow_html=True)
if fx.empty:
    st.info("Kurs USD/IDR bulanan tidak tersedia.")
else:
    fx2 = fx[["obs_date","fx_mean"]].copy(); fx2["obs_date"] = pd.to_datetime(fx2["obs_date"])
    idr = sub.merge(fx2, on="obs_date", how="left")
    idr["value_idr"] = idr["value"] * idr["fx_mean"]
    missing = int(idr["fx_mean"].isna().sum())
    if missing > 0:
        st.caption(f"Catatan: {missing} bulan tanpa kurs USD/IDR. Kurs dipakai hanya untuk konteks tampilan, bukan prediktor.")
    fig_idr = go.Figure()
    fig_idr.add_trace(go.Scatter(x=idr["obs_date"], y=idr["value_idr"], mode="lines", name="Harga (IDR)", line=dict(color=TOKENS["primary_dark"], width=2)))
    style_plotly(fig_idr, height=320)
    st.plotly_chart(fig_idr, use_container_width=True)

colA, colB = st.columns(2)
with colA:
    fig_v = go.Figure()
    fig_v.add_trace(go.Scatter(x=sub["obs_date"], y=sub["vol_6m"], mode="lines", name="Volatilitas rolling 6M", line=dict(color=TOKENS["primary_dark"], width=2)))
    vol = sub["vol_6m"]
    med = vol.expanding().median()
    fig_v.add_trace(go.Scatter(x=sub["obs_date"], y=med, mode="lines", name="Median ekspanding", line=dict(color=TOKENS["neutral"], width=1.8, dash="dot")))
    fig_v.update_layout(title="Volatilitas Rolling 6 Bulan vs Median Ekspanding", xaxis_title="Tanggal", yaxis_title="Std log-return")
    style_plotly(fig_v, height=340)
    st.plotly_chart(fig_v, use_container_width=True)
with colB:
    fig_d = go.Figure()
    fig_d.add_trace(go.Scatter(x=sub["obs_date"], y=sub["drawdown_pct"], mode="lines", name="Drawdown %", line=dict(color="#B91C1C", width=2), fill="tozeroy", fillcolor="rgba(185,28,28,0.08)"))
    fig_d.update_layout(title="Drawdown dari Puncak", xaxis_title="Tanggal", yaxis_title="Drawdown (%)")
    style_plotly(fig_d, height=340)
    st.plotly_chart(fig_d, use_container_width=True)

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Regime Table</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Tabel Regime Bulanan (terbaru)</div></div>', unsafe_allow_html=True)
show = sub[["obs_date","value","vol_6m","regime","drawdown_pct"]].sort_values("obs_date", ascending=False).copy()
show["obs_date"] = show["obs_date"].dt.date
render_paginated_table(show, key_prefix=f"reg_hist_{sid}", page_size=10)

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Evaluation</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Evaluasi Klasifikasi Regime (B2)</div></div>', unsafe_allow_html=True)
if regime_metrics.empty:
    st.info("Belum ada artefak evaluasi regime B2 (`regime_metrics.csv`). Jalankan `python pipeline/run_b2_monthly_eval.py` untuk menghasilkan AUC, balanced accuracy, dan baseline mayoritas dari run nyata.")
else:
    rm = regime_metrics[regime_metrics['series_id']==sid].copy() if 'series_id' in regime_metrics.columns else regime_metrics.copy()
    if rm.empty:
        st.info("Belum ada metrik regime untuk seri ini.")
    else:
        showm = [c for c in ['model','auc','balanced_accuracy','n_train','n_test','positive_rate_test','run_date'] if c in rm.columns]
        render_paginated_table(rm[showm].sort_values(['balanced_accuracy','auc'], ascending=False), key_prefix=f"reg_eval_{sid}", page_size=10)
        # show baseline comparison note
        base = rm[rm['model']=='BaselineMajority']
        lr = rm[rm['model']=='LogisticRegression']
        if not base.empty and not lr.empty:
            bacc = float(base['balanced_accuracy'].iloc[0]); lacc = float(lr['balanced_accuracy'].iloc[0])
            if lacc <= bacc + 0.01:
                st.warning(f"Logistic Regression ({lacc:.3f}) tidak jauh di atas baseline mayoritas ({bacc:.3f}) pada split kronologis ini. Interpretasi harus hati-hati (bukan bukti prediktif kuat).")
            else:
                st.success(f"Logistic Regression ({lacc:.3f}) di atas baseline mayoritas ({bacc:.3f}) pada split kronologis ini (bukti terbatas pada split ini).")
        st.caption("Metrik: AUC dan balanced accuracy (bukan akurasi biasa) sesuai B2. Split kronologis, tanpa shuffle.")

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Interpretation</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Koefisien Logistic Regression (arah pengaruh)</div></div>', unsafe_allow_html=True)
if regime_coefs.empty:
    st.info("Belum ada artefak koefisien regime (`regime_lr_coefs.csv`).")
else:
    rc = regime_coefs[regime_coefs['series_id']==sid].copy() if 'series_id' in regime_coefs.columns else regime_coefs.copy()
    if rc.empty:
        st.info("Belum ada koefisien untuk seri ini.")
    else:
        rc = rc.sort_values('coef')
        figc = px.bar(rc, x='coef', y='feature', orientation='h', title='Koefisien Logistic Regression (positif = menaikkan peluang regime Tinggi)', color='coef',
                      color_continuous_scale=['#DC2626','#E5E7EB','#0F5B2E'])
        style_plotly(figc, height=420)
        st.plotly_chart(figc, use_container_width=True)
        st.caption("Koefisien bersifat asosiasi pada fitur lag/rolling; bukan hubungan kausal.")
