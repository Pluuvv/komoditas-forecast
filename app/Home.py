"""
Home / Executive Overview - Stratum.
Reads monthly B1 tables (no model training).
"""
import html, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_monthly_table, get_forecast_log
from app._theme import CHART_PALETTE, apply_theme, style_plotly
from src.monthly_analytics import pct_change_n, latest_regime

st.set_page_config(page_title="Stratum - Executive Overview", page_icon="S", layout="wide", initial_sidebar_state="collapsed")

# Muat freshness dulu (kecil) agar CSS/theme tampil cepat, lalu data utama.
fresh = get_monthly_table("data_freshness")
latest_dt = "-"
if not fresh.empty and "last_obs_date" in fresh.columns:
    latest_dt = str(pd.to_datetime(fresh["last_obs_date"]).max().date())

apply_theme(
    title="Executive Overview Pasar Komoditas",
    subtitle="Ringkasan harga bulanan 6 komoditas strategis, konteks USD/IDR, dan status modul.",
    badge_text=f"Data terakhir: {latest_dt}",
)

prices = get_monthly_table("commodity_prices_monthly")
fx = get_monthly_table("fx_usdidr_monthly")
fc_log = get_forecast_log("live")
metrics = get_monthly_table("metrics_monthly")
regime_m = get_monthly_table("regime_metrics")
# ASEAN detail dimuat di halaman ASEAN agar Home tetap ringan

if prices.empty:
    st.warning("Data bulanan belum tersedia. Jalankan `python pipeline/run_monthly.py` terlebih dahulu.")
    st.stop()

prices["obs_date"] = pd.to_datetime(prices["obs_date"])
if not fx.empty:
    fx["obs_date"] = pd.to_datetime(fx["obs_date"])
if not fresh.empty:
    fresh["last_obs_date"] = pd.to_datetime(fresh["last_obs_date"])

n_series = prices["series_id"].nunique() if "series_id" in prices.columns else 0
min_dt = prices["obs_date"].min().date()
max_dt = prices["obs_date"].max().date()
status_detail = f"{len(prices):,} baris harga | {n_series} seri | {min_dt} s.d. {max_dt}"

latest_fx = "-"
if not fx.empty:
    fx_sorted = fx.dropna(subset=["fx_mean"]).sort_values("obs_date")
    if not fx_sorted.empty:
        latest_fx = f"{float(fx_sorted.iloc[-1]['fx_mean']):,.0f}"
n_live = fc_log["series_id"].nunique() if not fc_log.empty and "series_id" in fc_log.columns else 0
st.markdown(
    f"""
<div class="ds-hero-warm">
  <div style="display:flex;justify-content:space-between;gap:1rem;align-items:flex-start;flex-wrap:wrap;">
    <div style="max-width:760px;">
      <div style="font-size:0.74rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#4D7C2F;margin-bottom:0.35rem;">Stratum Commodity Monitor</div>
      <h2>Ringkasan pasar komoditas yang lebih jelas, hangat, dan siap dipantau.</h2>
      <p>Pantau 6 komoditas strategis, perubahan harga bulanan, proyeksi 1–6 bulan, serta konteks risiko/regime. Semua angka ditampilkan dari data pipeline (tanpa klaim berlebih).</p>
    </div>
    <div style="min-width:220px;">
      <div class="ds-kpi" style="background:rgba(255,255,255,0.50);">
        <div class="ds-kpi-label">Observasi Terakhir</div>
        <div class="ds-kpi-value" style="font-size:1rem;">{html.escape(str(latest_dt))}</div>
        <div class="ds-kpi-note">Data terakhir yang tersedia</div>
      </div>
    </div>
  </div>
  <div class="ds-kpi-row">
    <div class="ds-kpi"><div class="ds-kpi-label">Komoditas Dipantau</div><div class="ds-kpi-value">{n_series}</div><div class="ds-kpi-note">Seri bulanan aktif</div></div>
    <div class="ds-kpi"><div class="ds-kpi-label">Forecast Live</div><div class="ds-kpi-value">{n_live}</div><div class="ds-kpi-note">Seri punya proyeksi</div></div>
    <div class="ds-kpi"><div class="ds-kpi-label">Kurs USD/IDR</div><div class="ds-kpi-value">{html.escape(latest_fx)}</div><div class="ds-kpi-note">Konteks tampilan (bukan prediktor)</div></div>
    <div class="ds-kpi"><div class="ds-kpi-label">Penyimpanan</div><div class="ds-kpi-value" style="font-size:0.98rem;">CSV + Neon</div><div class="ds-kpi-note">Cache CSV lokal; Neon dipakai bila koneksi aktif</div></div>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

st.markdown('<div class="ds-panel" style="padding:0.9rem 1rem; margin-bottom:0.25rem;">', unsafe_allow_html=True)
hdr, ctrl1, ctrl2 = st.columns([1.5, 0.8, 1.4], vertical_alignment="bottom")
with hdr:
    st.markdown('<div style="padding:0.05rem 0;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.12rem;">Market Snapshot</div><div style="font-size:1.05rem;font-weight:800;color:#183B2A;line-height:1.2;">Harga Terakhir & Perubahan</div><div style="font-size:0.76rem;color:#64748B;margin-top:0.18rem;line-height:1.45;">Perubahan 1 bulan / 3 bulan dan status regime volatilitas per komoditas.</div></div>', unsafe_allow_html=True)
with ctrl1:
    currency = st.radio("Mata uang", ["USD", "IDR"], horizontal=True)
with ctrl2:
    tf = st.radio("Rentang indeks", ["1Y", "3Y", "5Y", "10Y", "ALL"], index=2, horizontal=True)
st.markdown('</div>', unsafe_allow_html=True)

df = prices.copy()
fx_note = None
if currency == "IDR":
    if fx.empty:
        fx_note = "Kurs USD/IDR bulanan tidak tersedia; menampilkan USD."
        currency = "USD"
    else:
        df = df.merge(fx[["obs_date", "fx_mean"]], on="obs_date", how="left")
        missing_fx = int(df["fx_mean"].isna().sum())
        df["display_value"] = df["value"] * df["fx_mean"]
        if missing_fx > 0:
            fx_note = f"{missing_fx} baris tanpa kurs USD/IDR (nilai IDR kosong pada baris tersebut). Kurs adalah konteks, bukan prediktor."
else:
    df["display_value"] = df["value"]

if fx_note:
    st.info(fx_note)

# --- Kesimpulan eksekutif (otomatis dari artefak cache/pipeline; bukan opini manual) ---
def _build_exec_summary(prices_df, metrics_df, regime_df):
    bullets = []
    names = {
        "PCOALAUUSDM": "Batu bara",
        "PNICKUSDM": "Nikel",
        "POILBREUSDM": "Brent",
        "PPOILUSDM": "Sawit",
        "PSOYBUSDM": "Kedelai",
        "PWHEAMTUSDM": "Gandum",
    }
    # 1) forecast vs naive
    if metrics_df is None or metrics_df.empty:
        bullets.append("**Forecast:** evaluasi bulanan belum tersedia di cache; default aman = Naive (baseline).")
    else:
        m = metrics_df.copy()
        m["mae_ratio_mean"] = pd.to_numeric(m["mae_ratio_mean"], errors="coerce")
        m = m.dropna(subset=["mae_ratio_mean"])
        better = m[(m["model"] != "Naive") & (m["mae_ratio_mean"] < 1.0)]
        if better.empty:
            bullets.append("**Forecast:** belum ada model yang konsisten mengalahkan Naive (rasio MAE/Naive >= 1.00 pada backtest). Gunakan Naive sebagai baseline utama; model lain sebagai pembanding.")
        else:
            # show only clearly better cases
            g = better.sort_values("mae_ratio_mean").head(3)
            examples = ", ".join([
                f"{names.get(r.series_id, r.series_id)} H{int(r.horizon)}M ({r.model}, rasio {r.mae_ratio_mean:.3f})"
                for r in g.itertuples()
            ])
            bullets.append(f"**Forecast:** ada beberapa kasus model sedikit lebih baik dari Naive, tapi tidak dominan. Contoh terbaik: {examples}. Tetap cek per komoditas/horizon.")

        # coverage honesty
        if "coverage_95" in m.columns:
            cov = pd.to_numeric(m["coverage_95"], errors="coerce").dropna()
            if not cov.empty:
                bullets.append(f"**Interval 95%:** coverage aktual backtest berkisar {cov.min()*100:.0f}%–{cov.max()*100:.0f}% (target nominal 95%). Interval = gambaran ketidakpastian, bukan jaminan presisi.")

    # 2) regime usefulness
    if regime_df is None or regime_df.empty:
        bullets.append("**Regime/risiko:** metrik regime belum tersedia di cache.")
    else:
        r = regime_df.copy()
        r["balanced_accuracy"] = pd.to_numeric(r["balanced_accuracy"], errors="coerce")
        base = r[r["model"] == "BaselineMajority"][["series_id", "balanced_accuracy"]].rename(columns={"balanced_accuracy":"base_ba"})
        best = r[r["model"] != "BaselineMajority"].sort_values(["series_id","balanced_accuracy","auc"], ascending=[True, False, False])
        best = best.groupby("series_id", as_index=False).first()[["series_id","model","balanced_accuracy","auc"]]
        merged = best.merge(base, on="series_id", how="left")
        merged["lift"] = merged["balanced_accuracy"] - merged["base_ba"]
        good = merged[merged["lift"] >= 0.05].sort_values("lift", ascending=False)
        weak = merged[merged["lift"] < 0.05].sort_values("lift", ascending=True)
        if not good.empty:
            gtxt = ", ".join([f"{names.get(x.series_id,x.series_id)} ({x.model}, bal.acc {x.balanced_accuracy:.2f})" for x in good.head(4).itertuples()])
            bullets.append(f"**Regime/risiko:** sinyal regime lebih berguna daripada baseline mayoritas pada beberapa komoditas: {gtxt}. Ini sinyal risiko/volatilitas, bukan arah harga.")
        if not weak.empty:
            wtxt = ", ".join([f"{names.get(x.series_id,x.series_id)} (bal.acc {x.balanced_accuracy:.2f})" for x in weak.head(2).itertuples()])
            bullets.append(f"**Catatan:** sinyal regime lemah/dekat baseline pada: {wtxt}.")

    # 3) data freshness
    if prices_df is not None and not prices_df.empty and "obs_date" in prices_df.columns:
        last = pd.to_datetime(prices_df["obs_date"]).max().date()
        bullets.append(f"**Data:** observasi harga terakhir {last}. Kesimpulan mengikuti data/artefak yang tersedia (bukan real-time).")
    bullets.append("**Scope:** dashboard monitoring & baseline forecast; bukan rekomendasi trading/investasi.")
    return bullets

summary_bullets = _build_exec_summary(prices, metrics, regime_m)

def _fmt_exec_bullet(text: str) -> str:
    import re
    # render **label:** as bold label, keep rest as plain escaped text
    m = re.match(r'^\*\*(.+?)\*\*\s*(.*)$', text.strip())
    if m:
        label = html.escape(m.group(1))
        rest = html.escape(m.group(2))
        return f"<span style='color:#163A2A;font-weight:700;'>{label}</span> <span style='color:#475569;'>{rest}</span>"
    return f"<span style='color:#475569;'>{html.escape(text)}</span>"

items_html = "".join(
    [
        "<div style='display:flex;gap:0.6rem;align-items:flex-start;margin-bottom:0.55rem;'>"
        "<div style='width:7px;height:7px;border-radius:999px;background:#84CC16;margin-top:0.42rem;flex:0 0 7px;box-shadow:0 0 0 3px rgba(132,204,22,0.12);'></div>"
        f"<div style='font-size:0.86rem;line-height:1.65;'>{_fmt_exec_bullet(b)}</div>"
        "</div>"
        for b in summary_bullets
    ]
)

st.markdown(
    '<div class="ds-panel" style="margin-bottom:0.9rem; padding:1rem 1.1rem;">'
    '<div style="display:flex;justify-content:space-between;gap:0.75rem;align-items:flex-start;flex-wrap:wrap;margin-bottom:0.55rem;">'
    '<div><div style="font-size:0.76rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.2rem;">Kesimpulan Eksekutif</div>'
    '<div style="font-size:1.08rem;font-weight:700;color:#183B2A;">Apa yang bisa dibaca dari data saat ini</div></div>'
    '<div style="font-size:0.72rem;color:#64748B;background:rgba(255,255,255,0.55);border:1px solid rgba(17,17,17,0.08);padding:0.28rem 0.6rem;border-radius:999px;">Otomatis dari artefak pipeline</div>'
    '</div>'
    f'<div>{items_html}</div>'
    '<div style="margin-top:0.55rem;padding-top:0.6rem;border-top:1px solid rgba(17,17,17,0.08);font-size:0.74rem;color:#64748B;">Dihasilkan otomatis dari cache/artefak pipeline (<code>metrics_monthly</code>, <code>regime_metrics</code>, data harga). Akan berubah saat pipeline memperbarui artefak.</div>'
    '</div>',
    unsafe_allow_html=True,
)


def _fmt_pct(v):
    if v is None:
        return '<span class="ds-watch-sub">-</span>'
    cls = "ds-up" if v >= 0 else "ds-down"
    # ASCII escapes so the arrow survives a non-UTF8 rewrite of this file.
    arr = "▲" if v >= 0 else "▼"
    return f'<span class="{cls}">{arr} {v:+.2f}%</span>'

_delta = "\u0394"
commodities = list(COMMODITIES_MONTHLY.keys())
cols = st.columns(3)
for i, name in enumerate(commodities):
    meta = COMMODITIES_MONTHLY[name]
    sub = df[df["commodity"] == name].sort_values("obs_date")
    with cols[i % 3]:
        if sub.empty:
            st.markdown(f'<div class="ds-panel"><div class="ds-panel-hdr"><span>{html.escape(name)}</span></div><div class="ds-watch-sub">Data tidak tersedia</div></div>', unsafe_allow_html=True)
            continue
        valid = sub.dropna(subset=["display_value"])
        if valid.empty:
            st.markdown(f'<div class="ds-panel"><div class="ds-panel-hdr"><span>{html.escape(name)}</span></div><div class="ds-watch-sub">Tidak ada nilai tampil (cek kurs USD/IDR).</div></div>', unsafe_allow_html=True)
            continue
        last = valid.iloc[-1]
        last_val = float(last["display_value"])
        pct1 = pct_change_n(sub["display_value"], 1)
        pct3 = pct_change_n(sub["display_value"], 3)
        reg = latest_regime(sub[["obs_date","value"]].rename(columns={"obs_date":"obs_date","value":"value"}), value_col="value")
        regime = reg.get("regime") or "N/A"
        age = "-"
        fr = fresh[fresh["series_id"] == meta["series_id"]] if not fresh.empty else pd.DataFrame()
        if not fr.empty:
            age = f"{int(fr['age_days'].iloc[0])} hari"
        unit = "IDR" if currency == "IDR" else meta["unit"]
        badge_bg = "#F3FBEA" if regime == "Rendah" else ("#FEF2F2" if regime == "Tinggi" else "#F3F4F6")
        badge_bd = "rgba(132,204,22,0.35)" if regime == "Rendah" else ("rgba(239,68,68,0.25)" if regime == "Tinggi" else "rgba(17,17,17,0.08)")
        val_txt = f"{last_val:,.2f}"
        st.markdown(
            f"""
        <div class="ds-panel" style="margin-bottom:0.5rem; padding:0.85rem 0.95rem;">
            <div style="display:flex;justify-content:space-between;gap:0.5rem;align-items:flex-start;margin-bottom:0.5rem;">
                <div>
                    <div style="font-size:0.95rem;font-weight:700;color:#183B2A;line-height:1.2;">{html.escape(name)}</div>
                    <div style="font-size:0.7rem;color:#6B7280;margin-top:0.15rem;">{html.escape(meta['basket'])}</div>
                </div>
                <span style="font-size:0.68rem;padding:0.16rem 0.5rem;border-radius:999px;background:{badge_bg};border:1px solid {badge_bd};color:#374151;white-space:nowrap;">Regime: {html.escape(str(regime))}</span>
            </div>
            <div style="display:flex;align-items:baseline;gap:0.35rem;margin-bottom:0.55rem;">
                <div style="font-size:1.45rem;font-weight:800;color:#163A2A;font-variant-numeric:tabular-nums;line-height:1;">{val_txt}</div>
                <div style="font-size:0.76rem;color:#64748B;font-weight:600;">{html.escape(unit)}</div>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.45rem;padding-top:0.55rem;border-top:1px solid rgba(17,17,17,0.07);">
                <div><div style="font-size:0.64rem;color:#6B7280;text-transform:uppercase;letter-spacing:0.04em;font-weight:700;margin-bottom:0.12rem;">{_delta}1M</div><div>{_fmt_pct(pct1)}</div></div>
                <div><div style="font-size:0.64rem;color:#6B7280;text-transform:uppercase;letter-spacing:0.04em;font-weight:700;margin-bottom:0.12rem;">{_delta}3M</div><div>{_fmt_pct(pct3)}</div></div>
            </div>
            <div style="margin-top:0.5rem;font-size:0.68rem;color:#7B8794;">Umur data: {html.escape(age)}</div>
        </div>
        """,
            unsafe_allow_html=True,
        )

st.markdown('<div style="margin:0.15rem 0 0.35rem 0;padding:0 0.1rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Trend Index</div><div style="font-size:1rem;font-weight:800;color:#183B2A;line-height:1.2;">Indeks Harga (Base = 100)</div><div style="font-size:0.76rem;color:#64748B;margin-top:0.12rem;">Bandingkan pergerakan relatif antar komoditas pada rentang waktu yang sama.</div></div>', unsafe_allow_html=True)
tf_offsets = {"1Y": pd.DateOffset(years=1), "3Y": pd.DateOffset(years=3), "5Y": pd.DateOffset(years=5), "10Y": pd.DateOffset(years=10)}
max_dt = df["obs_date"].max()
cutoff = df["obs_date"].min() if tf == "ALL" else max(df["obs_date"].min(), max_dt - tf_offsets[tf])
filtered = df[df["obs_date"] >= cutoff].copy()
if currency == "IDR":
    filtered = filtered.dropna(subset=["display_value"])
if filtered.empty:
    st.info("Tidak ada data untuk rentang/filter ini.")
else:
    filtered = filtered.sort_values(["commodity","obs_date"])
    filtered["indexed"] = filtered.groupby("commodity")["display_value"].transform(lambda s: (s / s.iloc[0]) * 100.0)
    fig = px.line(filtered, x="obs_date", y="indexed", color="commodity", color_discrete_sequence=CHART_PALETTE,
                  labels={"obs_date":"Tanggal","indexed":"Indeks (Base=100)","commodity":"Komoditas"})
    fig.update_layout(legend_title_text="Komoditas", yaxis_title="Indeks (Base=100)", xaxis_title=None)
    fig.update_traces(mode="lines", line=dict(width=2.6), hovertemplate="%{fullData.name}<br>%{x|%b %Y}: %{y:.2f}<extra></extra>")
    fig.update_yaxes(ticksuffix="")
    style_plotly(fig, height=390)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.55rem;"><div style="font-size:0.72rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.15rem;">Modules</div><div style="font-size:1.0rem;font-weight:700;color:#183B2A;">Ringkasan Modul</div><div style="font-size:0.78rem;color:#64748B;margin-top:0.15rem;">Masuk ke detail forecast, akurasi model, risiko/regime, dan konteks ASEAN.</div></div>', unsafe_allow_html=True)
c1,c2,c3,c4 = st.columns(4)
n_fc = len(fc_log) if not fc_log.empty else 0
n_live_series = fc_log["series_id"].nunique() if not fc_log.empty and "series_id" in fc_log.columns else 0
cards = [
    ("Forecast", "Proyeksi 1-6 bulan (live)", f"{n_fc} baris", f"{n_live_series} seri punya forecast live", "pages/1_Forecast.py", "Buka Forecast \u2192"),
    ("Akurasi Model", "MAE ratio vs Naive (B2)", "Belum tersedia", "Backtest/evaluasi bulanan belum dihitung di workspace ini", "pages/2_Model_Comparison.py", "Buka Akurasi \u2192"),
    ("Risiko & Regime", "Volatilitas & drawdown", "Tersedia", "Dihitung dari harga bulanan (transparan)", "pages/3_Direction_Classifier.py", "Buka Risiko \u2192"),
    ("ASEAN & Komoditas", "Perdagangan ASEAN", "2008-2023", "Sumber: aseanstats.csv (10 negara, dimuat di halaman ASEAN)", "pages/4_ASEANstats.py", "Buka ASEAN \u2192"),
]
for col,(title,badge,main,sub,link,label) in zip([c1,c2,c3,c4], cards):
    with col:
        st.markdown(
            f"""
        <div class="ds-panel" style="margin-bottom:0.35rem; min-height:132px; padding:0.85rem 0.95rem; background:linear-gradient(180deg, rgba(255,255,255,0.72) 0%, rgba(247,251,242,0.68) 100%);">
            <div style="display:flex;justify-content:space-between;gap:0.5rem;align-items:center;margin-bottom:0.45rem;">
                <span style="font-size:0.8rem;font-weight:700;color:#1F5C37;">{html.escape(title)}</span>
                <span style="font-size:0.66rem;font-weight:700;padding:0.14rem 0.5rem;border-radius:999px;background:rgba(180,240,75,0.28);color:#365314;border:1px solid rgba(132,204,22,0.35);">{html.escape(badge)}</span>
            </div>
            <div style="font-size:1.05rem;font-weight:800;color:#183B2A;margin-bottom:0.2rem;line-height:1.25;">{html.escape(main)}</div>
            <div style="font-size:0.76rem;color:#64748B;line-height:1.45;">{html.escape(sub)}</div>
        </div>
        """,
            unsafe_allow_html=True,
        )
        st.page_link(link, label=label, use_container_width=True)

st.caption("Catatan: Halaman ini hanya membaca tabel hasil pipeline/cache (tanpa melatih model). USD/IDR dipakai sebagai konteks tampilan, bukan prediktor.")
