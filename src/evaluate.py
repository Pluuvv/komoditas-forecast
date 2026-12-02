"""
Time-series Rolling Cross-Validation and Forecasting Metrics:
MAE, RMSE, MAPE, and MASE (strictly chronological, zero look-ahead).
"""

import numpy as np
import pandas as pd

from src.config import CV_SPLITS, CV_TEST_SIZE, FORECAST_MODELS
from src.models import forecast


def compute_forecast_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_train: np.ndarray) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    y_train = np.asarray(y_train, dtype=float)

    mae = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    mape = float(np.mean(np.abs((y_true - y_pred) / np.maximum(np.abs(y_true), 1e-9))) * 100.0)

    # MASE denominator: in-sample 1-step naive MAE on training set
    naive_scale = float(np.mean(np.abs(np.diff(y_train)))) if len(y_train) > 1 else 1.0
    mase = mae / max(naive_scale, 1e-9)

    return {"MAE": mae, "RMSE": rmse, "MAPE": mape, "MASE": mase}


def evaluate_all(
    series: pd.DataFrame,
    fx_df: pd.DataFrame | None = None,
    models: list[str] | None = None,
    n_splits: int = CV_SPLITS,
    test_size: int = CV_TEST_SIZE,
) -> pd.DataFrame:
    """
    Contract: evaluate_all(series) -> DataFrame[model, MAE, RMSE, MAPE, MASE]
    Uses strictly chronological expanding-window rolling origin CV.
    """
    df = series.sort_values("date").reset_index(drop=True)
    model_list = models or FORECAST_MODELS
    n = len(df)

    # Build n_splits non-overlapping chronological test windows at the end of the series
    fold_bounds = []
    for k in range(n_splits, 0, -1):
        test_end = n - (k - 1) * test_size
        test_start = test_end - test_size
        if test_start > 120:
            fold_bounds.append((test_start, test_end))

    results = []
    for model_name in model_list:
        fold_metrics = []
        for train_end, test_end in fold_bounds:
            train_df = df.iloc[:train_end].copy()
            test_df = df.iloc[train_end:test_end].copy()
            cutoff_date = train_df["date"].max()

            fx_sub = fx_df[fx_df["date"] <= cutoff_date].copy() if (fx_df is not None and not fx_df.empty) else None

            try:
                fc = forecast(model_name, train_df, horizon=len(test_df), fx_df=fx_sub)
                m = compute_forecast_metrics(
                    y_true=test_df["close"].values,
                    y_pred=fc["yhat"].values[: len(test_df)],
                    y_train=train_df["close"].values,
                )
                fold_metrics.append(m)
            except Exception as e:
                print(f"  [WARN] CV fold failed for {model_name}: {e}")

        if fold_metrics:
            avg = {
                "model": model_name,
                "MAE": round(float(np.mean([x["MAE"] for x in fold_metrics])), 4),
                "RMSE": round(float(np.mean([x["RMSE"] for x in fold_metrics])), 4),
                "MAPE": round(float(np.mean([x["MAPE"] for x in fold_metrics])), 4),
                "MASE": round(float(np.mean([x["MASE"] for x in fold_metrics])), 4),
            }
            results.append(avg)

    out = pd.DataFrame(results, columns=["model", "MAE", "RMSE", "MAPE", "MASE"])
    if not out.empty:
        out = out.sort_values("RMSE").reset_index(drop=True)
    return out
