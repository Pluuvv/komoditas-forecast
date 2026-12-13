"""ASEAN trade page - B3 spec aligned (no ASEAN data mutation)."""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app._loader import get_asean_trade, get_monthly_table
from app._theme import (
    TOKENS,
    apply_theme,
    icon_svg,
    render_card_header,
    render_paginated_table,
    render_sidebar_status,
    style_plotly,
)

st.set_page_config(page_title="Stratum - ASEAN & Komoditas", page_icon="S", layout="wide", initial_sidebar_state="auto")
apply_theme(
    title="ASEAN & Komoditas",
    subtitle="Eksplorasi perdagangan ASEAN (2008-2023). Dekomposisi harga vs volume khusus Fuels.",
    badge_text="2008-2023 | 10 Negara",
    show_header=False,
)

df = get_asean_trade()
prices = get_monthly_table("commodity_prices_monthly")

if df.empty:
    st.warning("File `data/aseanstats.csv` tidak ditemukan / kosong.")
    st.stop()

render_sidebar_status("ASEAN Aktif", f"{len(df):,} baris | 4 kategori produk")

hero_left, hero_right = st.columns([1.76, 1.04], gap="small")

with hero_left:
    with st.container(border=True):
        hero_html = (
            f'<div class="ds-home-hero-inner">'
            f'<div class="ds-home-hero-top">'
            f'<div style="flex:1 1 320px;min-width:0;">'
            f'<h1 class="ds-topbar-title" style="margin:0;font-size:clamp(1.1rem,1.1vw+0.42rem,1.35rem);">ASEAN & Komoditas</h1>'
            f'<p class="ds-topbar-sub" style="margin:0.3rem 0 0 0;">Eksplorasi perdagangan ASEAN (2008–2023) dan dekomposisi khusus Fuels.</p>'
            f'</div>'
            f'<span class="ds-pill"><span class="ds-pill-dot"></span>2008–2023 | 10 Negara</span>'
            f'</div>'
            f'</div>'
        )
        st.markdown(hero_html, unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns([1.1, 1.1, 1.15, 0.95], vertical_alignment="bottom")
        countries = ["Semua ASEAN"] + sorted(df["reporter_name"].dropna().unique().tolist())
        sel_country = c1.selectbox("Negara pelapor", countries)
        cats = ["Semua Kategori"] + sorted(df["product_code"].dropna().unique().tolist())
        sel_cat = c2.selectbox("Kategori produk", cats)
        yr_min, yr_max = int(df["year"].min()), int(df["year"].max())
        sel_years = c3.slider("Rentang tahun", yr_min, yr_max, (yr_min, yr_max))
        exclude_intra = c4.checkbox("Tanpa intra-ASEAN", value=True)

f = df[(df["year"] >= sel_years[0]) & (df["year"] <= sel_years[1])].copy()
if sel_country != "Semua ASEAN":
    f = f[f["reporter_name"] == sel_country]
if sel_cat != "Semua Kategori":
    f = f[f["product_code"] == sel_cat]
if exclude_intra and "is_intra_asean" in f.columns:
    f = f[f["is_intra_asean"] != 1]

total_exp = f["export_usd_thousand"].sum() / 1e6
total_imp = f["import_usd_thousand"].sum() / 1e6
net_bal = total_exp - total_imp
net_str = f"-${abs(net_bal):,.2f}B" if net_bal < 0 else f"+${net_bal:,.2f}B"
net_color = "#B91C1C" if net_bal < 0 else "#166534"

with hero_right:
    kpi_html = (
        f'<div class="ds-kpi-grid-2x2">'
        f'<div class="ds-kpi-featured">'
        f'<div class="k-lbl"><span>Observasi</span><span class="ds-kpi-icon" style="background:rgba(255,255,255,0.16);color:#FFFFFF;">{icon_svg("database", 14, "#FFFFFF")}</span></div>'
        f'<div><div class="k-val">{len(f):,}</div><div class="k-sub">Baris transaksi terpilih</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Total Ekspor</span><span class="ds-kpi-icon" style="background:#F3FBEA;color:#0F5B2E;">{icon_svg("arrow-up-right", 14, "#0F5B2E")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.5rem;">${total_exp:,.2f}B</div><div class="k-sub">Miliar USD</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Total Impor</span><span class="ds-kpi-icon" style="background:#EEF2F6;color:#0D2922;">{icon_svg("arrow-down-right", 14, "#0D2922")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.5rem;">${total_imp:,.2f}B</div><div class="k-sub">Miliar USD</div></div>'
        f'</div>'
        f'<div class="ds-kpi-white">'
        f'<div class="k-lbl"><span>Neraca</span><span class="ds-kpi-icon" style="background:#F3FBEA;color:#4D7C2F;">{icon_svg("globe", 14, "#4D7C2F")}</span></div>'
        f'<div><div class="k-val" style="font-size:1.5rem;color:{net_color};">{net_str}</div><div class="k-sub">Ekspor dikurangi impor</div></div>'
        f'</div>'
        f'</div>'
    )
    st.markdown(kpi_html, unsafe_allow_html=True)

trend = f.groupby("year", as_index=False)[["export_usd_thousand", "import_usd_thousand"]].sum()
trend["Ekspor ($B)"] = trend["export_usd_thousand"] / 1e6
trend["Impor ($B)"] = trend["import_usd_thousand"] / 1e6
fig_tr = px.line(trend, x="year", y=["Ekspor ($B)", "Impor ($B)"], markers=True, title="Tren Ekspor vs Impor (Miliar USD)", color_discrete_sequence=[TOKENS["primary_dark"], TOKENS["neutral"]])
style_plotly(fig_tr, height=360)
fig_tr.update_layout(xaxis_title=None, yaxis_title="Miliar USD")

top_partners = f.groupby("partner_name", as_index=False)["export_usd_thousand"].sum().sort_values("export_usd_thousand", ascending=False).head(10)
top_partners["Ekspor ($B)"] = top_partners["export_usd_thousand"] / 1e6
fig_p = px.bar(top_partners.sort_values("Ekspor ($B)"), x="Ekspor ($B)", y="partner_name", orientation="h", title="Top 10 Mitra Tujuan Ekspor", color_discrete_sequence=[TOKENS["primary_dark"]])
style_plotly(fig_p, height=360)
fig_p.update_layout(yaxis_title=None)

with st.container(border=True):
    render_card_header(
        "Perdagangan ASEAN",
        "Tren Ekspor-Impor & Top 10 Mitra Tujuan",
        "Ringkasan arus ekspor dan impor tahunan serta 10 negara mitra tujuan utama pada filter aktif.",
        view_type="Tren & Peringkat",
        icon_name="trending-up",
    )
    col_a, col_b = st.columns(2, gap="small")
    with col_a:
        st.plotly_chart(fig_tr, use_container_width=True, config={"displayModeBar": False})
    with col_b:
        st.plotly_chart(fig_p, use_container_width=True, config={"displayModeBar": False})

by_country = f.groupby("reporter_name", as_index=False)["trade_balance_usd_thousand"].sum()
by_country["Neraca ($B)"] = by_country["trade_balance_usd_thousand"] / 1e6
by_country = by_country.sort_values("Neraca ($B)", ascending=False)
fig_c = px.bar(by_country, x="reporter_name", y="Neraca ($B)", color="Neraca ($B)", color_continuous_scale=["#DC2626", "#E5E7EB", TOKENS["primary_dark"]])
style_plotly(fig_c, height=360)
fig_c.update_layout(xaxis_title=None, margin=dict(l=30, r=18, t=14, b=36))
with st.container(border=True):
    render_card_header(
        "Trade Balance",
        "Neraca Perdagangan per Negara Pelapor",
        "Perbandingan surplus dan defisit per negara ASEAN pada filter terpilih.",
        view_type="Perbandingan",
        icon_name="grid",
    )
    st.plotly_chart(fig_c, use_container_width=True, config={"displayModeBar": False})

fuels = df.copy()
if exclude_intra and "is_intra_asean" in fuels.columns:
    fuels = fuels[fuels["is_intra_asean"] != 1]
fuels = fuels[fuels["product_code"].astype(str).str.lower().str.contains("fuel")]

if not fuels.empty and not prices.empty:
    yearly = fuels.groupby("year", as_index=False).agg(value_usd_thousand=("total_trade_usd_thousand", "sum")).sort_values("year")
    p = prices[prices["commodity"].isin(["Minyak Brent", "Batu bara Australia"])].copy()
    p["obs_date"] = pd.to_datetime(p["obs_date"])
    p["year"] = p["obs_date"].dt.year
    ann = p.groupby(["year", "commodity"], as_index=False)["value"].mean()
    pivot = ann.pivot(index="year", columns="commodity", values="value").dropna()
    if not pivot.empty:
        # Rebase each commodity to the first common trade year (report uses 2008 = 100)
        # before averaging, so the 50:50 price index is a true weighted price index.
        common_years = sorted(set(int(y) for y in pivot.index).intersection(set(int(y) for y in yearly["year"])))
        if common_years:
            base_year = int(common_years[0])
            norm = pivot / pivot.loc[base_year] * 100.0
            norm["idx_50_50"] = 0.5 * norm["Minyak Brent"] + 0.5 * norm["Batu bara Australia"]
            norm["idx_30_70"] = 0.3 * norm["Minyak Brent"] + 0.7 * norm["Batu bara Australia"]
            norm["idx_70_30"] = 0.7 * norm["Minyak Brent"] + 0.3 * norm["Batu bara Australia"]
            norm = norm.reset_index()
            merged = yearly.merge(norm[["year", "idx_50_50", "idx_30_70", "idx_70_30"]], on="year", how="inner")
            if not merged.empty:
                base_value = float(merged.loc[merged["year"] == base_year, "value_usd_thousand"].iloc[0])
                merged["value_index"] = merged["value_usd_thousand"] / base_value * 100.0
            merged["volume_proxy_50_50"] = merged["value_index"] / merged["idx_50_50"] * 100.0
            merged["volume_proxy_30_70"] = merged["value_index"] / merged["idx_30_70"] * 100.0
            merged["volume_proxy_70_30"] = merged["value_index"] / merged["idx_70_30"] * 100.0
            fig_d = go.Figure()
            fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["value_index"], name="Nilai dagang Fuels (indeks)", line=dict(color=TOKENS["primary_dark"], width=2.4)))
            fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["idx_50_50"], name="Indeks harga 50:50", line=dict(color=TOKENS["primary"], width=2.2)))
            fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["volume_proxy_50_50"], name="Proxy volume 50:50", line=dict(color=TOKENS["neutral"], width=2, dash="dash")))
            fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["volume_proxy_30_70"], name="Proxy volume 30:70", line=dict(color="#6B7280", width=1.5, dash="dot")))
            fig_d.add_trace(go.Scatter(x=merged["year"], y=merged["volume_proxy_70_30"], name="Proxy volume 70:30", line=dict(color="#9CA3AF", width=1.5, dash="dot")))
            style_plotly(fig_d, height=400)
            fig_d.update_layout(xaxis_title=None, yaxis_title=f"Indeks (Basis {base_year} = 100)", margin=dict(l=30, r=18, t=14, b=52))
            with st.container(border=True):
                render_card_header(
                    "Decomposition",
                    "Dekomposisi Harga vs Volume (khusus Fuels)",
                    "Indeks harga proxy 50:50 Brent & Batu bara beserta sensitivitas 30:70 dan 70:30, seluruhnya dibasiskan ke tahun perdagangan pertama.",
                    view_type="Tren & Detail",
                    icon_name="trending-up",
                )
                st.plotly_chart(fig_d, use_container_width=True, config={"displayModeBar": False})
                render_paginated_table(
                    merged[["year", "value_usd_thousand", "value_index", "idx_50_50", "volume_proxy_50_50", "volume_proxy_30_70", "volume_proxy_70_30"]].sort_values("year", ascending=False),
                    key_prefix="asean_fuels",
                    page_size=8,
                    in_container=False,
                )

detail_cols = [c for c in ["year", "reporter_name", "partner_name", "product_code", "export_usd_thousand", "import_usd_thousand", "trade_balance_usd_thousand"] if c in f.columns]
if not f.empty and detail_cols:
    render_paginated_table(
        f[detail_cols].sort_values(["year", "export_usd_thousand"] if "export_usd_thousand" in detail_cols else [detail_cols[0]], ascending=False),
        key_prefix="asean_detail",
        page_size=10,
        eyebrow="Trade Detail",
        title="Tabel Detail Perdagangan ASEAN",
        subtitle="Rincian transaksi ekspor, impor, dan neraca (ribu USD) sesuai filter aktif.",
        view_type="Detail Data",
        icon_name="table",
    )
