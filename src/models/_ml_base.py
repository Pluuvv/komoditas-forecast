"""Shared recursive multi-step forecaster for tree/boosting ML models (RF, XGBoost, LightGBM)."""

import numpy as np
import pandas as pd

from src.features import build_forecast_features
from src.models.naive import future_business_dates


def recursive_ml_forecast(
    estimator,
    series: pd.DataFrame,
    horizon: int = 14,
    fx_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    df_feat = build_forecast_features(series, fx_df)
    feature_cols = [c for c in df_feat.columns if c not in ("date", "close")]

    X = df_feat[feature_cols].values
    y = df_feat["close"].values
    estimator.fit(X, y)

    # Estimate in-sample recent residual std for prediction intervals
    recent_n = min(120, len(X))
    resid = y[-recent_n:] - estimator.predict(X[-recent_n:])
    sigma = float(np.std(resid)) if len(resid) > 5 else float(np.std(y[-recent_n:])) * 0.02

    # Recursive multi-step forecast using only past & predicted values
    hist_prices = list(series.sort_values("date")["close"].astype(float).values[-30:])
    last_date = pd.Timestamp(series["date"].max())
    dates = future_business_dates(last_date, horizon)

    has_fx = "fx_lag_1" in feature_cols
    if has_fx and fx_df is not None and not fx_df.empty:
        fx_vals = fx_df.sort_values("date")["fx_close"].dropna().astype(float).values[-15:]
        fx_last = float(fx_vals[-1])
        fx_ret5 = float((fx_vals[-1] / fx_vals[-6]) - 1.0) if len(fx_vals) >= 6 else 0.0
        fx_ma10 = float(np.mean(fx_vals[-10:]))
    else:
        fx_last, fx_ret5, fx_ma10 = 0.0, 0.0, 0.0

    preds = []
    for dt in dates:
        p = np.array(hist_prices, dtype=float)
        row = {
            "lag_1": p[-1],
            "lag_2": p[-2],
            "lag_3": p[-3],
            "lag_5": p[-5],
            "lag_10": p[-10],
            "lag_20": p[-20],
            "roll_mean_5": float(np.mean(p[-5:])),
            "roll_mean_20": float(np.mean(p[-20:])),
            "roll_std_5": float(np.std(p[-5:], ddof=1)),
            "roll_std_20": float(np.std(p[-20:], ddof=1)),
            "ret_1": (p[-1] / p[-2]) - 1.0,
            "ret_5": (p[-1] / p[-6]) - 1.0,
            "ret_20": (p[-1] / p[-21]) - 1.0,
            "ma_ratio_5_20": float(np.mean(p[-5:]) / max(np.mean(p[-20:]), 1e-9)),
            "day_of_week": dt.dayofweek,
            "month": dt.month,
        }
        if has_fx:
            row["fx_lag_1"] = fx_last
            row["fx_ret_5"] = fx_ret5
            row["fx_roll_mean_10"] = fx_ma10

        x_next = np.array([[row[c] for c in feature_cols]], dtype=float)
        yhat = float(estimator.predict(x_next)[0])
        preds.append(yhat)
        hist_prices.append(yhat)

    preds_arr = np.asarray(preds, dtype=float)
    steps = np.arange(1, horizon + 1, dtype=float)
    margin = 1.96 * sigma * np.sqrt(steps)

    return pd.DataFrame({
        "date": dates,
        "yhat": preds_arr,
        "lower": np.maximum(0.0, preds_arr - margin),
        "upper": preds_arr + margin,
    })
