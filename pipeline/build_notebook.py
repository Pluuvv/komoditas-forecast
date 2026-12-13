"""Generate notebooks/EDA_dan_Modeling_Komoditas.ipynb aligned with the monthly FRED/IMF + Regime pipeline."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "notebooks" / "EDA_dan_Modeling_Komoditas.ipynb"


def md(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip().splitlines()],
    }


def code(text: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in text.strip().splitlines()],
    }


cells = [
    md("""# Stratum: Forecasting Harga Komoditas Bulanan, Klasifikasi Regime Volatilitas, dan Perdagangan ASEAN (CRISP-DM)

Notebook ini disusun untuk Google Colab dan lingkungan lokal, selaras dengan pipeline bulanan Stratum (`branch: main`):
- **6 Komoditas Bulanan FRED/IMF (2000–2026):** Batu bara Australia (`PCOALAUUSDM`), Minyak sawit (`PPOILUSDM`), Nikel (`PNICKUSDM`), Minyak Brent (`POILBREUSDM`), Gandum (`PWHEAMTUSDM`), dan Kedelai (`PSOYBUSDM`).
- **Kurs USD/IDR Bulanan:** `IDR=X` (konteks tampilan, bukan prediktor).
- **Perdagangan ASEAN (2008–2023):** World Bank WITS + OWID bebas hitungan ganda intra-ASEAN.
- **Pemodelan:** Rolling-origin forecasting (ARIMA, ETS, LightGBM, Ensemble vs Naive) & klasifikasi regime volatilitas (Random Forest, Gradient Boosting, Decision Tree, Logistic Regression)."""),

    code("""import os, sys, subprocess
from pathlib import Path

# Otomatis clone repo jika dijalankan di Google Colab
if "google.colab" in sys.modules:
    repo_dir = Path("/content/komoditas-forecast")
    if not repo_dir.exists():
        subprocess.run(
            ["git", "clone", "-b", "main", "https://github.com/Pluuvv/komoditas-forecast.git", str(repo_dir)],
            check=True,
        )
    os.chdir(repo_dir)
else:
    cwd = Path.cwd()
    if cwd.name == "notebooks":
        os.chdir(cwd.parent)

sys.path.insert(0, str(Path.cwd()))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 120
print("Working directory:", Path.cwd())"""),

    md("## 1. Data Understanding & Pemeriksaan Kualitas Data"),

    code("""prices = pd.read_csv("data/cache/commodity_prices_monthly.csv", parse_dates=["obs_date"])
fx = pd.read_csv("data/cache/fx_usdidr_monthly.csv", parse_dates=["obs_date"])
fresh = pd.read_csv("data/cache/data_freshness.csv")
asean = pd.read_csv("data/aseanstats.csv")

print("=== Ringkasan Kualitas Data Bulanan FRED/IMF ===")
print(f"Total baris       : {len(prices):,} ({prices['series_id'].nunique()} komoditas x {len(prices)//prices['series_id'].nunique()} bulan)")
print(f"Rentang tanggal   : {prices['obs_date'].min().strftime('%Y-%m')} s.d. {prices['obs_date'].max().strftime('%Y-%m')}")
print(f"Missing value     : {prices['value'].isna().sum()}")
print(f"Duplikat (id,tgl) : {prices.duplicated(subset=['series_id', 'obs_date']).sum()}")
print(f"Nilai <= 0        : {(prices['value'] <= 0).sum()}")

print("\\n=== Kurs USD/IDR Bulanan ===")
print(f"Total bulan       : {len(fx)} ({fx['obs_date'].min().strftime('%Y-%m')} s.d. {fx['obs_date'].max().strftime('%Y-%m')})")

print("\\n=== Data Perdagangan ASEAN (aseanstats.csv) ===")
intra_flag = asean["is_intra_asean"].astype(bool) if "is_intra_asean" in asean.columns else pd.Series(False, index=asean.index)
print(f"Total baris       : {len(asean):,} x {asean.shape[1]} kolom")
print(f"Baris intra-ASEAN : {int(intra_flag.sum()):,} (dikeluarkan sebagai pengaturan awal)")
print(f"Baris non-intra   : {int((~intra_flag).sum()):,}")
display(fresh)"""),

    md("## 2. Exploratory Data Analysis (EDA) Formal\nAturan keputusan musiman: jika kekuatan musiman $F_s < 0{,}30$ maka memakai **ARIMA**; jika $F_s \\ge 0{,}30$ memakai **SARIMA**."),

    code("""eda = pd.read_csv("data/cache/eda_tests.csv")
cols_eda = ["commodity", "series_id", "adf_p_level", "adf_p_diff", "seasonal_strength_fs", "arch_lm_p", "ljungbox_p_lag12", "model_decision"]
print("=== Hasil Uji Statistik EDA (Stasioneritas, Musiman Fs, Volatilitas) ===")
display(eda[cols_eda].round(4))

fig, ax = plt.subplots(figsize=(9, 4.2))
eda_s = eda.sort_values("seasonal_strength_fs", ascending=True)
bars = ax.barh(eda_s["commodity"], eda_s["seasonal_strength_fs"], color="#163A2A")
ax.axvline(0.30, color="#DC2626", linestyle="--", linewidth=1.6, label="Ambang SARIMA (Fs = 0.30)")
for b in bars:
    w = b.get_width()
    ax.text(w + 0.006, b.get_y() + b.get_height()/2, f"{w:.4f}", va="center", fontsize=9)
ax.set_xlim(0, 0.36)
ax.set_xlabel("Kekuatan Musiman (Fs)")
ax.set_title("Kekuatan Musiman (Fs) 6 Komoditas Bulanan vs Ambang SARIMA (0.30)")
ax.legend(loc="lower right")
plt.tight_layout()
plt.show()"""),

    code("""# Indeks Harga Relatif (Base 2015-01 = 100) dan Distribusi Log-Return Bulanan
base_date = pd.Timestamp("2015-01-01")
piv = prices.pivot(index="obs_date", columns="commodity", values="value").sort_index()
base_vals = piv.loc[base_date]
idx_df = (piv / base_vals) * 100.0

fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))

for col in idx_df.columns:
    axes[0].plot(idx_df.index, idx_df[col], label=col, linewidth=1.6)
axes[0].axhline(100, color="#64748B", linestyle=":", linewidth=1)
axes[0].set_title("Indeks Harga Relatif 6 Komoditas Bulanan (Base 2015-01 = 100)")
axes[0].set_xlabel("Tahun")
axes[0].set_ylabel("Indeks (2015-01 = 100)")
axes[0].legend(fontsize=8, loc="upper left")

log_ret = np.log(piv / piv.shift(1)).dropna()
melted = log_ret.melt(var_name="Komoditas", value_name="Log-Return Bulanan")
sns.boxplot(data=melted, y="Komoditas", x="Log-Return Bulanan", ax=axes[1], color="#84CC16")
axes[1].axvline(0.25, color="#DC2626", linestyle="--", linewidth=1, label="|r_t| = 0.25 (lonjakan)")
axes[1].axvline(-0.25, color="#DC2626", linestyle="--", linewidth=1)
axes[1].set_title("Distribusi Log-Return Bulanan & Penanda Lonjakan Ekstrem")
axes[1].legend(fontsize=8, loc="lower right")

plt.tight_layout()
plt.show()

spikes = (log_ret.abs() > 0.25).sum()
print("Jumlah bulan dengan lonjakan ekstrem (|log-return| > 0.25):")
print(spikes.to_string())"""),

    code("""# EDA Perdagangan ASEAN (2008-2023) Tanpa Hitungan Ganda Intra-ASEAN
asean_clean = asean[~asean["is_intra_asean"].astype(bool)].copy() if "is_intra_asean" in asean.columns else asean.copy()
trend = asean_clean.groupby("year", as_index=False)[["export_usd_thousand", "import_usd_thousand"]].sum()
trend["Ekspor ($B)"] = trend["export_usd_thousand"] / 1e6
trend["Impor ($B)"] = trend["import_usd_thousand"] / 1e6

top_p = (
    asean_clean.groupby("partner_name", as_index=False)["export_usd_thousand"]
    .sum()
    .sort_values("export_usd_thousand", ascending=False)
    .head(10)
)
top_p["Ekspor ($B)"] = top_p["export_usd_thousand"] / 1e6

fig, axes = plt.subplots(1, 2, figsize=(14, 4.6))
axes[0].plot(trend["year"], trend["Ekspor ($B)"], marker="o", label="Ekspor ($B)", color="#163A2A")
axes[0].plot(trend["year"], trend["Impor ($B)"], marker="s", label="Impor ($B)", color="#64748B")
axes[0].set_title("Tren Ekspor vs Impor ASEAN (Tanpa Intra-ASEAN, Miliar USD)")
axes[0].set_xlabel("Tahun")
axes[0].set_ylabel("Miliar USD")
axes[0].legend()

top_p_s = top_p.sort_values("Ekspor ($B)")
axes[1].barh(top_p_s["partner_name"], top_p_s["Ekspor ($B)"], color="#163A2A")
axes[1].set_title("Top 10 Mitra Tujuan Ekspor ASEAN (2008–2023)")
axes[1].set_xlabel("Total Ekspor (Miliar USD)")
plt.tight_layout()
plt.show()"""),

    md("## 3. Data Preparation & Verifikasi Bebas Data Leakage\nSeluruh fitur lag dan statistik bergulir di `src/monthly/features.py` digeser mundur dengan `shift(1)` agar informasi masa depan tidak masuk ke data latih."),

    code("""from src.monthly.features import make_monthly_frame, add_lag_features, regime_labels

coal_frame = make_monthly_frame(prices, "PCOALAUUSDM")
feat_df = add_lag_features(coal_frame)
reg_df = regime_labels(coal_frame)

print("Kolom fitur bebas leakage:", list(feat_df.columns))
print("\\nContoh 5 baris terakhir fitur (PCOALAUUSDM):")
display(feat_df.tail(5).round(4))

# Verifikasi sederhana: lag_y_1 pada baris t harus sama persis dengan harga y pada baris t-1
valid_idx = feat_df["lag_y_1"].dropna().index
check_shift = np.allclose(feat_df.loc[valid_idx, "lag_y_1"], feat_df["y"].shift(1).loc[valid_idx])
print(f"Verifikasi lag_y_1 == y_{{t-1}} (bebas leakage): {check_shift}")
print("Distribusi target regime_high (PCOALAUUSDM):", reg_df["regime_high"].dropna().value_counts().to_dict())"""),

    md("## 4. Evaluasi Peramalan Rolling-Origin (Horizon 1, 3, 6 Bulan)"),

    code("""metrics = pd.read_csv("data/cache/metrics_monthly.csv")
# Gunakan hanya run evaluasi terbaru agar gambar konsisten dengan artefak live.
metrics = metrics[metrics["run_date"] == metrics["run_date"].max()]
summary_fc = (
    metrics.groupby(["model", "horizon"], as_index=False)
    .agg(
        mae_ratio_mean=("mae_ratio_mean", "mean"),
        win_rate_vs_naive=("win_rate_vs_naive", "mean"),
        coverage_95=("coverage_95", "mean"),
    )
    .sort_values(["model", "horizon"])
)
print("=== Rata-rata Evaluasi Rolling-Origin Lintas 6 Komoditas ===")
display(summary_fc.round(4))

fig, ax = plt.subplots(figsize=(9.5, 4.6))
plot_m = summary_fc[summary_fc["model"] != "Naive"]
sns.barplot(data=plot_m, x="horizon", y="mae_ratio_mean", hue="model", ax=ax)
ax.axhline(1.0, color="#DC2626", linestyle="--", linewidth=1.5, label="Baseline Naive (1.00)")
ax.set_title("Rata-rata Rasio MAE terhadap Naive per Horizon (Lebih Rendah = Lebih Baik)")
ax.set_xlabel("Horizon Peramalan (Bulan)")
ax.set_ylabel("Rasio MAE / Naive")
ax.legend(title="Model", bbox_to_anchor=(1.02, 1), loc="upper left")
plt.tight_layout()
plt.show()"""),

    code("""# Visualisasi Proyeksi Live (1-6 Bulan) dengan Pita Interval 95% (nominal)
flog = pd.read_csv("data/cache/forecast_log.csv", parse_dates=["target_date", "data_vintage"])
live = flog[flog["kind"] == "live"].copy()

fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))
for ax, (sid, label) in zip(axes, [("PCOALAUUSDM", "Batu bara Australia (ARIMA)"), ("PPOILUSDM", "Minyak sawit (ARIMA)")]):
    hist = prices[prices["series_id"] == sid].sort_values("obs_date").tail(36)
    sub = live[(live["series_id"] == sid) & (live["model"] == "ARIMA")]
    latest_v = sub["data_vintage"].max()
    sub = sub[sub["data_vintage"] == latest_v].sort_values("horizon")

    ax.plot(hist["obs_date"], hist["value"], label="Aktual (36 bln)", color="#163A2A", linewidth=1.8)
    ax.plot(sub["target_date"], sub["yhat"], label="Forecast ARIMA", color="#84CC16", marker="o", linewidth=2)
    ax.fill_between(sub["target_date"], sub["lower"], sub["upper"], color="#84CC16", alpha=0.22, label="Interval 95%")
    ax.set_title(f"{label} — Vintage {latest_v.strftime('%Y-%m-%d')}")
    ax.set_xlabel("Tanggal")
    ax.set_ylabel("Harga (USD)")
    ax.legend(fontsize=8)

plt.tight_layout()
plt.show()"""),

    md("## 5. Evaluasi Klasifikasi Regime Volatilitas (Split Kronologis 80/20)"),

    code("""reg_m = pd.read_csv("data/cache/regime_metrics.csv")
# Gunakan hanya run evaluasi terbaru agar gambar konsisten dengan artefak live.
reg_m = reg_m[reg_m["run_date"] == reg_m["run_date"].max()]
reg_summary = (
    reg_m.groupby("model", as_index=False)[["auc", "balanced_accuracy"]]
    .mean()
    .sort_values("auc", ascending=False)
)
print("=== Rata-rata Metrik Klasifikasi Regime Volatilitas Lintas 6 Komoditas ===")
display(reg_summary.round(4))

best_per_c = (
    reg_m[reg_m["model"] != "BaselineMajority"]
    .sort_values("balanced_accuracy", ascending=False)
    .groupby("commodity", as_index=False)
    .first()[["commodity", "model", "auc", "balanced_accuracy"]]
    .sort_values("balanced_accuracy", ascending=False)
)
print("\\n=== Model Terbaik per Komoditas ===")
display(best_per_c.round(4))

fig, ax = plt.subplots(figsize=(9, 4.4))
reg_plot = reg_summary.melt(id_vars="model", value_vars=["auc", "balanced_accuracy"], var_name="Metrik", value_name="Skor")
sns.barplot(data=reg_plot, x="model", y="Skor", hue="Metrik", ax=ax, palette=["#163A2A", "#84CC16"])
ax.axhline(0.50, color="#DC2626", linestyle="--", linewidth=1.2, label="Acak / Baseline (0.50)")
ax.set_ylim(0, 1.0)
ax.set_title("Perbandingan ROC-AUC & Balanced Accuracy Klasifikasi Regime Volatilitas")
ax.set_xlabel("Model")
ax.set_ylabel("Skor")
ax.tick_params(axis="x", rotation=15)
ax.legend(loc="lower right")
plt.tight_layout()
plt.show()"""),

    code("""# Interpretabilitas Fitur: Rata-rata Koefisien Absolut Logistic Regression
coefs = pd.read_csv("data/cache/regime_lr_coefs.csv")
# Gunakan hanya run evaluasi terbaru agar gambar konsisten dengan artefak live.
coefs = coefs[coefs["run_date"] == coefs["run_date"].max()]
top_c = (
    coefs.assign(abs_coef=coefs["coef"].abs())
    .groupby("feature", as_index=False)["abs_coef"]
    .mean()
    .sort_values("abs_coef", ascending=True)
    .tail(10)
)

fig, ax = plt.subplots(figsize=(8.5, 4.2))
ax.barh(top_c["feature"], top_c["abs_coef"], color="#163A2A")
ax.set_title("Top 10 Fitur Terpenting pada Klasifikasi Regime Volatilitas (|Koefisien| LR)")
ax.set_xlabel("Rata-rata |Koefisien| Lintas 6 Komoditas")
plt.tight_layout()
plt.show()"""),

    md("""## 6. Kesimpulan
1. Keenam komoditas bulanan FRED/IMF (2000–2026) memiliki kekuatan musiman $F_s < 0{,}30$, sehingga pemodelan deret waktu memakai **ARIMA**.
2. Pada evaluasi *rolling-origin*, **ARIMA** paling stabil dan unggul tipis atas Naive pada horizon 1 bulan (rasio MAE `0,9924`; *win-rate* `59,72%`) dan 3 bulan (rasio MAE `0,9694`; *win-rate* `56,94%`).
3. Klasifikasi **regime volatilitas** jauh lebih informatif daripada menebak arah harga harian: **Random Forest** meraih rata-rata ROC-AUC `0,8075` dan Balanced Accuracy `0,6872`.
4. Analisis perdagangan ASEAN mengeluarkan `4.870` baris intra-ASEAN untuk menghindari penghitungan ganda."""),
]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Wrote {OUT} ({len(cells)} cells)")
