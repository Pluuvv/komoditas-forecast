# 🌿 KomoditasWatch — ASEAN Commodity Forecasting & Trade Analytics

> **Proyek Tugas Akhir Data Science (CRISP-DM)**  
> *Forecasting Harga Komoditas Global • Klasifikasi Arah Harga Harian • Eksplorasi Perdagangan Mineral & Batu Bara 10 Negara ASEAN*

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.38+-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI/CD-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![CRISP-DM](https://img.shields.io/badge/Methodology-CRISP--DM-orange)](https://en.wikipedia.org/wiki/Cross-industry_standard_process_for_data_mining)

---

## 🎯 Ringkasan Eksekutif

| Aspek | Detail |
|-------|--------|
| **Tujuan** | Forecasting harga 5 komoditas strategis + klasifikasi arah harian (Naik/Turun) + analisis perdagangan ASEAN |
| **Metodologi** | CRISP-DM (Business Understanding → Data Understanding → Data Preparation → Modeling → Evaluation → Deployment) |
| **Data Source** | `yfinance` (21.000+ baris harian, 2010–sekarang) + World Bank WITS / UN Comtrade (59.924 baris, 2008–2023) |
| **Komoditas** | Gold (GC=F), Crude Oil WTI (CL=F), Copper (HG=F), Natural Gas (NG=F), Soybean Oil (ZL=F) + USD/IDR (IDR=X) |
| **Model Forecast** | 6 model: Naive, SARIMA, Prophet/Holt, RandomForest, XGBoost, LightGBM |
| **Model Classifier** | 5 model: LogisticRegression, DecisionTree, RandomForest, GradientBoosting, XGBoost |
| **Evaluasi** | Chronological Rolling CV (5-fold, 14 hari/fold) → MAE, RMSE, MAPE, MASE |
| **Deployment** | Streamlit Dashboard (multi-page) + GitHub Actions Cron (Senin–Jumat 08:00 WIB) + Neon Postgres (opsional) |

---

## 🏗️ Arsitektur Sistem

```mermaid
flowchart TB
    subgraph DATA["📥 Data Sources"]
        YF["yfinance\n5 Komoditas + USD/IDR"]
        WITS["World Bank WITS / ASEAN Trade CSV"]
    end

    subgraph PIPE["⚙️ Pipeline Python (src/ + pipeline/run_daily.py)"]
        ING["1. Ingest\nload_prices() & load_fx()"]
        FEAT["2. Feature Engineering\nLag, Rolling, RSI, MACD, FX\n🔒 Zero Leakage"]
        FCST["3. Forecasting\n6 Models → 14-day Horizon\n+ 95% Confidence Intervals"]
        EVAL["4. Evaluation\nChronological Rolling CV\nMAE, RMSE, MAPE, MASE"]
        CLF["5. Direction Classifier\n5 Models → Next-Day Up/Down\nTrain/Test 80/20 Chronological"]
    end

    subgraph STORE["💾 Storage"]
        CACHE["Local CSV Cache\ndata/cache/*.csv"]
        NEON["Neon Postgres\n(Optional, via DATABASE_URL)"]
    end

    subgraph AUTO["🤖 Automation"]
        GH["GitHub Actions Cron\nMon-Fri 01:00 UTC (08:00 WIB)"]
    end

    subgraph DASH["📊 Streamlit Dashboard (app/)"]
        HOME["Home / Executive Overview"]
        FCST_PG["1_Forecast.py\n14-day Projections"]
        CMP_PG["2_Model_Comparison.py\nRolling CV Metrics"]
        CLF_PG["3_Direction_Classifier.py\nConfusion Matrix, Overfitting Check"]
        ASEAN_PG["4_ASEANstats.py\nBilateral Trade Explorer"]
    end

    YF --> ING
    WITS --> ING
    ING --> FEAT
    FEAT --> FCST
    FEAT --> EVAL
    FEAT --> CLF
    FCST --> STORE
    EVAL --> STORE
    CLF --> STORE
    STORE --> DASH
    GH --> PIPE
```

---

## 📂 Struktur Repository

```
komoditas-forecast/
├── 📁 app/                          # Streamlit Dashboard (Multi-Page)
│   ├── Home.py                      # Executive Overview & KPI Cards
│   ├── _loader.py                   # Unified data loader (Cache + DB)
│   ├── _theme.py                    # Custom CSS Theme (Forest/Cream)
│   └── 📁 pages/
│       ├── 1_Forecast.py            # 14-day Forecast + Confidence Intervals
│       ├── 2_Model_Comparison.py    # Rolling CV Metrics (MAE, RMSE, MAPE, MASE)
│       ├── 3_Direction_Classifier.py# Confusion Matrix, Feature Importance, Overfitting
│       └── 4_ASEANstats.py          # ASEAN Mineral & Coal Trade Explorer
│
├── 📁 src/                          # 🔑 Single Source of Truth (Core Modules)
│   ├── __init__.py
│   ├── config.py                    # Central Config: Tickers, Horizons, Model Lists
│   ├── data.py                      # Ingestion: yfinance + ASEAN CSV
│   ├── features.py                  # Leak-Free Feature Engineering
│   ├── evaluate.py                  # Chronological Rolling CV + Metrics (MASE, etc.)
│   ├── classifier.py                # Direction Classification Pipeline
│   ├── db.py                        # Storage Abstraction: CSV Cache ↔ Neon Postgres
│   └── 📁 models/
│       ├── _ml_base.py              # Base Class for ML Forecasters
│       ├── naive.py                 # Naive (Last Value) Baseline
│       ├── sarima.py                # SARIMA (statsmodels)
│       ├── prophet_m.py             # Prophet / Holt Fallback
│       ├── rf.py                    # RandomForestRegressor
│       ├── xgb.py                   # XGBoostRegressor
│       └── lgbm.py                  # LightGBMRegressor
│
├── 📁 pipeline/                     # Automation & Notebook Builder
│   ├── run_daily.py                 # 🎬 Daily Pipeline: Ingest → Evaluate → Forecast → Classify → Persist
│   ├── test_tickers.py              # ✅ Quick yfinance Ticker Verification
│   └── build_notebook.py            # 📓 Auto-generates EDA_dan_Modeling_Komoditas.ipynb
│
├── 📁 notebooks/
│   └── EDA_dan_Modeling_Komoditas.ipynb  # Full CRISP-DM Analysis (Auto-generated)
│
├── 📁 data/
│   ├── aseanstats.csv               # ASEAN Mineral & Coal Bilateral Trade (2008–2023, 59,924 rows)
│   └── 📁 cache/                    # Local CSV Fallback (Auto-committed by GH Actions)
│       ├── prices.csv
│       ├── fx_usdidr.csv
│       ├── forecasts.csv
│       ├── metrics.csv
│       ├── clf_metrics.csv
│       └── feature_importance.csv
│
├── 📁 tests/
│   └── test_contracts.py            # Contract, Leakage & Regression Tests
│
├── 📁 .github/workflows/
│   └── daily.yml                    # GitHub Actions: Cron Mon-Fri + Manual Dispatch
│
├── requirements.txt
├── .env.example                     # Template for LOCAL Neon Postgres
├── .streamlit/secrets.toml.example  # Template for Streamlit Cloud
└── README.md
```

---

## ⚡ Quick Start

### 1️⃣ Prasyarat
- **Python 3.11+** (disarankan via `venv` atau `conda`)
- **Git** (untuk clone & push cache updates)

### 2️⃣ Instalasi
```bash
# Clone repository
git clone https://github.com/Pluuvv/komoditas-forecast.git
cd komoditas-forecast

# Buat & aktifkan virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3️⃣ Verifikasi Ticker (Opsional tapi Disarankan)
```bash
python pipeline/test_tickers.py
```
Output contoh:
```text
Testing yfinance tickers since 2010-01-01...

  [OK] Gold                (GC=F)  :  3,782 rows | 2010-01-04 -> 2026-12-06 | Last: 2,645.30
  [OK] Crude Oil (WTI)     (CL=F)  :  3,981 rows | 2010-01-04 -> 2026-12-06 | Last: 68.45
  [OK] Copper              (HG=F)  :  3,981 rows | 2010-01-04 -> 2026-12-06 | Last: 4.12
  [OK] Natural Gas         (NG=F)  :  3,981 rows | 2010-01-04 -> 2026-12-06 | Last: 3.21
  [OK] Soybean Oil         (ZL=F)  :  3,981 rows | 2010-01-04 -> 2026-12-06 | Last: 48.23
  [OK] USD/IDR FX          (IDR=X) :  3,981 rows | 2010-01-04 -> 2026-12-06 | Last: 15,842.50

Total combined commodity rows: 19,706
```

### 4️⃣ Jalankan Pipeline Harian (Generate Cache)
```bash
python pipeline/run_daily.py
```
Pipeline akan:
1. **Ingest** data terbaru dari yfinance + merge dengan cache lokal
2. **Evaluate** 6 model forecasting via 5-Fold Chronological Rolling CV
3. **Forecast** 14 hari ke depan dengan 95% Confidence Interval
4. **Train & Evaluate** 5 Direction Classifier (Split 80/20 Kronologis)
5. **Persist** hasil ke `data/cache/*.csv` (dan Neon Postgres jika `DATABASE_URL` diset)

Output contoh:
```text
=== Running Daily Commodity Pipeline (2026-12-08) ===
Loaded 24,971 total commodity price rows + 3,981 USD/IDR FX rows.

--- Processing: Gold (3,782 trading days) ---
  Forecast CV Metrics (sorted by RMSE):
   model    MAE   RMSE   MAPE   MASE
  Prophet 0.1888 0.2146 6.2141 2.0559
    Naive 0.1856 0.2224 5.9644 2.0209
   SARIMA 0.1880 0.2250 6.0407 2.0471
LightGBM 0.1867 0.2252 6.0223 2.0330
  RandomForest 0.1977 0.2365 6.3670 2.1529
     XGBoost 0.2004 0.2420 6.5297 2.1818
  Direction Classifier (Test Set):
             model  accuracy  precision  recall     f1  roc_auc
LogisticRegression    0.5166     0.5307  0.4429 0.4828   0.5275
           XGBoost    0.4727     0.4824  0.4779 0.4801   0.4806
  GradientBoosting    0.4869     0.4962  0.4545 0.4745   0.5093
      RandomForest    0.4941     0.5045  0.3939 0.4424   0.5111
      DecisionTree    0.4762     0.4771  0.2914 0.3618   0.4987

... (repeated for 4 other commodities) ...

=== Pipeline Completed in 159.7s ===
Saved: prices=24,971, forecasts=420, metrics=30, clf_metrics=25
```

### 5️⃣ Buka Dashboard Streamlit
```bash
streamlit run app/Home.py
```
Akses di browser: **http://localhost:8501**

---

## 🗄️ Konfigurasi Database (Opsional: Neon Postgres)

Sistem mendukung **dual-mode storage**: Local CSV Cache (default) + Neon Postgres (production).

### Untuk Development Lokal
```bash
cp .env.example .env
# Edit .env dan isi DATABASE_URL dari Neon
# Contoh: postgresql://user:pass@ep-xxx.us-east-1.aws.neon.tech/dbname?sslmode=require
```

### Untuk Streamlit Community Cloud
1. Buat file `.streamlit/secrets.toml` dari template:
   ```bash
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
2. Isi `DATABASE_URL` di `.streamlit/secrets.toml`
3. Deploy ke Streamlit Cloud → Settings → Secrets → Paste konten `secrets.toml`

### Untuk GitHub Actions
1. Buka **Repository Settings → Secrets and variables → Actions**
2. Tambahkan **New repository secret**:
   - Name: `DATABASE_URL`
   - Value: Connection string Neon Postgres Anda

> **Catatan**: Jika `DATABASE_URL` **tidak diset**, pipeline otomatis menggunakan fallback `data/cache/*.csv`. File cache ini di-commit otomatis oleh GitHub Actions setiap hari kerja.

---

## 📊 Dashboard Pages Overview

| Halaman | Fitur Utama |
|---------|-------------|
| **🏠 Home / Executive Overview** | KPI Cards 5 Komoditas (Harga, Δ%), Tren Relatif Multi-Komoditas (Indeks Base=100), 4 Shortcut Cards ke sub-modul |
| **📈 1_Forecast.py** | Proyeksi 14 hari × 6 Model × 5 Komoditas, Confidence Interval 95%, Tabel Ringkasan, Download CSV |
| **📊 2_Model_Comparison.py** | Rolling CV Metrics (MAE, RMSE, MAPE, MASE), Heatmap Performa per Komoditas, Best Model Leaderboard |
| **🎯 3_Direction_Classifier.py** | Confusion Matrix, Train vs Test Accuracy (Overfitting Check), Feature Importance (RandomForest), ROC-AUC |
| **🌏 4_ASEANstats.py** | Eksplorasi Perdagangan Bilateral Mineral & Batu Bara 10 Negara ASEAN (2008–2023), Sankey/Chord Diagram, Trade Balance |

---

## 🔬 Metodologi & Detail Teknis

### 🎯 Leak-Free Feature Engineering (`src/features.py`)
Semua fitur **strictly past-only** — tidak ada *look-ahead bias*:
- **Forecasting**: Lag (1,2,3,5,10,20), Rolling Mean/Std (5,20), Returns (1,5,20), MA Ratio, Calendar, FX Lagged
- **Classification**: Returns (1,2,5,10,20), MA Distance (5,10,20,50), Volatility, **RSI-14**, **MACD**, Calendar, FX Features
- **Target Classifier**: `target_up = 1` jika `close[t+1] > close[t]` (prediksi arah besok)

### 📐 Evaluasi Forecasting: Chronological Rolling CV (`src/evaluate.py`)
- **Expanding Window**: Train set grows, Test set fixed 14 hari (non-overlapping)
- **5 Folds** di akhir deret waktu (most recent data)
- **Metrik**: MAE, RMSE, MAPE, **MASE** (Mean Absolute Scaled Error — scale-free, bandingkan ke Naive in-sample)
- **Contract**: `evaluate_all(series) → DataFrame[model, MAE, RMSE, MAPE, MASE]` sorted by RMSE

### 🎯 Direction Classification (`src/classifier.py`)
- **Split**: 80% Train (data lama) / 20% Test (data terbaru) — **tanpa shuffle**, kronologis murni
- **Model**: 3 dari materi kuliah (LogisticRegression, DecisionTree, RandomForest, GradientBoosting) + 1 eksternal (XGBoost)
- **Output**: Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix, Train Accuracy (untuk cek overfitting), Feature Importance

### 🤖 Model Forecasting (`src/models/`)
| Model | Library | Karakteristik |
|-------|---------|---------------|
| **Naive** | Custom | Baseline: `yhat[t] = y[t-1]` |
| **SARIMA** | `statsmodels` | Seasonal ARIMA auto-order |
| **Prophet/Holt** | `prophet` / `statsmodels` | Prophet dengan fallback Holt Linear Trend |
| **RandomForest** | `sklearn` | 300 estimators, max_depth=8 |
| **XGBoost** | `xgboost` | 400 rounds, early stopping |
| **LightGBM** | `lightgbm` | 400 rounds, early stopping, leaf-wise |

> **Temuan Kunci**: Pada data harga komoditas harian (near random walk), **Naive & SARIMA sering unggul** atas tree/boosting kompleks — konsisten dengan *Efficient Market Hypothesis*.

---

## 🧪 Testing & Quality Assurance

```bash
# Jalankan contract, leakage & regression tests
python -m pytest tests/test_contracts.py -v
```

Test coverage mencakup:
- ✅ **Schema Contracts**: Output shape & kolom wajib dari setiap modul
- ✅ **Anti-Leakage**: Verifikasi `lag_1` ≠ `close[t]`, fitur hanya pakai data ≤ t
- ✅ **Chronological Split**: Train dates < Test dates, no shuffle
- ✅ **Metric Bounds**: MAE, RMSE, MAPE, MASE non-negatif; Accuracy ∈ [0,1]
- ✅ **Forecast Horizon**: Panjang forecast = `FORECAST_HORIZON` (14 hari)

---

## 🤖 Otomatisasi GitHub Actions (`.github/workflows/daily.yml`)

```yaml
on:
  schedule:
    - cron: "0 1 * * 1-5"   # 01:00 UTC = 08:00 WIB, Senin–Jumat
  workflow_dispatch:         # Manual trigger via Actions tab
```

**Flow**:
1. Checkout repo + Setup Python 3.11 + Cache pip
2. Install `requirements.txt`
3. Run `python pipeline/run_daily.py` (dengan `DATABASE_URL` dari Secrets)
4. Commit & Push updated `data/cache/*.csv` (fallback storage)

> **Manual Run**: Buka tab **Actions** → **Daily Commodity Forecast Pipeline** → **Run workflow**

---

## 📓 Notebook CRISP-DM (Auto-Generated)

Notebook `notebooks/EDA_dan_Modeling_Komoditas.ipynb` **dibangun otomatis** via `pipeline/build_notebook.py` menggunakan `nbformat`.

```bash
# Regenerate notebook (setelah update src/)
python pipeline/build_notebook.py
```

**Isi Notebook (6 Bab CRISP-DM)**:
1. **Business & Data Understanding** — 5 Komoditas + FX + ASEAN Trade
2. **EDA** — Tren Relatif, Return Distribution, Korelasi, ASEAN Trade Balance
3. **Data Preparation & Anti-Leakage Verification** — Assert `lag_1 == prev_close`
4. **Forecasting Evaluation** — Rolling CV Metrics, Best Model per Komoditas, Forecast Plot
5. **Direction Classification** — Confusion Matrix, Overfitting Check, Feature Importance
6. **Kesimpulan & Keterkaitan Materi Kuliah**

> **Single Source of Truth**: Notebook mengimpor **langsung dari `src/`** — identik dengan pipeline harian & dashboard.

---

## 🎨 Tema & UI Customization

Dashboard menggunakan **Custom CSS Theme** (`app/_theme.py`):
- **Palette**: Forest Green (`#1b5e20`), Cream (`#fdf6e3`), Accent Teal (`#00695c`)
- **Components**: KPI Cards, Hero Cards, Panels, Status Badges, Sidebar
- **Plotly Styling**: Unified template via `style_plotly()` — font Inter, grid subtle, hover unified

---

## 📦 Requirements (Ringkas)

```text
# Core
pandas, numpy, scipy
yfinance
streamlit, plotly

# Forecasting
statsmodels, prophet, cmdstanpy
scikit-learn, xgboost, lightgbm

# Database
sqlalchemy, psycopg2-binary, python-dotenv

# Notebook Builder
nbformat, jupyter

# Testing
pytest
```

Full list: [`requirements.txt`](requirements.txt)

---

## 🛣️ Roadmap & Ide Pengembangan

- [ ] **Multi-horizon Forecast**: 1D, 7D, 30D, 90D horizons
- [ ] **Ensemble Forecasting**: Weighted average by CV-MASE
- [ ] **Regime Detection**: HMM / Markov Switching untuk volatility regimes
- [ ] **Alternative Data**: Satellite imagery (crop), Shipping AIS (oil), Google Trends
- [ ] **Backtesting Framework**: Walk-forward dengan transaction costs
- [ ] **Alert System**: Telegram/Email notification saat signal klasifikasi kuat
- [ ] **API Layer**: FastAPI untuk serve forecast & metrics sebagai REST endpoint

---

## 🤝 Kontribusi

1. Fork repository
2. Buat branch fitur: `git checkout -b feature/nama-fitur`
3. Commit perubahan: `git commit -m "feat: deskripsi singkat"`
4. Push ke branch: `git push origin feature/nama-fitur`
5. Buat **Pull Request**

> **Conventional Commits** disarankan: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`

---

## 📄 Lisensi

Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for more information.

---

## 🙏 Acknowledgments

- **yfinance** — Free Yahoo Finance API wrapper
- **Streamlit** — Rapid data app framework
- **Prophet / statsmodels / scikit-learn / XGBoost / LightGBM** — Modeling libraries
- **Neon** — Serverless Postgres untuk cloud storage
- **GitHub Actions** — Free CI/CD untuk open source
- **World Bank WITS / UN Comtrade** — ASEAN Trade Data
- **Dosen & Teman Sekelas** — Dukungan & Diskusi Materi Data Science

---

## 📞 Kontak

**Yanu** — Mahasiswa Data Science, Semester 5  
📧 Email: *via GitHub Profile*  
🔗 Repository: [github.com/Pluuvv/komoditas-forecast](https://github.com/Pluuvv/komoditas-forecast)

---

> **Dibangun dengan ❤️ menggunakan Python, Streamlit, & CRISP-DM Methodology**  
> *Proyek UAS Data Science — "Dari Data Menuju Wawasan, Dari Wawasan Menuju Keputusan"*