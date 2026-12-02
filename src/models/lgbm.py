"""LightGBM Regressor forecasting model."""

import warnings
import pandas as pd
from lightgbm import LGBMRegressor

from src.models._ml_base import recursive_ml_forecast


def fit_predict(series: pd.DataFrame, horizon: int = 14, fx_df: pd.DataFrame | None = None) -> pd.DataFrame:
    model = LGBMRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,
        verbose=-1,
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return recursive_ml_forecast(model, series, horizon=horizon, fx_df=fx_df)
