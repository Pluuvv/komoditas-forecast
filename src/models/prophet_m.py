"""Prophet forecasting model with built-in trend, seasonality, and uncertainty intervals."""

import logging
import warnings
import numpy as np
import pandas as pd

from src.models.naive import future_business_dates

logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
logging.getLogger("prophet").setLevel(logging.WARNING)


def fit_predict(series: pd.DataFrame, horizon: int = 14, fx_df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = series.sort_values("date").reset_index(drop=True)
    # Use recent ~1000 trading days (~4 years) for fast & responsive trend capture
    sub = df.tail(1000)[["date", "close"]].rename(columns={"date": "ds", "close": "y"}).copy()
    last_date = pd.Timestamp(df["date"].iloc[-1])
    dates = future_business_dates(last_date, horizon)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            from prophet import Prophet

            m = Prophet(daily_seasonality=False, weekly_seasonality=True, yearly_seasonality=True)
            m.fit(sub)
            future = pd.DataFrame({"ds": dates})
            pred = m.predict(future)
            return pd.DataFrame({
                "date": dates,
                "yhat": pred["yhat"].values.astype(float),
                "lower": np.maximum(0.0, pred["yhat_lower"].values.astype(float)),
                "upper": pred["yhat_upper"].values.astype(float),
            })
        except Exception:
            # Graceful fallback: Holt's Linear Trend Exponential Smoothing
            from statsmodels.tsa.holtwinters import Holt

            y = sub["y"].values.astype(float)
            res = Holt(y, damped_trend=True, initialization_method="estimated").fit(optimized=True)
            yhat = np.asarray(res.forecast(horizon), dtype=float)
            sigma = float(np.std(res.resid[-60:])) if len(res.resid) >= 60 else float(np.std(res.resid))
            margin = 1.96 * sigma * np.sqrt(np.arange(1, horizon + 1))
            return pd.DataFrame({
                "date": dates,
                "yhat": yhat,
                "lower": np.maximum(0.0, yhat - margin),
                "upper": yhat + margin,
            })
