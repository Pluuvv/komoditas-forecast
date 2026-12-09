"""Central configuration for commodity tickers, paths, and model settings."""

import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
CACHE_DIR = os.path.join(DATA_DIR, "cache")
ASEAN_CSV_PATH = os.path.join(DATA_DIR, "aseanstats.csv")

os.makedirs(CACHE_DIR, exist_ok=True)

# 5 strategic global commodities relevant to Indonesia & ASEAN trade (daily data -> >12,000 combined rows)
COMMODITIES = {
    "Gold": {"ticker": "GC=F", "unit": "USD/oz", "category": "Precious Metal"},
    "Crude Oil (WTI)": {"ticker": "CL=F", "unit": "USD/bbl", "category": "Energy"},
    "Copper": {"ticker": "HG=F", "unit": "USD/lb", "category": "Industrial Metal"},
    "Natural Gas": {"ticker": "NG=F", "unit": "USD/MMBtu", "category": "Energy"},
    "Soybean Oil": {"ticker": "ZL=F", "unit": "USc/lb", "category": "Vegetable Oil"},
}

FX_TICKER = "IDR=X"  # USD/IDR exchange rate
START_DATE = "2010-01-01"

FORECAST_HORIZON = 14  # 14 trading days ahead
CV_SPLITS = 5
CV_TEST_SIZE = 14  # 14 trading days per fold
CLF_TEST_RATIO = 0.20  # Chronological last 20% for classification test set

FORECAST_MODELS = ["Naive", "SARIMA", "Prophet", "RandomForest", "XGBoost", "LightGBM"]
CLASSIFIER_MODELS = [
    "LogisticRegression",
    "DecisionTree",
    "RandomForest",
    "GradientBoosting",
    "XGBoost",
]

# --- Stratum Monthly Commodities (FRED / IMF) ---
COMMODITIES_MONTHLY = {
    "Batu bara Australia": {
        "series_id": "PCOALAUUSDM",
        "basket": "Pendapatan",
        "unit": "USD/ton",
        "source": "FRED (IMF)",
    },
    "Minyak sawit": {
        "series_id": "PPOILUSDM",
        "basket": "Pendapatan",
        "unit": "USD/ton",
        "source": "FRED (IMF)",
    },
    "Nikel": {
        "series_id": "PNICKUSDM",
        "basket": "Pendapatan",
        "unit": "USD/ton",
        "source": "FRED (IMF)",
    },
    "Minyak Brent": {
        "series_id": "POILBREUSDM",
        "basket": "Biaya",
        "unit": "USD/barel",
        "source": "FRED (IMF)",
    },
    "Gandum": {
        "series_id": "PWHEAMTUSDM",
        "basket": "Biaya",
        "unit": "USD/ton",
        "source": "FRED (IMF)",
    },
    "Kedelai": {
        "series_id": "PSOYBUSDM",
        "basket": "Biaya",
        "unit": "USD/ton",
        "source": "FRED (IMF)",
    },
}

FRED_CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
MONTHLY_START_DATE = "2000-01-01"
FORECAST_HORIZON_MONTHLY = 6

