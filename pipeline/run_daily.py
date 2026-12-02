"""
Daily automated pipeline:
1. Ingest commodity prices + USD/IDR FX from yfinance
2. Evaluate 6 forecasting models via chronological Rolling CV
3. Generate 14-trading-day forecasts with confidence intervals
4. Train & evaluate 5 Direction Classifiers (strictly chronological split)
5. Persist outputs to local cache (and Neon Postgres if DATABASE_URL is set)
"""

import datetime
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd

from src.classifier import evaluate_direction_classifiers
from src.config import COMMODITIES, FORECAST_HORIZON, FORECAST_MODELS
from src.data import load_all_commodities
from src.db import load_table, save_table
from src.evaluate import evaluate_all
from src.models import forecast


def _merge_with_cache(fresh_df: pd.DataFrame, table: str, key_cols: list[str]) -> pd.DataFrame:
    """Use fresh yfinance data when available; fall back to local/DB cache on failure."""
    cached_df = load_table(table)
    if fresh_df.empty:
        return cached_df
    if cached_df.empty:
        return fresh_df
    combined = pd.concat([cached_df, fresh_df], ignore_index=True)
    if "date" in combined.columns:
        combined["date"] = pd.to_datetime(combined["date"])
    return combined.drop_duplicates(subset=key_cols, keep="last").sort_values(key_cols).reset_index(drop=True)


def main():
    t0 = time.time()
    run_date = datetime.date.today().isoformat()
    print(f"=== Running Daily Commodity Pipeline ({run_date}) ===", flush=True)

    fresh_prices, fresh_fx = load_all_commodities()
    prices_df = _merge_with_cache(fresh_prices, "prices", ["commodity", "date"])
    fx_df = _merge_with_cache(fresh_fx, "fx_usdidr", ["date"])
    print(f"Loaded {len(prices_df):,} total commodity price rows + {len(fx_df):,} USD/IDR FX rows.", flush=True)
    if not prices_df.empty:
        save_table("prices", prices_df)
    if not fx_df.empty:
        save_table("fx_usdidr", fx_df)

    all_forecasts = []
    all_metrics = []
    all_clf_metrics = []
    all_fi = []

    for commodity in COMMODITIES:
        c_df = prices_df[prices_df["commodity"] == commodity][["date", "close"]].sort_values("date").reset_index(drop=True)
        if len(c_df) < 200:
            print(f"[SKIP] {commodity}: insufficient rows ({len(c_df)})", flush=True)
            continue

        print(f"\n--- Processing: {commodity} ({len(c_df):,} trading days) ---", flush=True)

        # 1. Rolling CV evaluation
        m_df = evaluate_all(c_df, fx_df=fx_df, models=FORECAST_MODELS)
        m_df.insert(0, "commodity", commodity)
        m_df["run_date"] = run_date
        all_metrics.append(m_df)
        print("  Forecast CV Metrics (sorted by RMSE):", flush=True)
        print(m_df[["model", "MAE", "RMSE", "MAPE", "MASE"]].to_string(index=False), flush=True)

        # 2. Future forecasts (14 trading days)
        for model_name in FORECAST_MODELS:
            try:
                fc_df = forecast(model_name, c_df, horizon=FORECAST_HORIZON, fx_df=fx_df)
                fc_df.insert(0, "model", model_name)
                fc_df.insert(0, "commodity", commodity)
                fc_df["run_date"] = run_date
                all_forecasts.append(fc_df)
            except Exception as e:
                print(f"  [WARN] Forecast failed for {commodity}/{model_name}: {e}", flush=True)

        # 3. Direction Classifier
        clf_df, fi_df = evaluate_direction_classifiers(c_df, fx_df=fx_df)
        clf_df.insert(0, "commodity", commodity)
        clf_df["run_date"] = run_date
        all_clf_metrics.append(clf_df)

        fi_df.insert(0, "commodity", commodity)
        all_fi.append(fi_df)

        print("  Direction Classifier (Test Set):", flush=True)
        print(clf_df[["model", "accuracy", "precision", "recall", "f1", "roc_auc"]].to_string(index=False), flush=True)

    forecasts_out = pd.concat(all_forecasts, ignore_index=True) if all_forecasts else pd.DataFrame()
    metrics_out = pd.concat(all_metrics, ignore_index=True) if all_metrics else pd.DataFrame()
    clf_out = pd.concat(all_clf_metrics, ignore_index=True) if all_clf_metrics else pd.DataFrame()
    fi_out = pd.concat(all_fi, ignore_index=True) if all_fi else pd.DataFrame()

    if not forecasts_out.empty:
        save_table("forecasts", forecasts_out)
    if not metrics_out.empty:
        save_table("metrics", metrics_out)
    if not clf_out.empty:
        save_table("clf_metrics", clf_out)
    if not fi_out.empty:
        save_table("feature_importance", fi_out)

    print(f"\n=== Pipeline Completed in {time.time() - t0:.1f}s ===", flush=True)
    print(f"Saved: prices={len(prices_df):,}, forecasts={len(forecasts_out):,}, metrics={len(metrics_out):,}, clf_metrics={len(clf_out):,}", flush=True)


if __name__ == "__main__":
    main()
