# Stratum — Commodity Forecasting & ASEAN Trade Analytics

End-to-end commodity intelligence platform that ingests monthly market data, evaluates forecasting models, classifies volatility regimes, and delivers insights through an interactive Streamlit dashboard.

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)](https://stratum-commodities.streamlit.app)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-Automated_Pipeline-2088FF?logo=github-actions&logoColor=white)](.github/workflows/monthly.yml)
[![Tests](https://img.shields.io/badge/tests-20_passed-2ea44f)](tests/test_contracts.py)

**Live demo:** [stratum-commodities.streamlit.app](https://stratum-commodities.streamlit.app)

---

## Overview

Stratum tracks six strategically relevant commodities for Indonesia and ASEAN, produces 1–6 month price forecasts, evaluates model reliability against a naive baseline, and monitors volatility regimes. It also includes an ASEAN minerals & coal trade explorer built on bilateral trade data.

### Key Capabilities

- **Monthly forecasting (1–6 months):** Naive, ARIMA, ETS, LightGBM, and an Ensemble model with nominal 95% prediction intervals.
- **Rolling-origin evaluation:** MAE ratio vs. naive baseline, 95% interval coverage, and win rate across horizons.
- **Volatility regime classification:** Baseline, Logistic Regression, Decision Tree, Random Forest, and Gradient Boosting with AUC/balanced-accuracy reporting and interpretable coefficients.
- **ASEAN trade analytics:** Bilateral minerals & coal trade exploration for 10 ASEAN reporters (2008–2023).
- **Automated data pipeline:** Scheduled GitHub Actions workflow ingests data, refreshes forecasts/evaluation artifacts, and commits cache updates.
- **Reproducible analysis:** Jupyter notebook generated from the same pipeline logic and backed by cached artifacts.

## Data

| Dataset | Source | Coverage | Details |
|---|---|---:|---|
| Commodity prices (monthly) | FRED / IMF primary commodity series | 2000-01 to 2026-10 | 6 series, 1,932 rows |
| USD/IDR FX (monthly) | Yahoo Finance (`IDR=X`, aggregated monthly) | 2001-06 to 2026-12 | 301 rows |
| ASEAN minerals & coal trade | ASEANstats / bilateral trade dataset | 2008–2023 | 59,924 rows, 10 ASEAN reporters |

### Commodities

| Commodity | Series ID | Basket | Unit |
|---|---|---|---|
| Australian Coal | `PCOALAUUSDM` | Revenue | USD/ton |
| Palm Oil | `PPOILUSDM` | Revenue | USD/ton |
| Nickel | `PNICKUSDM` | Revenue | USD/ton |
| Brent Crude Oil | `POILBREUSDM` | Cost | USD/barrel |
| Wheat | `PWHEAMTUSDM` | Cost | USD/ton |
| Soybean | `PSOYBUSDM` | Cost | USD/ton |

## Dashboard

The Streamlit app (`app/Home.py`) is organized into five pages:

| Page | Purpose |
|---|---|
| **Executive Overview** | KPI summary, latest prices, relative trends, and quick navigation |
| **Forecast** | 1–6 month projections with uncertainty intervals and live-vs-actual tracking |
| **Model Accuracy** | Rolling-origin comparison vs. naive baseline (MAE ratio, coverage, win rate) |
| **Risk & Regime** | Volatility regime monitor, rolling volatility, drawdown, and model diagnostics |
| **ASEAN & Komoditas** | ASEAN minerals/coal trade explorer and commodity context |

## Project Structure

```text
.
├── app/                        # Streamlit dashboard
│   ├── Home.py                 # Executive overview
│   ├── pages/                  # Forecast, accuracy, risk/regime, ASEAN, about
│   ├── _loader.py              # Cached data access (DB/CSV fallback)
│   └── _theme.py               # Shared UI theme
├── src/                        # Core logic
│   ├── config.py               # Series config, paths, constants
│   ├── data.py / data_monthly.py
│   ├── features.py             # Feature engineering
│   ├── monthly/                # Monthly features, models, evaluation
│   ├── models/                 # Model implementations
│   ├── db.py / db_monthly.py   # Storage abstraction (Neon Postgres + CSV fallback)
│   └── monthly_analytics.py    # Regime/volatility/drawdown analytics
├── pipeline/                   # Runnable pipelines
│   ├── run_monthly.py          # Ingest + freshness + live naive forecast log
│   ├── run_b2_eda.py           # EDA/statistical checks
│   ├── run_b2_monthly_eval.py  # Rolling-origin evaluation + backtest/live forecasts
│   └── build_notebook.py       # Reproducible notebook builder
├── notebooks/
│   └── EDA_dan_Modeling_Komoditas.ipynb
├── data/
│   ├── aseanstats.csv
│   └── cache/                  # Pipeline artifacts (CSV fallback / reproducibility)
├── tests/
│   └── test_contracts.py       # Data/pipeline contract tests
├── docs/                       # Audit and evaluation notes
└── .github/workflows/          # Scheduled pipeline automation
```

## Getting Started

### Prerequisites

- Python 3.11+

### Installation

```bash
git clone https://github.com/Pluuvv/komoditas-forecast.git
cd komoditas-forecast

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

### Run the Dashboard

```bash
streamlit run app/Home.py
```

The app reads from local CSV artifacts in `data/cache/` by default, so it can run without database credentials.

### Run the Pipeline

```bash
# Install pipeline/training dependencies
pip install -r requirements-pipeline.txt

# 1) Ingest monthly prices + FX and refresh freshness/revisions
python pipeline/run_monthly.py

# 2) Run EDA/statistical checks
python pipeline/run_b2_eda.py

# 3) Run rolling-origin evaluation and generate forecast artifacts
python pipeline/run_b2_monthly_eval.py
```

### Run Tests

```bash
pip install -r requirements-pipeline.txt
pytest tests -q
```

## Modeling Notes

- **Forecasting models:** Naive, ARIMA, ETS, LightGBM, Ensemble (`src/monthly/models.py`).
- **Evaluation design:** Rolling-origin, chronological splits (no shuffling) with horizon-level metrics.
- **Primary comparison:** MAE ratio vs. naive baseline (`< 1.0` means better than naive).
- **Uncertainty:** Forecast intervals are reported as nominal 95% intervals.
- **Regime labels:** Volatility regimes are derived from rolling realized volatility and evaluated with walk-forward style splits.

## Storage & Deployment

- **Storage abstraction:** The app/pipeline can read/write Neon Postgres when `DATABASE_URL` is configured, and automatically fall back to CSV artifacts under `data/cache/`.
- **Secrets:** Use `.env` locally or `.streamlit/secrets.toml` for Streamlit. Templates are provided (`.env.example`, `.streamlit/secrets.toml.example`). Never commit real credentials.
- **Automation:** `.github/workflows/monthly.yml` runs the monthly pipeline on schedule and can also be triggered manually.

## Reproducibility

- The notebook `notebooks/EDA_dan_Modeling_Komoditas.ipynb` reproduces the EDA, evaluation, regime analysis, and live forecast views from cached artifacts.
- `pipeline/build_notebook.py` regenerates the notebook to keep it aligned with the pipeline.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
