"""Naive (Random Walk) baseline forecasting model."""

import numpy as np
import pandas as pd


def future_business_dates(last_date: pd.Timestamp, horizon: int) -> pd.DatetimeIndex:
    return pd.bdate_range(start=pd.Timestamp(last_date) + pd.Timedelta(days=1), periods=horizon)


def fit_predict(series: pd.DataFrame, horizon: int = 14, fx_df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = series.sort_values("date").reset_index(drop=True)
    last_val = float(df["close"].iloc[-1])
    last_date = pd.Timestamp(df["date"].iloc[-1])

    # Estimate daily shock std from recent 60 trading days for random-walk 95% PI
    diffs = df["close"].diff().dropna().tail(60)
    sigma = float(diffs.std()) if len(diffs) > 5 else abs(last_val) * 0.01

    dates = future_business_dates(last_date, horizon)
    steps = np.arange(1, horizon + 1, dtype=float)
    margin = 1.96 * sigma * np.sqrt(steps)

    return pd.DataFrame({
        "date": dates,
        "yhat": np.full(horizon, last_val),
        "lower": np.maximum(0.0, last_val - margin),
        "upper": last_val + margin,
    })
