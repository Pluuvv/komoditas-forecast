"""Page 4: ASEAN Mineral, Coal & Metal Bilateral Trade Explorer (WITS / UN Comtrade)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import plotly.express as px
import streamlit as st

from app._loader import get_asean_trade
from app._theme import TOKENS, apply_theme, render_sidebar_status, style_plotly

st.set_page_config(page_title="Perdagangan Komoditas ASEAN", page_icon="🌿", layout="wide")
apply_theme(
    title="Perdagangan Mineral & Batu Bara 10 Negara ASEAN (2008–2023)",
    subtitle="Sumber resmi: World Bank WITS SDMX REST API (UN Comtrade) + indikator batu bara & makro OWID Energy.",
    badge_text="2008–2023 • 10 Negara",
)

df = get_asean_trade()
if df.empty:
    st.warning("File `data/aseanstats.csv` tidak ditemukan.")
    st.stop()

render_sidebar_status("Dataset ASEAN Aktif", f"{len(df):,} baris bilateral • 4 kategori produk")

c1, c2, c3 = st.columns(3)
countries = ["Semua ASEAN"] + sorted(df["reporter_name"].dropna().unique().tolist())
sel_country = c1.selectbox("Negara ASEAN", countries)
sectors = ["Semua Sektor"] + sorted(df["product_code"].dropna().unique().tolist())
sel_sector = c2.selectbox("Sektor Komoditas", sectors)
yr_min, yr_max = int(df["year"].min()), int(df["year"].max())
sel_years = c3.slider("Rentang Tahun", yr_min, yr_max, (yr_min, yr_max))

f = df[(df["year"] >= sel_years[0]) & (df["year"] <= sel_years[1])].copy()
if sel_country != "Semua ASEAN":
    f = f[f["reporter_name"] == sel_country]
if sel_sector != "Semua Sektor":
    f = f[f["product_code"] == sel_sector]

k1, k2, k3, k4 = st.columns(4)
total_exp = f["export_usd_thousand"].sum() / 1e6
total_imp = f["import_usd_thousand"].sum() / 1e6
net_bal = total_exp - total_imp
k1.metric("Total Observasi Bilateral", f"{len(f):,}")
k2.metric("Total Ekspor (Miliar USD)", f"${total_exp:,.2f}B")
k3.metric("Total Impor (Miliar USD)", f"${total_imp:,.2f}B")
k4.metric("Neraca Perdagangan", f"${net_bal:+,.2f}B")

col_a, col_b = st.columns(2, gap="medium")
with col_a:
    trend = f.groupby("year", as_index=False)[["export_usd_thousand", "import_usd_thousand"]].sum()
    trend["Ekspor ($B)"] = trend["export_usd_thousand"] / 1e6
    trend["Impor ($B)"] = trend["import_usd_thousand"] / 1e6
    fig_tr = px.line(
        trend, x="year", y=["Ekspor ($B)", "Impor ($B)"],
        markers=True, title="Tren Ekspor vs Impor per Tahun (Miliar USD)",
        color_discrete_sequence=[TOKENS["forest_900"], TOKENS["gold_600"]],
    )
    style_plotly(fig_tr, height=400)
    st.plotly_chart(fig_tr, width="stretch")

with col_b:
    top_partners = (
        f.groupby("partner_name", as_index=False)["export_usd_thousand"]
        .sum()
        .sort_values("export_usd_thousand", ascending=False)
        .head(10)
    )
    top_partners["Ekspor ($B)"] = top_partners["export_usd_thousand"] / 1e6
    fig_p = px.bar(
        top_partners.sort_values("Ekspor ($B)"),
        x="Ekspor ($B)", y="partner_name", orientation="h",
        title="Top 10 Negara Mitra Tujuan Ekspor",
        color_discrete_sequence=[TOKENS["emerald_600"]],
    )
    style_plotly(fig_p, height=400)
    st.plotly_chart(fig_p, width="stretch")

st.markdown("#### Perbandingan Neraca Perdagangan per Negara ASEAN")
by_country = f.groupby("reporter_name", as_index=False)["trade_balance_usd_thousand"].sum()
by_country["Neraca ($B)"] = by_country["trade_balance_usd_thousand"] / 1e6
by_country = by_country.sort_values("Neraca ($B)", ascending=False)
fig_c = px.bar(
    by_country, x="reporter_name", y="Neraca ($B)", color="Neraca ($B)",
    color_continuous_scale=[TOKENS["earth_500"], TOKENS["gold_500"], TOKENS["forest_900"]],
)
style_plotly(fig_c, height=400)
st.plotly_chart(fig_c, width="stretch")
