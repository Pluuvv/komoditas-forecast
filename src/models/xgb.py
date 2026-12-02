"""XGBoost Regressor forecasting model."""

import pandas as pd
from xgboost import XGBRegressor

from src.models._ml_base import recursive_ml_forecast


def fit_predict(series: pd.DataFrame, horizon: int = 14, fx_df: pd.DataFrame | None = None) -> pd.DataFrame:
    model = XGBRegressor(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,
        verbosity=0,
    )
    return recursive_ml_forecast(model, series, horizon=horizon, fx_df=fx_df)
