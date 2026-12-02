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
