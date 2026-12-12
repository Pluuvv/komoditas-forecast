"""Forecast page - monthly (reads B1 tables only)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table, get_forecast_log
from app._theme import CHART_PALETTE, TOKENS, apply_theme, render_paginated_table, render_section_header, render_sidebar_status, style_plotly

st.set_page_config(page_title="Stratum - Forecast", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="Forecast Komoditas (1-6 Bulan)",
    subtitle="Proyeksi bulanan dari tabel forecast_log (tanpa melatih model). Interval ditampilkan sesuai metode yang tersimpan.",
    badge_text="Horizon: 1-6 Bulan",
)

prices = get_monthly_table("commodity_prices_monthly")
fc = get_forecast_log("live")
fresh = get_monthly_table("data_freshness")

if prices.empty:
    st.warning("Data harga bulanan belum tersedia. Jalankan `python pipeline/run_monthly.py`.")
    st.stop()

render_sidebar_status("Forecast Live", f"{fc['series_id'].nunique() if not fc.empty else 0} seri | {fc['model'].nunique() if not fc.empty else 0} model")

with st.container(border=True):
    st.markdown('<div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.15rem;">Controls</div><div style="font-size:1.05rem;font-weight:800;color:#12382E;margin-bottom:0.5rem;">Pilih Komoditas, Model & Horizon</div>', unsafe_allow_html=True)
    c_sel1, c_sel2, c_sel3 = st.columns([1.4, 1.4, 1.2], vertical_alignment="bottom")
    with c_sel1:
        name = st.selectbox("Pilih komoditas", list(COMMODITIES_MONTHLY.keys()))
    meta = COMMODITIES_MONTHLY[name]
    sid = meta["series_id"]
    models = sorted(fc[fc["series_id"] == sid]["model"].unique().tolist()) if not fc.empty else []
    if not models:
        st.info("Belum ada forecast live untuk seri ini. Pipeline B1 saat ini menghasilkan forecast Naive; jalankan pipeline jika belum ada.")
        st.stop()

    with c_sel3:
        horizon = st.slider("Horizon (bulan)", 1, 6, 6)

    # Default model rule (B3): best MAE ratio from CV for series+horizon; if none, default Naive and be honest.
    metrics = get_monthly_table("metrics_monthly")
    default_model = "Naive" if "Naive" in models else models[0]
    reason = "Default Naive (baseline) karena metrik CV bulanan belum tersedia untuk pemilihan otomatis."
    if metrics is not None and not metrics.empty:
        mm = metrics[(metrics['series_id'] == sid) & (metrics['horizon'] == horizon)]
        if not mm.empty and 'mae_ratio_mean' in mm.columns:
            best = mm.sort_values('mae_ratio_mean').iloc[0]
            best_model = str(best['model'])
            if best_model in models:
                if float(best['mae_ratio_mean']) < 1.0:
                    default_model = best_model
                    reason = f"Default {best_model}: rasio MAE/Naive terendah pada horizon {horizon}M (mean={float(best['mae_ratio_mean']):.3f})."
                else:
                    default_model = 'Naive' if 'Naive' in models else best_model
                    reason = f"Tidak ada model yang lebih baik dari Naive pada horizon {horizon}M (rasio terbaik {best_model}={float(best['mae_ratio_mean']):.3f} >= 1). Default Naive."
    with c_sel2:
        model = st.selectbox("Pilih model", models, index=models.index(default_model), key=f"model_{sid}_{horizon}")
    st.caption(reason)

    # data freshness
    if not fresh.empty:
        fr = fresh[fresh["series_id"] == sid]
        if not fr.empty:
            last_obs = pd.to_datetime(fr["last_obs_date"].iloc[0]).date()
            age = int(fr["age_days"].iloc[0])
            st.caption(f"Data terakhir seri: {last_obs} (umur {age} hari).")

hist = prices[prices["series_id"] == sid][["obs_date","value"]].copy()
hist["obs_date"] = pd.to_datetime(hist["obs_date"])
hist = hist.sort_values("obs_date").tail(120)

# use latest vintage for selected series+model so chart/table are consistent
fc_s = fc[(fc["series_id"] == sid) & (fc["model"] == model)].copy()
for c in ["data_vintage", "target_date", "run_date"]:
    if c in fc_s.columns:
        fc_s[c] = pd.to_datetime(fc_s[c], errors="coerce")
if fc_s.empty:
    st.warning("Tidak ada baris forecast untuk pilihan ini.")
    st.stop()

latest_vintage = fc_s["data_vintage"].max() if "data_vintage" in fc_s.columns else None
sub = fc_s.copy()
if pd.notna(latest_vintage):
    sub = sub[sub["data_vintage"] == latest_vintage]
sub = sub[sub["horizon"] <= horizon].sort_values("target_date")
sub = sub.drop_duplicates(subset=["target_date", "horizon"], keep="last")

if sub.empty:
    st.warning("Tidak ada baris forecast untuk pilihan ini.")
    st.stop()

last_price = float(hist["value"].iloc[-1]) if not hist.empty else None
last_target = sub.iloc[-1]
expected_change = ((float(last_target["yhat"]) - last_price) / last_price * 100.0) if last_price else None

c1,c2,c3 = st.columns(3)
c1.metric("Harga terakhir", f"{last_price:,.2f} {meta['unit']}" if last_price else "?")
c2.metric(f"Forecast h={int(last_target['horizon'])}M ({model})", f"{float(last_target['yhat']):,.2f} {meta['unit']}")
c3.metric("Expected change vs terakhir", f"{expected_change:+.2f}%" if expected_change is not None else "?")

# interval label honesty
method = str(last_target.get("interval_method",""))
level = last_target.get("interval_level", None)
cov_note = f"Metode interval: {method}" + (f", level nominal {float(level)*100:.0f}%." if pd.notna(level) else ".")
cov_actual = None
if not metrics.empty:
    mm = metrics[(metrics['series_id']==sid) & (metrics['model']==model) & (metrics['horizon']==int(last_target['horizon']))]
    if not mm.empty and 'coverage_95' in mm.columns:
        cov_actual = pd.to_numeric(mm['coverage_95'], errors='coerce').iloc[0]
cov_parts = [cov_note]
if pd.notna(latest_vintage):
    cov_parts.append(f"Vintage forecast: {pd.to_datetime(latest_vintage).date()}.")
if cov_actual is not None and pd.notna(cov_actual):
    cov_parts.append(f"Coverage aktual (backtest, horizon {int(last_target['horizon'])}M): {float(cov_actual)*100:.1f}%. Interval belum tentu terkalibrasi sempurna.")
else:
    cov_parts.append("Coverage aktual belum tersedia di cache untuk kombinasi ini.")
st.info(" ".join(cov_parts))

fig = go.Figure()
fig.add_trace(go.Scatter(x=hist["obs_date"], y=hist["value"], mode="lines", name="Aktual",
                         line=dict(color=TOKENS["primary_dark"], width=2.4)))
fig.add_trace(go.Scatter(x=sub["target_date"], y=sub["yhat"], mode="lines+markers", name=f"Forecast: {model}",
                         line=dict(color=TOKENS["primary"], width=2.4, dash="dash"), marker=dict(size=6)))
# interval
if "lower" in sub.columns and "upper" in sub.columns:
    fig.add_trace(go.Scatter(
        x=pd.concat([sub["target_date"], sub["target_date"][::-1]]),
        y=pd.concat([sub["upper"], sub["lower"][::-1]]),
        fill="toself", fillcolor="rgba(180,240,75,0.18)",
        line=dict(color="rgba(255,255,255,0)"),
        name=f"Interval ({method or 'nominal'})",
        hoverinfo="skip",
    ))
fig.update_layout(title=f"{name} ({meta['unit']}) - Histori & Forecast", xaxis_title="Tanggal", yaxis_title=f"Harga ({meta['unit']})", hovermode="x unified")
style_plotly(fig, height=460)
st.plotly_chart(fig, use_container_width=True)

render_section_header(
    "Detail",
    "Tabel Forecast",
    "Baris proyeksi bulanan untuk horizon terpilih.",
    view_type="TABLE VIEW",
    icon_name="table",
)
cols = ["model","horizon","target_date","yhat","lower","upper","data_vintage","interval_method","interval_level"]
show = sub[[c for c in cols if c in sub.columns]].copy()
for c in ["target_date", "data_vintage"]:
    if c in show.columns:
        show[c] = pd.to_datetime(show[c], errors="coerce").dt.date
render_paginated_table(show, key_prefix=f"fc_{sid}_{model}", page_size=6)
st.caption("Catatan: Forecast dibaca dari `forecast_log` (kind=live) menggunakan vintage terbaru untuk seri+model yang dipilih. Backtest tidak ditampilkan di halaman ini. Tanggal target = data_vintage + horizon bulan (tanggal 1).")
