"""Unified forecasting registry and contract entrypoint."""

from __future__ import annotations

import importlib
import pandas as pd

# Lazy model imports so dashboard pages can run without heavy training deps.
_MODEL_MODULES = {
    "Naive": "src.models.naive",
    "SARIMA": "src.models.sarima",
    "Prophet": "src.models.prophet_m",
    "RandomForest": "src.models.rf",
    "XGBoost": "src.models.xgb",
    "LightGBM": "src.models.lgbm",
}

# Backward-compatible name (pipeline code expects this symbol).
MODEL_REGISTRY = dict(_MODEL_MODULES)


def forecast(
    model_name: str,
    series: pd.DataFrame,
    horizon: int = 14,
    fx_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Contract: forecast(model_name, series, horizon) -> DataFrame[date, yhat, lower, upper]
    """
    if model_name not in _MODEL_MODULES:
        raise ValueError(f"Unknown model '{model_name}'. Available: {list(_MODEL_MODULES.keys())}")

    module = importlib.import_module(_MODEL_MODULES[model_name])
    return module.fit_predict(series, horizon=horizon, fx_df=fx_df)
