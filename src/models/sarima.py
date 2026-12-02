"""SARIMA / ARIMA statistical forecasting model using statsmodels."""

import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from src.models.naive import future_business_dates


def fit_predict(series: pd.DataFrame, horizon: int = 14, fx_df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = series.sort_values("date").reset_index(drop=True)
    # Use last ~500 trading days (~2 years) for fast & stationary local SARIMA fit
    y = df["close"].tail(500).astype(float).values
    last_date = pd.Timestamp(df["date"].iloc[-1])
    dates = future_business_dates(last_date, horizon)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            model = SARIMAX(y, order=(1, 1, 1), seasonal_order=(0, 0, 0, 0), enforce_stationarity=False, enforce_invertibility=False)
            res = model.fit(disp=False, maxiter=50)
        except Exception:
            model = SARIMAX(y, order=(1, 1, 0), enforce_stationarity=False, enforce_invertibility=False)
            res = model.fit(disp=False, maxiter=50)

    fc = res.get_forecast(steps=horizon)
    mean = np.asarray(fc.predicted_mean, dtype=float)
    ci = np.asarray(fc.conf_int(alpha=0.05), dtype=float)

    return pd.DataFrame({
        "date": dates,
        "yhat": mean,
        "lower": np.maximum(0.0, ci[:, 0]),
        "upper": ci[:, 1],
    })
