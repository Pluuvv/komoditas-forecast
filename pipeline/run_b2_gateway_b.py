# B2 Gateway B pipeline script
import datetime
import os
import sys
import time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import COMMODITIES, FORECAST_HORIZON, FORECAST_MODELS, COMMODITIES_MONTHLY
from src.data import load_all_commodities
from src.db_monthly import save_monthly_table
from src.evaluate import evaluate_all, compute_forecast_metrics
from src.models import forecast, ensemble_fit_predict
from src.models.ensemble import _compute_mase_scores
from src.features import build_forecast_features

def _detect_volatility_regime(series: pd.DataFrame, fx_df: pd.DataFrame | None = None) -> str:
    """Detect volatility regime: 'Rendah' or 'Tinggi' based on rolling 6-month std of log-return."""
    df = series.copy()
    df["log_ret"] = np.log(df["close"] / df["close"].shift(1))
    recent_roll = df["log_ret"].rolling(126).std().dropna()  # ~6 months of trading days
    if recent_roll.empty:
        return "Rendah"
    expanding_median = recent_roll.expanding().median()
    latest = expanding_median.iloc[-1]
    historical_median = expanding_median.iloc[:-52].median()  # first year
    if latest > historical_median * 1.5:
        return "Tinggi"
    return "Rendah"

def main():
    t0 = time.time()
    run_date = datetime.date.today().isoformat()
    print(f"=== Running B2 Gateway B ({run_date}) ===", flush=True)
    
    fresh_prices, fresh_fx = load_all_commodities()
    prices_df = fresh_prices.sort_values("date").reset_index(drop=True)
    fx_df = fresh_fx.sort_values("date").reset_index(drop=True) if not fresh_fx.empty else None
    print(f"Loaded {len(prices_df):,} total commodity price rows.", flush=True)
    
    all_metrics = []
    all_volatility = []
    
    model_list = ["Naive", "SARIMA", "XGBoost", "RandomForest"]  # 4 core models
    
    for commodity_name in COMMODITIES:
        c_df = prices_df[prices_df["commodity"] == commodity_name][["date", "close"]].sort_values("date").reset_index(drop=True)
        
        if len(c_df) < 200:
            print(f"[SKIP] {commodity_name}: insufficient rows ({len(c_df)})", flush=True)
            continue
        
        print(f"\n--- Processing: {commodity_name} ({len(c_df):,} trading days) ---", flush=True)
        
        # 1. Evaluate all models via rolling CV
        m_df = evaluate_all(c_df, fx_df=fx_df, models=model_list, n_splits=5, test_size=14)
        m_df.insert(0, "commodity", commodity_name)
        m_df["run_date"] = run_date
        all_metrics.append(m_df)
        print("  CV Metrics (sorted by RMSE):", flush=True)
        print(m_df[["model", "MAE", "RMSE", "MAPE", "MASE"]].to_string(index=False), flush=True)
        
        # 2. Generate forecasts for core models
        fx_sub = fx_df[fx_df["date"] <= c_df["date"].max()].copy() if fx_df is not None and not fx_df.empty else None
        
        model_forecasts = {}
        for model_name in model_list:
            try:
                fc_df = forecast(model_name, c_df, horizon=FORECAST_HORIZON, fx_df=fx_sub)
                fc_df.insert(0, "model", model_name)
                fc_df.insert(0, "commodity", commodity_name)
                fc_df["run_date"] = run_date
                # Add forecast_log columns
                c_vintage = c_df["date"].max()
                fc_df["kind"] = "live"
                fc_df["data_vintage"] = c_vintage
                fc_df["horizon"] = FORECAST_HORIZON
                fc_df["target_date"] = fc_df["date"].iloc[-1]
                fc_df["interval_method"] = "parametric"
                fc_df["interval_level"] = 0.95
                model_forecasts[model_name] = fc_df
            except Exception as e:
                print(f"  [WARN] Forecast failed for {commodity_name}/{model_name}: {e}", flush=True)
        
        # 3. Generate ensemble forecast
        try:
            ensemble_fc = ensemble_fit_predict(c_df, horizon=FORECAST_HORIZON, fx_df=fx_sub)
            ensemble_fc.insert(0, "model", "Ensemble")
            ensemble_fc.insert(0, "commodity", commodity_name)
            ensemble_fc["run_date"] = run_date
            c_vintage = c_df["date"].max()
            ensemble_fc["kind"] = "live"
            ensemble_fc["data_vintage"] = c_vintage
            ensemble_fc["horizon"] = FORECAST_HORIZON
            ensemble_fc["target_date"] = ensemble_fc["date"].iloc[-1]
            ensemble_fc["interval_method"] = "ensemble"
            ensemble_fc["interval_level"] = 0.95
            model_forecasts["Ensemble"] = ensemble_fc
            print("  Ensemble forecast generated", flush=True)
        except Exception as e:
            print(f"  [WARN] Ensemble forecast failed: {e}", flush=True)
        
        # 4. Volatility regime detection
        try:
            volatility = _detect_volatility_regime(c_df, fx_df)
            all_volatility.append({
                "commodity": commodity_name,
                "volatility_regime": volatility,
                "run_date": run_date,
            })
        except Exception as e:
            print(f"  [WARN] Volatility detection failed: {e}", flush=True)
        
        # 5. Save to forecast_log table
        for model_name, fc_df in model_forecasts.items():
            log_cols = ["kind", "data_vintage", "run_date", "series_id", "model", "horizon", "target_date", "yhat", "lower", "upper", "interval_method", "interval_level"]
            series_id = COMMODITIES_MONTHLY.get(commodity_name, {}).get("series_id", commodity_name)
            fc_log = fc_df[["kind", "data_vintage", "run_date", "series_id", "model", "horizon", "target_date", "yhat", "lower", "upper", "interval_method", "interval_level"]].copy()
            fc_log["series_id"] = series_id
            if not fc_log.empty:
                save_monthly_table("forecast_log", fc_log, ["kind", "data_vintage", "series_id", "model", "horizon", "target_date"])
                print(f"  Saved {len(fc_log)} rows to forecast_log for {commodity_name}/{model_name}", flush=True)
    
    # 6. Save volatility regimes
    if all_volatility:
        vol_df = pd.DataFrame(all_volatility)
        save_monthly_table("volatility_regimes", vol_df, ["commodity", "run_date"])
        print(f"\nSaved volatility regimes for {len(all_volatility)} commodities", flush=True)
    
    # 7. Print summary
    print(f"\n=== B2 Gateway B Completed in {time.time() - t0:.1f}s ===", flush=True)
    print(f"Forecasts saved to forecast_log", flush=True)
    print(f"Volatility regimes evaluated", flush=True)

if __name__ == "__main__":
    main()
