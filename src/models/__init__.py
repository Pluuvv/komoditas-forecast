"""Unified forecasting registry and contract entrypoint."""

import pandas as pd

from src.models import lgbm, naive, prophet_m, rf, sarima, xgb

MODEL_REGISTRY = {
    "Naive": naive.fit_predict,
    "SARIMA": sarima.fit_predict,
    "Prophet": prophet_m.fit_predict,
    "RandomForest": rf.fit_predict,
    "XGBoost": xgb.fit_predict,
    "LightGBM": lgbm.fit_predict,
}


def forecast(
    model_name: str,
    series: pd.DataFrame,
    horizon: int = 14,
    fx_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Contract: forecast(model_name, series, horizon) -> DataFrame[date, yhat, lower, upper]
    """
    if model_name not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model '{model_name}'. Available: {list(MODEL_REGISTRY.keys())}")
    return MODEL_REGISTRY[model_name](series, horizon=horizon, fx_df=fx_df)
