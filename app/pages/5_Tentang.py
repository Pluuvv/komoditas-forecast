"""Tentang / About page - Narasi Dataset, Model, dan Metodologi Stratum."""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
import streamlit as st

from src.config import COMMODITIES_MONTHLY
from app._loader import get_asean_trade, get_forecast_log, get_monthly_table
from app._theme import apply_theme, render_accordion_cards

st.set_page_config(page_title="Stratum - Tentang", page_icon="S", layout="wide", initial_sidebar_state="auto")

fresh = get_monthly_table("data_freshness")
latest_dt = "-"
if not fresh.empty and "last_obs_date" in fresh.columns:
    latest_dt = str(pd.to_datetime(fresh["last_obs_date"]).max().date())

apply_theme(
    title="Tentang & Dokumentasi Sistem",
    subtitle="Penjelasan naratif mengenai sumber dataset, alur pemodelan, evaluasi akurasi, dan batasan analisis pada dashboard Stratum.",
    badge_text=f"Data terakhir {latest_dt}",
)

prices = get_monthly_table("commodity_prices_monthly")
fx = get_monthly_table("fx_usdidr_monthly")
fc_live = get_forecast_log("live")
fc_back = get_forecast_log("backtest")
metrics = get_monthly_table("metrics_monthly")
if not metrics.empty and "run_date" in metrics.columns:
    metrics = metrics[metrics["run_date"] == metrics["run_date"].max()].copy()
regime_m = get_monthly_table("regime_metrics")
if not regime_m.empty and "run_date" in regime_m.columns:
    regime_m = regime_m[regime_m["run_date"] == regime_m["run_date"].max()].copy()
asean = get_asean_trade()

n_series = prices["series_id"].nunique() if not prices.empty and "series_id" in prices.columns else 0
n_price_rows = len(prices) if not prices.empty else 0
if not prices.empty and "obs_date" in prices.columns:
    p_dates = pd.to_datetime(prices["obs_date"])
    p_span = f"{p_dates.min().date()} hingga {p_dates.max().date()}"
else:
    p_span = "-"

fresh_parts = []
if not fresh.empty:
    for r in fresh.itertuples():
        dt_str = str(pd.to_datetime(r.last_obs_date).date()) if hasattr(r, "last_obs_date") else "-"
        fresh_parts.append(
            f"<b>{html.escape(str(r.commodity))}</b> memiliki data terakhir pada tanggal {dt_str} "
            f"dengan umur data {int(r.age_days)} hari"
        )
fresh_narrative = (
    ", ".join(fresh_parts[:-1]) + f", serta {fresh_parts[-1]}."
    if len(fresh_parts) > 1
    else (fresh_parts[0] + "." if fresh_parts else "Informasi pembaruan data per seri belum tersedia.")
)

missing_fx_months = 0
fx_span = "-"
if not prices.empty and not fx.empty:
    pr_dates = prices[["obs_date"]].drop_duplicates().copy()
    pr_dates["obs_date"] = pd.to_datetime(pr_dates["obs_date"])
    fx2 = fx[["obs_date", "fx_mean"]].copy()
    fx2["obs_date"] = pd.to_datetime(fx2["obs_date"])
    merged_fx = pr_dates.merge(fx2, on="obs_date", how="left")
    missing_fx_months = int(merged_fx["fx_mean"].isna().sum())
    fx_valid = fx2.dropna(subset=["fx_mean"])
    if not fx_valid.empty:
        fx_span = f"{fx_valid['obs_date'].min().date()} hingga {fx_valid['obs_date'].max().date()}"

model_list = sorted(metrics["model"].dropna().unique().tolist()) if not metrics.empty and "model" in metrics.columns else []
models_str = ", ".join(model_list) if model_list else "Naive, ARIMA, ETS, LightGBM, dan Ensemble"

live_realized_cnt = 0
if not fc_live.empty and not prices.empty:
    lv = fc_live.copy()
    lv["target_date"] = pd.to_datetime(lv["target_date"])
    pr = prices[["series_id", "obs_date", "value"]].copy()
    pr["obs_date"] = pd.to_datetime(pr["obs_date"])
    live_realized_cnt = int(lv.merge(pr, left_on=["series_id", "target_date"], right_on=["series_id", "obs_date"], how="inner").shape[0])

cov_range_txt = "-"
if not metrics.empty and "coverage_95" in metrics.columns:
    cov_vals = pd.to_numeric(metrics["coverage_95"], errors="coerce").dropna()
    if not cov_vals.empty:
        cov_range_txt = f"{cov_vals.min() * 100:.1f} persen hingga {cov_vals.max() * 100:.1f} persen"

int_method = "naive random walk"
int_level = "95 persen"
latest_vintage_txt = "-"
if not fc_live.empty:
    if "interval_method" in fc_live.columns and not fc_live["interval_method"].dropna().empty:
        int_method = str(fc_live["interval_method"].dropna().iloc[0]).replace("_", " ")
    if "interval_level" in fc_live.columns and not fc_live["interval_level"].dropna().empty:
        int_level = f"{float(fc_live['interval_level'].dropna().iloc[0]) * 100:.0f} persen"
    if "data_vintage" in fc_live.columns:
        latest_vintage_txt = str(pd.to_datetime(fc_live["data_vintage"]).max().date())

name_map = {v["series_id"]: k for k, v in COMMODITIES_MONTHLY.items()}
best_6m_parts = []
if not metrics.empty and "horizon" in metrics.columns:
    m6 = metrics[metrics["horizon"] == 6].copy()
    for sid, grp in m6.groupby("series_id"):
        cname = name_map.get(sid, sid)
        best = grp.sort_values("mae_ratio_mean").iloc[0]
        bm = str(best["model"])
        ratio = float(best["mae_ratio_mean"])
        if ratio < 1.0:
            best_6m_parts.append(f"{html.escape(cname)} menggunakan <b>{html.escape(bm)}</b> dengan rasio {ratio:.3f}")
        else:
            best_6m_parts.append(f"{html.escape(cname)} kembali ke <b>Naive</b> karena rasio terbaik {html.escape(bm)} masih {ratio:.3f}")
best_6m_narrative = (
    "Untuk proyeksi horizon 6 bulan saat ini, " + "; ".join(best_6m_parts) + "."
    if best_6m_parts
    else "Ringkasan pemilihan model per komoditas belum tersedia."
)

regime_parts = []
if not regime_m.empty and "series_id" in regime_m.columns:
    for sid, grp in regime_m.groupby("series_id"):
        cname = name_map.get(sid, sid)
        base = grp[grp["model"] == "BaselineMajority"]
        non_base = grp[grp["model"] != "BaselineMajority"].sort_values("balanced_accuracy", ascending=False)
        if not base.empty and not non_base.empty:
            bacc = float(base["balanced_accuracy"].iloc[0])
            top = non_base.iloc[0]
            tmodel = str(top["model"])
            tacc = float(top["balanced_accuracy"])
            tauc = float(top["auc"]) if pd.notna(top.get("auc")) else 0.0
            status = "berada di atas baseline mayoritas" if tacc > bacc + 0.01 else "berada sangat dekat dengan baseline mayoritas"
            regime_parts.append(
                f"pada <b>{html.escape(cname)}</b> model {html.escape(tmodel)} mencapai balanced accuracy {tacc:.3f} "
                f"dan AUC {tauc:.3f} melawan baseline {bacc:.3f} sehingga {status}"
            )
regime_narrative = (
    "Berdasarkan pengujian pembagian kronologis terbaru, " + "; ".join(regime_parts) + "."
    if regime_parts
    else "Artefak evaluasi klasifikasi regime belum tersedia."
)

asean_rows = len(asean) if not asean.empty else 0
asean_intra_rows = int((asean["is_intra_asean"] == 1).sum()) if not asean.empty and "is_intra_asean" in asean.columns else 0
asean_years = f"{int(asean['year'].min())} hingga {int(asean['year'].max())}" if not asean.empty and "year" in asean.columns else "-"

live_status_sentence = (
    f"Saat ini terdapat {live_realized_cnt} baris proyeksi live yang telah memiliki realisasi harga aktual."
    if live_realized_cnt > 0
    else "Saat ini belum terdapat realisasi untuk proyeksi live karena seluruh bulan target masih berada di masa depan dan akan terisi otomatis setelah data harga aktual bulan tersebut masuk."
)

cards = [
    {
        "eyebrow": "Bagian Pertama · Dataset Harga",
        "title": "Dataset Harga Komoditas & Kesegaran Data",
        "subtitle": f"Mencakup {n_series} komoditas utama dengan {n_price_rows:,} observasi bulanan pada rentang {p_span}.",
        "tag": f"Pembaruan {latest_dt}",
        "icon": "database",
        "open": True,
        "body_html": (
            f"<p>Dashboard Stratum bekerja secara ringan karena seluruh halaman hanya membaca tabel hasil pipeline dan cache tersimpan "
            f"tanpa melakukan proses pelatihan model secara langsung di peramban. Dataset harga bulanan mencakup enam komoditas strategis, "
            f"yaitu Batu bara Australia, Minyak sawit, Nikel, Minyak Brent, Gandum, dan Kedelai.</p>"
            f"<p style='margin-top:0.55rem;'>Berdasarkan pemantauan kesegaran data terbaru, {fresh_narrative}</p>"
        ),
    },
    {
        "eyebrow": "Bagian Kedua · Konteks Kurs",
        "title": "Peran Nilai Tukar USD/IDR sebagai Konteks Tampilan",
        "subtitle": f"Tersedia pada rentang {fx_span} dengan {missing_fx_months} bulan awal tanpa data kurs.",
        "tag": "Konteks Kurs",
        "icon": "globe",
        "body_html": (
            f"<p>Data kurs bulanan USD terhadap IDR digunakan semata-mata sebagai konteks visual untuk membantu pengguna membaca level harga "
            f"komoditas dalam satuan rupiah. Nilai tukar tersebut tidak pernah dimasukkan sebagai variabel prediktor pada model forecasting "
            f"maupun model klasifikasi risiko.</p>"
            f"<p style='margin-top:0.55rem;'>Cakupan data kurs dimulai pada rentang {html.escape(fx_span)}, sehingga masih terdapat "
            f"{missing_fx_months} bulan observasi harga historis yang tidak memiliki pasangan kurs dan secara sengaja dibiarkan kosong saat "
            f"pengguna memilih tampilan mata uang IDR.</p>"
        ),
    },
    {
        "eyebrow": "Bagian Ketiga · Forecasting",
        "title": "Pemilihan Model Forecast, Vintage & Tanggal Target",
        "subtitle": f"Membandingkan {models_str} dengan tanggal rilis data terbaru {latest_vintage_txt}.",
        "tag": "Proyeksi 1–6 Bulan",
        "icon": "trending-up",
        "body_html": (
            f"<p>Halaman Forecast membaca proyeksi masa depan secara langsung dari catatan proyeksi live menggunakan rilis data terbaru "
            f"untuk seri dan model yang dipilih, terpisah dari pengujian historis backtest. Setiap titik target bulanan dihitung maju dari "
            f"tanggal rilis data terakhir sesuai horizon satu hingga enam bulan ke depan pada awal bulan.</p>"
            f"<p style='margin-top:0.55rem;'>Dalam menentukan model bawaan secara otomatis, sistem mengevaluasi rasio kesalahan rata-rata "
            f"absolut terhadap baseline Naive pada pengujian rolling-origin. Model selain Naive hanya dipilih apabila rasio kesalahannya "
            f"terbukti lebih kecil dari satu. Apabila tidak ada algoritma yang mampu mengalahkan Naive, sistem secara transparan menetapkan "
            f"Naive sebagai pilihan bawaan. {best_6m_narrative}</p>"
        ),
    },
    {
        "eyebrow": "Bagian Keempat · Evaluasi & Interval",
        "title": "Akurasi Rasio MAE, Interval Ketidakpastian & Track Record",
        "subtitle": f"Interval nominal {int_level} memakai {int_method}; cakupan aktual per kombinasi model–seri–horizon pada artefak terbaru: {cov_range_txt}.",
        "tag": "Evaluasi Model",
        "icon": "check-circle",
        "body_html": (
            f"<p>Evaluasi performa lintas model mengukur seberapa sering dan seberapa jauh sebuah model mampu menekan kesalahan rata-rata "
            f"dibandingkan baseline Naive. Rasio kesalahan di bawah satu menunjukkan model lebih unggul dari Naive, sedangkan tingkat "
            f"kemenangan menggambarkan proporsi periode uji saat model mengalahkan baseline tersebut.</p>"
            f"<p style='margin-top:0.55rem;'>Pita interval ketidakpastian sebesar {html.escape(int_level)} dihitung menggunakan pendekatan "
            f"{html.escape(int_method)} berdasarkan data rilis {html.escape(latest_vintage_txt)}. Pada artefak backtest terbaru, cakupan "
            f"aktual per kombinasi model–seri–horizon berada di kisaran {cov_range_txt}, yang menandakan interval berfungsi sebagai gambaran rentang ketidakpastian dan "
            f"belum tentu terkalibrasi secara sempurna.</p>"
            f"<p style='margin-top:0.55rem;'>Selain itu, pencatatan performa masa lalu dipisahkan tegas antara hasil uji historis backtest "
            f"dengan track record live yang membandingkan proyeksi aktif terhadap harga aktual ketika bulan target terlewati. "
            f"{live_status_sentence}</p>"
        ),
    },
    {
        "eyebrow": "Bagian Kelima · Risiko & Regime",
        "title": "Definisi Regime Volatilitas, Klasifikasi & Interpretasi",
        "subtitle": "Aturan berbasis volatilitas rolling enam bulan melawan median ekspanding historis.",
        "tag": "Audit Risiko",
        "icon": "shield",
        "body_html": (
            f"<p>Status regime ditentukan secara transparan dari riwayat harga masing-masing komoditas. Suatu bulan dikategorikan berada pada "
            f"regime volatilitas tinggi apabila simpangan baku imbal hasil logaritmik enam bulan terakhir melampaui median ekspanding historis "
            f"dengan syarat riwayat minimal enam puluh bulan. Klasifikasi ini menggambarkan kondisi gejolak pasar dan bukan klaim hubungan "
            f"sebab akibat.</p>"
            f"<p style='margin-top:0.55rem;'>Kinerja model pendeteksi regime diukur memakai metrik ROC-AUC dan balanced accuracy pada "
            f"pembagian waktu kronologis tanpa pengacakan urutan. Koefisien pada model regresi logistik sekadar menunjukkan arah keterkaitan "
            f"statistik dari fitur jeda waktu dan statistik bergulir terhadap peluang terjadinya regime tinggi. Jika skor model hanya sedikit "
            f"melampaui baseline mayoritas, hasilnya perlu dibaca secara hati-hati sebagai indikasi awal. {regime_narrative}</p>"
        ),
    },
    {
        "eyebrow": "Bagian Keenam · Perdagangan ASEAN",
        "title": "Dataset ASEAN, Penyaringan Intra-Kawasan & Dekomposisi Fuels",
        "subtitle": f"Merekam {asean_rows:,} arus perdagangan tahun {asean_years} dengan dekomposisi khusus bahan bakar.",
        "tag": "ASEAN 2008–2023",
        "icon": "layers",
        "body_html": (
            f"<p>Dataset perdagangan internasional ASEAN bersumber dalam satuan ribu dolar Amerika Serikat dan dikonversi menjadi miliar dolar "
            f"pada ringkasan grafik agar mudah dibaca. Secara bawaan, opsi tanpa perdagangan intra-ASEAN diaktifkan untuk menyaring "
            f"{asean_intra_rows:,} baris transaksi sesama negara anggota sehingga tidak terjadi penghitungan ganda dari sisi negara pelapor "
            f"dan mitra dagang.</p>"
            f"<p style='margin-top:0.55rem;'>Analisis pemisahan antara faktor harga dan volume hanya diterapkan pada kategori bahan bakar "
            f"atau Fuels menggunakan indeks harga gabungan Minyak Brent dan Batu bara Australia dengan bobot berimbang masing-masing lima puluh "
            f"persen, disertai uji sensitivitas pada komposisi tiga puluh banding tujuh puluh dan tujuh puluh banding tiga puluh. Pendekatan "
            f"tersebut bersifat indikatif berbasis harga acuan pasar dan bukan nilai kontrak dagang maupun pengukuran volume fisik. Komoditas "
            f"sawit, gandum, dan kedelai tidak didekomposisi pada modul ini karena pengelompokan kode produk pada dataset ASEAN tidak sepadan.</p>"
        ),
    },
]

render_accordion_cards(cards)
