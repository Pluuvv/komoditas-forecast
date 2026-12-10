"""Monthly pipeline: ingest 6 FRED commodities + monthly USD/IDR FX, populate freshness & revisions,
add naive forecasts (1-6M) to forecast_log, save to local CSV cache and Neon Postgres."""

import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd

from src.config import FORECAST_HORIZON_MONTHLY
from src.data_monthly import ingest_all_monthly_commodities
from src.db_monthly import save_monthly_table, load_monthly_table


def check_and_add_naive_forecasts():
    """
    Check which series already have live forecasts in forecast_log based on last obs_date.
    Add naive forecasts for any that don't have a live forecast for their last obs_date.
    """
    from src.models.naive import fit_predict
    
    log_df = load_monthly_table("forecast_log")
    
    # Current last observation per series from prices table
    prices_df = load_monthly_table("commodity_prices_monthly")
    prices_df["obs_date"] = pd.to_datetime(prices_df["obs_date"])
    latest_by_series = prices_df.groupby("series_id")["obs_date"].max().reset_index()
    latest_by_series = latest_by_series.rename(columns={"obs_date": "last_obs_date"})
    
    # Series without live forecast for their last obs
    needs_forecast = []
    log_df["data_vintage"] = pd.to_datetime(log_df["data_vintage"]).dt.date
    for _, row in latest_by_series.iterrows():
        sid = row["series_id"]
        last_dt = row["last_obs_date"].date()
        if not log_df.empty:
            existing = log_df[
                (log_df["kind"] == "live") &
                (log_df["data_vintage"] == last_dt) &
                (log_df["series_id"] == sid)
            ]
            if not existing.empty:
                continue
        needs_forecast.append((sid, last_dt))
    
    if not needs_forecast:
        return []
    
    results = []
    for sid, last_dt in needs_forecast:
        series_df = prices_df[prices_df["series_id"] == sid][["obs_date", "value"]]
        if len(series_df) < 12:
            continue
            
        # Prepare for naive model: rename columns to expected format
        naive_df = series_df.rename(columns={"obs_date": "date", "value": "close"})
        
        for h in range(1, FORECAST_HORIZON_MONTHLY + 1):
            target_date = last_dt + pd.DateOffset(months=h)
            
            # Naive forecast (uses tail(60) for sigma, works for monthly too)
            fc = fit_predict(naive_df, horizon=h)
            yhat = float(fc["yhat"].iloc[-1])
            lower = float(fc["lower"].iloc[-1])
            upper = float(fc["upper"].iloc[-1])
            
            row = {
                "kind": "live",
                "data_vintage": last_dt,
                "run_date": datetime.date.today(),
                "series_id": sid,
                "model": "Naive",
                "horizon": h,
                "target_date": target_date,
                "yhat": yhat,
                "lower": lower if lower >= 0 else 0,
                "upper": upper,
                "interval_method": "naive_rw_sigma60",
                "interval_level": 0.95,
            }
            results.append(row)
            
    return results


def main():
    t0 = datetime.datetime.now()
    
    print("=== Running Monthly Commodity Pipeline ===", flush=True)
    run_date = datetime.date.today().isoformat()
    
    # 1. Ingest
    print("\n[1] Ingest monthly data...", flush=True)
    prices, fx, freshness, revisions = ingest_all_monthly_commodities()
    
    if not prices.empty:
        save_monthly_table("commodity_prices_monthly", prices, ["series_id", "obs_date"])
        print(f"  Prices: {len(prices)} rows", flush=True)
    else:
        print("  No prices to save", flush=True)
        
    if not fx.empty:
        save_monthly_table("fx_usdidr_monthly", fx, ["obs_date"])
        print(f"  FX: {len(fx)} rows", flush=True)
        
    if not freshness.empty:
        save_monthly_table("data_freshness", freshness, ["series_id"])
        print(f"  Freshness: {len(freshness)} series", flush=True)
        
    if not revisions.empty:
        save_monthly_table("price_revisions", revisions, ["series_id", "obs_date", "detected_at"])
        print(f"  Revisions detected: {len(revisions)} items", flush=True)
    
    # 2. Check and add naive forecasts
    print("\n[2] Checking for missing naive forecasts...", flush=True)
    new_forecasts = check_and_add_naive_forecasts()
    
    if new_forecasts:
        forecasts_df = pd.DataFrame(new_forecasts)
        # Save all new forecasts together
        save_monthly_table("forecast_log", forecasts_df, ["kind", "data_vintage", "series_id", "model", "horizon", "target_date"])
        print(f"  Added {len(new_forecasts)} new naive forecasts", flush=True)
    else:
        print("  No new forecasts needed (all series up to date)", flush=True)
    
    elapsed = (datetime.datetime.now() - t0).total_seconds()
    print(f"\n=== Pipeline completed in {elapsed:.1f}s ===", flush=True)
    
    print("\nSummary:")
    if not prices.empty:
        print(f"  Stored {len(prices)} commodity-price rows ({prices['obs_date'].min().strftime('%Y-%m')} -> {prices['obs_date'].max().strftime('%Y-%m')})")
    if not fx.empty:
        print(f"  Stored {len(fx)} FX rows")
    if not revisions.empty:
        print(f"  {len(revisions)} price revisions detected")
    if new_forecasts:
        print(f"  {len(new_forecasts)} new naive forecasts (1-{FORECAST_HORIZON_MONTHLY}M)")


if __name__ == "__main__":
    main()