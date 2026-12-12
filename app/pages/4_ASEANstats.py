"""ASEAN trade page - B3 spec aligned (no ASEAN data mutation)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app._loader import get_asean_trade, get_monthly_table
from app._theme import CHART_PALETTE, TOKENS, apply_theme, render_paginated_table, render_sidebar_status, style_plotly

st.set_page_config(page_title="Stratum - ASEAN & Komoditas", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="ASEAN & Komoditas",
    subtitle="Eksplorasi perdagangan ASEAN (2008-2023). Dekomposisi harga vs volume hanya untuk Fuels.",
    badge_text="2008-2023 | 10 Negara",
)

df = get_asean_trade()
prices = get_monthly_table("commodity_prices_monthly")
fresh = get_monthly_table("data_freshness")

if df.empty:
    st.warning("File `data/aseanstats.csv` tidak ditemukan / kosong.")
    st.stop()

render_sidebar_status("ASEAN Aktif", f"{len(df):,} baris | 4 kategori produk")
with st.container(border=True):
    st.markdown('<div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Filters</div><div style="font-size:1rem;font-weight:800;color:#12382E;">Filter Data Perdagangan</div><div style="font-size:0.76rem;color:#64748B;margin-top:0.15rem;margin-bottom:0.55rem;">Pilih negara, kategori, rentang tahun, dan opsi intra-ASEAN.</div>', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4, vertical_alignment="bottom")
    countries = ["Semua ASEAN"] + sorted(df["reporter_name"].dropna().unique().tolist())
    sel_country = c1.selectbox("Negara pelapor", countries)
    cats = ["Semua Kategori"] + sorted(df["product_code"].dropna().unique().tolist())
    sel_cat = c2.selectbox("Kategori produk", cats)
    yr_min, yr_max = int(df["year"].min()), int(df["year"].max())
    sel_years = c3.slider("Rentang tahun", yr_min, yr_max, (yr_min, yr_max))
    exclude_intra = c4.checkbox("Tanpa intra-ASEAN (default)", value=True)
    if not fresh.empty:
        st.caption("Umur data komoditas (B1): " + ", ".join([f"{r.commodity} ({int(r.age_days)} hari)" for r in fresh.itertuples()]))

f = df[(df["year"] >= sel_years[0]) & (df["year"] <= sel_years[1])].copy()
if sel_country != "Semua ASEAN":
    f = f[f["reporter_name"] == sel_country]
if sel_cat != "Semua Kategori":
    f = f[f["product_code"] == sel_cat]
if exclude_intra and "is_intra_asean" in f.columns:
    before = len(f)
    f = f[f["is_intra_asean"] != 1]
    st.caption(f"Filter intra-ASEAN aktif: {before-len(f):,} baris intra-ASEAN dikeluarkan (menghindari double counting karena arus intra dicatat dua sisi).")

# KPI
st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Trade Snapshot</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Ringkasan Perdagangan</div><div style="font-size:0.76rem;color:#64748B;margin-top:0.15rem;">Nilai dalam miliar USD (konversi dari ribu USD pada sumber).</div></div>', unsafe_allow_html=True)
k1, k2, k3, k4 = st.columns(4)
# values are in thousand USD (per brief) -> billion USD by /1e6
unit_note = "Satuan sumber: ribu USD (USD thousand) sesuai kolom aseanstats.csv."
total_exp = f["export_usd_thousand"].sum() / 1e6
total_imp = f["import_usd_thousand"].sum() / 1e6
net_bal = total_exp - total_imp
k1.metric("Observasi (baris)", f"{len(f):,}")
k2.metric("Total ekspor", f"${total_exp:,.2f}B")
k3.metric("Total impor", f"${total_imp:,.2f}B")
net_str = f"-${abs(net_bal):,.2f}B" if net_bal < 0 else f"+${net_bal:,.2f}B"
k4.metric("Neraca", net_str)
st.caption(unit_note)

col_a, col_b = st.columns(2, gap="large")
with col_a:
    trend = f.groupby("year", as_index=False)[["export_usd_thousand", "import_usd_thousand"]].sum()
    trend["Ekspor ($B)"] = trend["export_usd_thousand"] / 1e6
    trend["Impor ($B)"] = trend["import_usd_thousand"] / 1e6
    fig_tr = px.line(trend, x="year", y=["Ekspor ($B)", "Impor ($B)"], markers=True,
                     title="Tren Ekspor vs Impor (Miliar USD)", color_discrete_sequence=[TOKENS["primary_dark"], TOKENS["neutral"]])
    style_plotly(fig_tr, height=380)
    st.plotly_chart(fig_tr, use_container_width=True)

with col_b:
    top_partners = (f.groupby("partner_name", as_index=False)["export_usd_thousand"].sum()
                    .sort_values("export_usd_thousand", ascending=False).head(10))
    top_partners["Ekspor ($B)"] = top_partners["export_usd_thousand"] / 1e6
    fig_p = px.bar(top_partners.sort_values("Ekspor ($B)"), x="Ekspor ($B)", y="partner_name", orientation="h",
                   title="Top 10 Mitra Tujuan Ekspor", color_discrete_sequence=[TOKENS["primary_dark"]])
    style_plotly(fig_p, height=380)
    st.plotly_chart(fig_p, use_container_width=True)

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Trade Balance</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Neraca Perdagangan per Negara Pelapor</div></div>', unsafe_allow_html=True)
by_country = f.groupby("reporter_name", as_index=False)["trade_balance_usd_thousand"].sum()
by_country["Neraca ($B)"] = by_country["trade_balance_usd_thousand"] / 1e6
by_country = by_country.sort_values("Neraca ($B)", ascending=False)
fig_c = px.bar(by_country, x="reporter_name", y="Neraca ($B)", color="Neraca ($B)",
               color_continuous_scale=["#DC2626", "#E5E7EB", TOKENS["primary_dark"]], title="Neraca (positif = surplus)")
style_plotly(fig_c, height=380)
st.plotly_chart(fig_c, use_container_width=True)

st.markdown('<div class="ds-panel" style="padding:0.75rem 1rem; margin-bottom:0.45rem;"><div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Decomposition</div><div style="font-size:1rem;font-weight:800;color:#183B2A;">Dekomposisi Harga vs Volume (khusus Fuels)</div></div>', unsafe_allow_html=True)
st.caption("Dibatasi hanya kategori Fuels. Sawit, gandum, kedelai **tidak** diklaim terhubung ke data aseanstats.csv ini (kategori HS berbeda).")
fuels = df.copy()
if exclude_intra and "is_intra_asean" in fuels.columns:
    fuels = fuels[fuels["is_intra_asean"] != 1]
fuels = fuels[fuels["product_code"].astype(str).str.lower().str.contains("fuel")]
if fuels.empty:
    st.info("Data Fuels tidak ditemukan untuk filter saat ini.")
else:
    yearly = fuels.groupby("year", as_index=False).agg(value_usd_thousand=("total_trade_usd_thousand","sum")).sort_values("year")
    # build fuels price index from Brent + Coal (monthly) -> annual average, base 100 at first common year
    price_note = "Indeks harga Fuels = rata-rata sederhana Brent dan Batu Bara Australia (bobot 50:50). Sensitivitas 30:70 dan 70:30 ditampilkan. Ini proxy harga, bukan nilai kontrak dagang aktual."
    if prices.empty:
        st.info("Harga bulanan komoditas tidak tersedia; dekomposisi tidak bisa dihitung.")
    else:
        p = prices[prices["commodity"].isin(["Minyak Brent","Batu bara Australia"])].copy()
        p["obs_date"] = pd.to_datetime(p["obs_date"])
        p["year"] = p["obs_date"].dt.year
        ann = p.groupby(["year","commodity"], as_index=False)["value"].mean()
        pivot = ann.pivot(index="year", columns="commodity", values="value").dropna()
        if pivot.empty:
            st.info("Data harga Brent/Batu bara tidak cukup untuk dekomposisi.")
        else:
            # normalize each to base 100
            norm = pivot / pivot.iloc[0] * 100.0
            norm["idx_50_50"] = 0.5*norm["Minyak Brent"] + 0.5*norm["Batu bara Australia"]
            norm["idx_30_70"] = 0.3*norm["Minyak Brent"] + 0.7*norm["Batu bara Australia"]
            norm["idx_70_30"] = 0.7*norm["Minyak Brent"] + 0.3*norm["Batu bara Australia"]
            norm = norm.reset_index()
            merged = yearly.merge(norm[["year","idx_50_50","idx_30_70","idx_70_30"]], on="year", how="inner")
            if merged.empty:
                st.info("Tidak ada tahun overlap antara nilai dagang Fuels dan indeks harga.")
            else:
                base = merged.iloc[0]
                merged["value_index"] = merged["value_usd_thousand"] / base["value_usd_thousand"] * 100.0
                merged["volume_proxy_50_50"] = merged["value_index"] / merged["idx_50_50"] * 100.0
                merged["volume_proxy_30_70"] = merged["value_index"] / merged["idx_30_70"] * 100.0
                merged["volume_proxy_70_30"] = merged["value_index"] / merged["idx_70_30"] * 100.0
                fig_d = go.Figure()
                fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["value_index"], name="Nilai dagang Fuels (indeks)", line=dict(color=TOKENS["primary_dark"], width=2.4)))
                fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["idx_50_50"], name="Indeks harga 50:50 (Brent:Batubara)", line=dict(color=TOKENS["primary"], width=2.2)))
                fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["volume_proxy_50_50"], name="Proxy volume 50:50", line=dict(color=TOKENS["neutral"], width=2, dash="dash")))
                fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["volume_proxy_30_70"], name="Proxy volume 30:70 (sensitivitas)", line=dict(color="#6B7280", width=1.5, dash="dot")))
                fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["volume_proxy_70_30"], name="Proxy volume 70:30 (sensitivitas)", line=dict(color="#9CA3AF", width=1.5, dash="dot")))
                fig_d.update_layout(title="Dekomposisi Fuels: Nilai = Harga x Volume (proxy, base=100)", xaxis_title="Tahun", yaxis_title="Indeks (base=100)")
                style_plotly(fig_d, height=420)
                st.plotly_chart(fig_d, use_container_width=True)
                st.caption(price_note)
                render_paginated_table(
                    merged[["year","value_usd_thousand","value_index","idx_50_50","volume_proxy_50_50","volume_proxy_30_70","volume_proxy_70_30"]].sort_values("year", ascending=False),
                    key_prefix="asean_fuels",
                    page_size=8,
                )

with st.container(border=True):
    st.markdown('<div style="font-size:0.68rem;font-weight:700;color:#4D7C2F;text-transform:uppercase;letter-spacing:0.07em;margin-bottom:0.1rem;">Notes</div><div style="font-size:1rem;font-weight:800;color:#12382E;margin-bottom:0.35rem;">Catatan Asumsi</div>', unsafe_allow_html=True)
    st.markdown(
        "- Toggle **Tanpa intra-ASEAN** default ON untuk menghindari hitung dobel (arus intra dicatat dari dua sisi pelapor/mitra).\n"
        "- Dekomposisi Fuels memakai proxy indeks harga (Brent + batu bara) dan proxy volume = nilai / harga; ini pendekatan indikatif, bukan pengukuran volume fisik.\n"
        "- Sawit, gandum, kedelai **tidak** didekomposisi dengan data ini karena tidak ada kategori HS yang padan di `aseanstats.csv`.\n"
        "- Satuan nilai dagang: **USD ribu (thousand USD)** sesuai kolom sumber."
    )
