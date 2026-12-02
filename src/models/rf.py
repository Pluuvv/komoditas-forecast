"""Random Forest Regressor forecasting model."""

import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from src.models._ml_base import recursive_ml_forecast


def fit_predict(series: pd.DataFrame, horizon: int = 14, fx_df: pd.DataFrame | None = None) -> pd.DataFrame:
    model = RandomForestRegressor(n_estimators=150, max_depth=12, min_samples_leaf=3, random_state=42, n_jobs=-1)
    return recursive_ml_forecast(model, series, horizon=horizon, fx_df=fx_df)
