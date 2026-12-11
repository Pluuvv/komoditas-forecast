"""Rolling-origin evaluation for monthly models (B2)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .models import forecast_model


def rolling_origins(df: pd.DataFrame, start_origin: str = "2015-01-01", min_train: int = 60):
    d = df.sort_values("date").reset_index(drop=True)
    dates = pd.to_datetime(d["date"])
    origins = []
    for i in range(min_train, len(d)):
        origin = dates.iloc[i]
        if origin >= pd.Timestamp(start_origin):
            origins.append(i)
    return origins


def evaluate_series(
    df: pd.DataFrame,
    series_id: str,
    seasonal: bool,
    horizons=(1, 3, 6),
    start_origin: str = "2015-01-01",
    step_months: int = 3,
):
    d = df.sort_values("date").reset_index(drop=True)
    dates = pd.to_datetime(d["date"])
    max_h = max(horizons)
    rows = []
    backtest_rows = []
    seasonal_model = "SARIMA" if seasonal else "ARIMA"
    models = ["Naive", "ETS", seasonal_model, "LightGBM", "Ensemble"]

    # Store realized out-of-sample errors per (model, horizon) as list of (target_date, resid)
    oos_history: dict[tuple[str, int], list[tuple[pd.Timestamp, float]]] = {}

    for i in range(60, len(d) - 1):
        origin_date = dates.iloc[i]
        if origin_date < pd.Timestamp(start_origin):
            continue
        if step_months > 1:
            months_from_start = (origin_date.year - pd.Timestamp(start_origin).year) * 12 + (
                origin_date.month - pd.Timestamp(start_origin).month
            )
            if months_from_start % step_months != 0:
                continue
        train = d.iloc[: i + 1][["date", "y"]].copy()
        if i + 1 >= len(d):
            continue

        fc_by_model = {}
        for m in models:
            try:
                fc = forecast_model(m, train, horizon=max_h, seasonal=seasonal)
                fc_by_model[m] = fc
            except Exception:
                continue

        for h in horizons:
            if i + h >= len(d):
                continue
            actual = float(d.loc[i + h, "y"])
            target_date = pd.Timestamp(dates.iloc[i + h])
            for m, fc in fc_by_model.items():
                rowh = fc[fc["horizon"] == h]
                if rowh.empty:
                    continue
                yhat = float(rowh["yhat"].iloc[0])
                lower = float(rowh["lower"].iloc[0])
                upper = float(rowh["upper"].iloc[0])
                int_method = str(rowh["interval_method"].iloc[0])
                int_level = float(rowh["interval_level"].iloc[0])

                # B2 4.4: Use out-of-sample residual bands from strictly past realized folds when >= 5 samples exist
                past_resids = [
                    r for (td, r) in oos_history.get((m, h), []) if td <= origin_date
                ]
                if len(past_resids) >= 5:
                    rms = float(np.sqrt(np.mean(np.square(past_resids))))
                    half_w = 1.96 * rms
                    lower = max(0.0, yhat - half_w)
                    upper = yhat + half_w
                    int_method = "oos_resid_95"

                err = abs(actual - yhat)
                oos_history.setdefault((m, h), []).append((target_date, actual - yhat))

                rows.append({
                    "series_id": series_id,
                    "origin_date": origin_date.date().isoformat(),
                    "target_date": target_date.date().isoformat(),
                    "horizon": h,
                    "model": m,
                    "y": actual,
                    "yhat": yhat,
                    "lower": lower,
                    "upper": upper,
                    "abs_error": err,
                    "covered_95": bool(lower <= actual <= upper),
                    "interval_method": int_method,
                    "interval_level": int_level,
                })
                backtest_rows.append({
                    "kind": "backtest",
                    "data_vintage": origin_date.date().isoformat(),
                    "run_date": pd.Timestamp.today().date().isoformat(),
                    "series_id": series_id,
                    "model": m,
                    "horizon": h,
                    "target_date": target_date.date().isoformat(),
                    "yhat": yhat,
                    "lower": lower,
                    "upper": upper,
                    "interval_method": int_method,
                    "interval_level": int_level,
                })

    detail = pd.DataFrame(rows)
    if detail.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    # Per-origin comparison for win-rate (strictly same origin & horizon)
    naive_rows = detail[detail["model"] == "Naive"][
        ["series_id", "origin_date", "horizon", "abs_error"]
    ].rename(columns={"abs_error": "naive_abs_error"})
    detail = detail.merge(naive_rows, on=["series_id", "origin_date", "horizon"], how="left")
    detail["beat_naive"] = detail["abs_error"] < detail["naive_abs_error"]

    # Horizon-level Naive MAE denominator avoids divide-by-zero blow-ups on single origins
    naive_mae = (
        naive_rows.groupby(["series_id", "horizon"], as_index=False)["naive_abs_error"]
        .mean()
        .rename(columns={"naive_abs_error": "naive_mae_mean"})
    )
    detail = detail.merge(naive_mae, on=["series_id", "horizon"], how="left")
    detail["mae_ratio_scaled"] = detail["abs_error"] / detail["naive_mae_mean"].replace(0, np.nan)

    summary = (
        detail.groupby(["series_id", "model", "horizon"], as_index=False)
        .agg(
            mae_mean=("abs_error", "mean"),
            mae_ratio_mean=("mae_ratio_scaled", "mean"),
            mae_ratio_std=("mae_ratio_scaled", "std"),
            win_rate_vs_naive=("beat_naive", "mean"),
            coverage_95=("covered_95", "mean"),
            n=("abs_error", "size"),
        )
    )
    summary["mae_ratio_std"] = summary["mae_ratio_std"].fillna(0.0)
    backtest = pd.DataFrame(backtest_rows).drop_duplicates(
        subset=["kind", "data_vintage", "series_id", "model", "horizon", "target_date"]
    )
    return summary, detail, backtest
