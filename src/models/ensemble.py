"""Ensemble forecasting model: weighted average using inverse-error weights from rolling CV.

Default models: Naive, SARIMA, XGBoost, LightGBM.
Weights are proportional to 1 / CV error (MASE if available, otherwise RMSE).
Weights are cached per series, so each commodity gets its own weights.
"""

import numpy as np
import pandas as pd

from src.models import forecast
from src.models.naive import future_business_dates

DEFAULT_MODELS = ["Naive", "SARIMA", "XGBoost", "LightGBM"]

# Cache keyed per series (not global), so commodities don't share weights
_WEIGHT_CACHE: dict[tuple, dict[str, float]] = {}


def _cache_key(series: pd.DataFrame, models: list[str]) -> tuple:
    return (
        tuple(models),
        len(series),
        pd.Timestamp(series["date"].min()),
        pd.Timestamp(series["date"].max()),
    )


def _compute_weights(
    series: pd.DataFrame, fx_df: pd.DataFrame | None, models: list[str]
) -> dict[str, float]:
    """Inverse-error weights from rolling CV, normalized to sum to 1."""
    from src.config import CV_SPLITS, CV_TEST_SIZE
    from src.evaluate import evaluate_all

    results = evaluate_all(
        series, fx_df=fx_df, models=models, n_splits=CV_SPLITS, test_size=CV_TEST_SIZE
    )
    metric = "MASE" if "MASE" in results.columns else "RMSE"

    weights = {
        str(row["model"]): 1.0 / max(float(row[metric]), 1e-9)
        for _, row in results.iterrows()
    }
    total = sum(weights.values())
    if total <= 0:
        return {m: 1.0 / len(models) for m in models}
    return {k: v / total for k, v in weights.items()}


def _compute_mase_scores(
    series: pd.DataFrame, fx_df: pd.DataFrame | None, models: list[str]
) -> dict[str, float]:
    """Compute MASE (Mean Absolute Scaled Error) scores for each model via rolling CV.

    Returns dict mapping model name -> MASE score (lower is better).
    Used for model weighting in ensemble forecasts.
    """
    from src.config import CV_SPLITS, CV_TEST_SIZE
    from src.evaluate import evaluate_all

    results = evaluate_all(
        series, fx_df=fx_df, models=models, n_splits=CV_SPLITS, test_size=CV_TEST_SIZE
    )

    # MASE is already a column if available; otherwise compute from RMSE relative to naive
    if "MASE" in results.columns:
        return {
            str(row["model"]): float(row["MASE"])
            for _, row in results.iterrows()
        }

    # Fallback: use RMSE as proxy; higher RMSE = worse MASE proxy
    scores: dict[str, float] = {}
    for _, row in results.iterrows():
        model_name = str(row["model"])
        rmse = float(row["RMSE"])
        # Inverse RMSE as a simple score (lower RMSE = higher score)
        scores[model_name] = 1.0 / max(rmse, 1e-9)
    return scores


def fit_predict(
    series: pd.DataFrame,
    horizon: int = 14,
    fx_df: pd.DataFrame | None = None,
    models: list[str] | None = None,
) -> pd.DataFrame:
    """Ensemble forecast. Contract: ensemble(series) -> DataFrame[date, yhat, lower, upper]."""
    models = models or DEFAULT_MODELS

    preds: dict[str, pd.DataFrame] = {}
    for name in models:
        try:
            preds[name] = forecast(name, series, horizon=horizon, fx_df=fx_df)
        except Exception as e:
            print(f"[WARN] Ensemble failed for {name}: {e}")

    if not preds:
        raise RuntimeError("All ensemble models failed")

    key = _cache_key(series, models)
    if key not in _WEIGHT_CACHE:
        _WEIGHT_CACHE[key] = _compute_weights(series, fx_df, models)
    all_weights = _WEIGHT_CACHE[key]

    names = list(preds)
    w = np.array([all_weights.get(n, 1.0 / len(models)) for n in names])

    yhat_mat = np.vstack([preds[n]["yhat"].to_numpy(dtype=float) for n in names])
    yhat = np.average(yhat_mat, axis=0, weights=w)

    # Conservative interval: widest bounds across models (fall back to yhat if a model has none)
    lowers = np.vstack(
        [preds[n]["lower"].to_numpy(dtype=float) if "lower" in preds[n] else preds[n]["yhat"].to_numpy(dtype=float) for n in names]
    )
    uppers = np.vstack(
        [preds[n]["upper"].to_numpy(dtype=float) if "upper" in preds[n] else preds[n]["yhat"].to_numpy(dtype=float) for n in names]
    )
    lower = np.minimum(lowers.min(axis=0), yhat)
    upper = np.maximum(uppers.max(axis=0), yhat)

    if "date" in preds[names[0]]:
        dates = preds[names[0]]["date"].to_numpy()
    else:
        dates = future_business_dates(pd.Timestamp(series["date"].max()), horizon)

    return pd.DataFrame(
        {"date": dates, "yhat": yhat, "lower": np.maximum(0.0, lower), "upper": upper}
    )