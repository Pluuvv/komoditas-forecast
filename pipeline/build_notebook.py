"""Build notebooks/EDA_dan_Modeling_Komoditas.ipynb using nbformat (single source of truth via src/)."""

import os
import nbformat as nbf

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB_DIR = os.path.join(ROOT_DIR, "notebooks")
os.makedirs(NB_DIR, exist_ok=True)
NB_PATH = os.path.join(NB_DIR, "EDA_dan_Modeling_Komoditas.ipynb")

nb = nbf.v4.new_notebook()
cells = []


def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))


def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip()))


md("""
# Analisis Data Science (CRISP-DM): Forecasting Harga Komoditas, Klasifikasi Arah Harga, & Perdagangan ASEAN

Notebook ini menggunakan modul **`src/`** yang **sama persis** dengan pipeline harian (`pipeline/run_daily.py`) dan Dashboard Streamlit (`app/`), sehingga seluruh metrik, split urut waktu, dan fitur dijamin 100% konsisten (*single source of truth*).

### Alur CRISP-DM
1. **Business & Data Understanding** — 5 komoditas global (`Gold`, `Crude Oil (WTI)`, `Copper`, `Natural Gas`, `Soybean Oil`) + kurs `USD/IDR` (21.275+ baris harian dari `yfinance`), serta perdagangan bilateral Mineral & Batu Bara 10 negara ASEAN (59.924 baris dari World Bank WITS / UN Comtrade).
2. **Exploratory Data Analysis (EDA)** — Tren harga, volatilitas return, outlier boxplot, korelasi lintas komoditas & kurs, serta neraca perdagangan ASEAN.
3. **Data Preparation & Verifikasi Anti-Leakage** — Fitur lag, rolling mean/std, RSI-14, MACD, dan kurs USD/IDR (murni `< t`, split strictly chronological).
4. **Forecasting (Rolling CV Urut Waktu)** — `Naive`, `SARIMA`, `Prophet/Holt`, `RandomForest`, `XGBoost`, `LightGBM` (`MAE, RMSE, MAPE, MASE`).
5. **Direction Classification (Naik=1 vs Turun=0)** — 3+ model materi kuliah (`LogisticRegression`, `DecisionTree`, `RandomForest`, `GradientBoosting`) + model luar (`XGBoost`), lengkap dengan Confusion Matrix, Overfitting Check, & Feature Importance.
""")

code("""
import json
import os
import sys
import warnings

warnings.filterwarnings("ignore")

ROOT = os.path.abspath("..") if os.path.basename(os.getcwd()) == "notebooks" else os.getcwd()
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import COMMODITIES
from src.data import load_asean_trade
from src.db import load_table
from src.features import build_classifier_dataset, build_forecast_features

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (12, 5)
print("Project Root:", ROOT)
""")

md("## 1. Data Understanding & Pemeriksaan Kualitas Data")

code("""
prices_df = load_table("prices")
fx_df = load_table("fx_usdidr")
forecasts_df = load_table("forecasts")
metrics_df = load_table("metrics")
clf_df = load_table("clf_metrics")
fi_df = load_table("feature_importance")
asean_df = load_asean_trade()

print(f"Total baris harga komoditas : {len(prices_df):,}")
print(f"Total baris kurs USD/IDR    : {len(fx_df):,}")
print(f"Total baris perdagangan ASEAN: {len(asean_df):,}")
print("\\nRentang tanggal & jumlah baris per komoditas:")
summary = prices_df.groupby("commodity").agg(
    rows=("close", "count"),
    start_date=("date", "min"),
    end_date=("date", "max"),
    mean_price=("close", "mean"),
    std_price=("close", "std"),
    min_price=("close", "min"),
    max_price=("close", "max"),
).round(2)
display(summary)
print("\\nMissing values di prices_df:", prices_df.isna().sum().to_dict())
""")

md("## 2. Exploratory Data Analysis (EDA)")

code("""
# 2.1 Tren Harga Relatif (Indeks Base = 100 sejak awal data)
piv = prices_df.pivot(index="date", columns="commodity", values="close").sort_index().ffill().dropna()
indexed = piv / piv.iloc[0] * 100

fig, ax = plt.subplots(figsize=(13, 5))
for col in indexed.columns:
    ax.plot(indexed.index, indexed[col], label=col, linewidth=1.6)
ax.set_title("Tren Harga Relatif 5 Komoditas Global (Base = 100)", fontsize=13, fontweight="bold")
ax.set_ylabel("Indeks Harga (Base = 100)")
ax.set_xlabel("Tahun")
ax.legend()
plt.tight_layout()
plt.show()
""")

code("""
# 2.2 Distribusi Daily Return & Outlier (Boxplot) + Korelasi dengan Kurs USD/IDR
returns = piv.pct_change().dropna() * 100
fx_s = fx_df.set_index("date")["fx_close"].sort_index().pct_change().dropna() * 100
corr_df = returns.join(fx_s.rename("USD/IDR"), how="inner").corr()

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
sns.boxplot(data=returns.clip(-15, 15), ax=axes[0], palette="Set2")
axes[0].set_title("Distribusi Return Harian (%) — Clipped ±15% untuk Visualisasi")
axes[0].set_ylabel("Daily Return (%)")
axes[0].tick_params(axis="x", rotation=20)

sns.heatmap(corr_df, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=axes[1])
axes[1].set_title("Korelasi Return Harian Antar Komoditas & Kurs USD/IDR")
plt.tight_layout()
plt.show()
""")

code("""
# 2.3 EDA Ringkas Perdagangan Mineral & Batu Bara ASEAN (2008-2023)
if not asean_df.empty:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    by_yr = asean_df.groupby("year")[["export_usd_thousand", "import_usd_thousand"]].sum() / 1e6
    by_yr.plot(ax=axes[0], marker="o")
    axes[0].set_title("Tren Ekspor vs Impor Mineral & Batu Bara ASEAN (Miliar USD)")
    axes[0].set_ylabel("Miliar USD")
    axes[0].legend(["Ekspor", "Impor"])

    by_ctry = (asean_df.groupby("reporter_name")["trade_balance_usd_thousand"].sum() / 1e6).sort_values()
    colors = ["#d62728" if v < 0 else "#2ca02c" for v in by_ctry.values]
    by_ctry.plot(kind="barh", ax=axes[1], color=colors)
    axes[1].set_title("Total Neraca Perdagangan Mineral & Batu Bara per Negara ASEAN ($B)")
    axes[1].set_xlabel("Miliar USD")
    plt.tight_layout()
    plt.show()
""")

md("## 3. Data Preparation & Verifikasi Bebas Data Leakage")

code("""
gold_df = prices_df[prices_df["commodity"] == "Gold"][["date", "close"]].sort_values("date").reset_index(drop=True)
fc_feat = build_forecast_features(gold_df, fx_df)
clf_feat, feat_cols = build_classifier_dataset(gold_df, fx_df)

# Verifikasi eksplisit: lag_1 di baris t HARUS sama persis dengan close di baris t-1 (tidak mengintip masa depan)
merged_check = fc_feat[["date", "close", "lag_1"]].merge(
    gold_df.assign(prev_close=gold_df["close"].shift(1))[["date", "prev_close"]],
    on="date",
    how="left",
)
max_diff = (merged_check["lag_1"] - merged_check["prev_close"]).abs().max()
assert max_diff < 1e-9, f"Leakage detected! diff={max_diff}"
print(f"[PASS] Verifikasi anti-leakage lag_1 vs prev_close: max_diff = {max_diff:.2e}")
print(f"Jumlah fitur forecasting : {fc_feat.shape[1] - 2}")
print(f"Jumlah fitur classifier  : {len(feat_cols)} -> {feat_cols}")
print(f"Distribusi target_up Gold: {clf_feat['target_up'].value_counts(normalize=True).round(3).to_dict()}")
""")

md("""
## 4. Evaluasi Forecasting (Chronological Rolling Cross-Validation)

Perbandingan 6 model (`Naive`, `SARIMA`, `Prophet/Holt`, `RandomForest`, `XGBoost`, `LightGBM`) dengan metrik **MAE, RMSE, MAPE, dan MASE** pada 5 fold kronologis (masing-masing 14 hari perdagangan).
""")

code("""
print("=== Rata-rata Metrik Forecasting Lintas 5 Komoditas ===")
agg_fc = metrics_df.groupby("model", as_index=False)[["MAE", "RMSE", "MAPE", "MASE"]].mean().sort_values("MASE")
display(agg_fc.round(4))

print("\\n=== Model Terbaik per Komoditas (RMSE Terendah) ===")
best_fc = metrics_df.sort_values("RMSE").groupby("commodity", as_index=False).first()
display(best_fc[["commodity", "model", "MAE", "RMSE", "MAPE", "MASE"]])

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
sns.barplot(data=metrics_df, x="commodity", y="MASE", hue="model", ax=axes[0])
axes[0].set_title("Perbandingan MASE per Komoditas & Model (Lebih Kecil Lebih Baik)")
axes[0].axhline(1.0, color="black", linestyle="--", linewidth=1, label="Baseline Scale")
axes[0].tick_params(axis="x", rotation=15)

# Plot Forecast 14 Hari ke depan untuk Gold (Model Terbaik vs Naive)
hist_g = gold_df.tail(90)
fc_g = forecasts_df[forecasts_df["commodity"] == "Gold"]
axes[1].plot(hist_g["date"], hist_g["close"], label="Aktual (90 Hari Terakhir)", color="#1f77b4", linewidth=2)
for m in ["Naive", "SARIMA", "XGBoost", "LightGBM"]:
    sub_m = fc_g[fc_g["model"] == m]
    if not sub_m.empty:
        axes[1].plot(sub_m["date"], sub_m["yhat"], "--o", markersize=3, label=f"Forecast: {m}")
axes[1].set_title("Forecast 14 Hari Perdagangan — Gold (GC=F)")
axes[1].set_ylabel("USD/oz")
axes[1].legend()
plt.tight_layout()
plt.show()
""")

md("""
## 5. Direction Classifier (Prediksi Arah Harga Besok: Naik=1 vs Turun=0)

Menggunakan split **80% data lama (Train) / 20% data terbaru (Test)** tanpa pengacakan, membandingkan model materi kuliah (`LogisticRegression`, `DecisionTree`, `RandomForest`, `GradientBoosting`) dan model di luar materi (`XGBoost`).
""")

code("""
print("=== Rata-rata Metrik Direction Classifier Lintas 5 Komoditas (Test Set) ===")
agg_clf = clf_df.groupby("model", as_index=False)[["accuracy", "precision", "recall", "f1", "roc_auc", "train_accuracy"]].mean()
agg_clf["overfit_gap"] = (agg_clf["train_accuracy"] - agg_clf["accuracy"]).round(4)
display(agg_clf.sort_values("f1", ascending=False).round(4))

# Visualisasi Confusion Matrix (Gold - Model F1 Tertinggi) & Train vs Test Accuracy
gold_clf = clf_df[clf_df["commodity"] == "Gold"].sort_values("f1", ascending=False).reset_index(drop=True)
best_row = gold_clf.iloc[0]
cm = np.array(json.loads(best_row["confusion_matrix"]))

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
sns.heatmap(
    cm, annot=True, fmt="d", cmap="Blues",
    xticklabels=["Pred: Turun (0)", "Pred: Naik (1)"],
    yticklabels=["Aktual: Turun (0)", "Aktual: Naik (1)"],
    ax=axes[0],
)
axes[0].set_title(f"Confusion Matrix — Gold ({best_row['model']})")

melt_acc = gold_clf.melt(id_vars="model", value_vars=["train_accuracy", "accuracy"], var_name="Split", value_name="Accuracy")
melt_acc["Split"] = melt_acc["Split"].map({"train_accuracy": "Train", "accuracy": "Test"})
sns.barplot(data=melt_acc, x="model", y="Accuracy", hue="Split", ax=axes[1], palette="Set1")
axes[1].set_title("Cek Overfitting: Train vs Test Accuracy (Gold)")
axes[1].set_ylim(0, 1.0)
axes[1].tick_params(axis="x", rotation=15)
plt.tight_layout()
plt.show()
""")

code("""
# Top 12 Feature Importance (Rata-rata Lintas Komoditas - Random Forest)
top_fi = fi_df.groupby("feature", as_index=False)["importance"].mean().sort_values("importance", ascending=False).head(12)
fig, ax = plt.subplots(figsize=(10, 5))
sns.barplot(data=top_fi, x="importance", y="feature", palette="viridis", ax=ax)
ax.set_title("Top 12 Feature Importance (Direction Classifier — Random Forest)")
plt.tight_layout()
plt.show()
""")

md("""
## 6. Kesimpulan & Keterkaitan dengan Materi Kuliah (CRISP-DM)

1. **Konsistensi Pipeline (*Single Source of Truth*)**: Seluruh proses di notebook ini memanggil modul `src/` yang sama dengan `pipeline/run_daily.py` (GitHub Actions) dan Dashboard Streamlit (`app/`).
2. **Temuan Ilmiah Forecasting**: Pada data harga komoditas harian yang mendekati *random walk*, model baseline (`Naive`) dan statistik (`SARIMA`) sering kali sangat kompetitif bahkan mengungguli model tree/boosting yang lebih kompleks. Hal ini konsisten dengan *Efficient Market Hypothesis* (EMH) dan menjadi temuan analitis yang penting.
3. **Direction Classifier & Overfitting**: Dengan split kronologis 80/20 yang bebas leakage, akurasi prediksi arah harian komoditas berada di kisaran ~50–55% (realistis untuk pasar finansial). Grafik Train vs Test memperlihatkan perbedaan kecenderungan overfitting antar model (tree lebih mudah overfit di data latih dibanding Logistic Regression yang lebih stabil).
4. **Deployment**: Dashboard Streamlit dapat dijalankan lokal (`streamlit run app/Home.py`) maupun di-deploy ke Streamlit Community Cloud, dengan dukungan update data otomatis harian via GitHub Actions dan penyimpanan opsional ke Neon Postgres.
""")

nb["cells"] = cells
with open(NB_PATH, "w", encoding="utf-8") as f:
    nbf.write(nb, f)
print(f"Notebook written to: {NB_PATH} ({len(cells)} cells)")
