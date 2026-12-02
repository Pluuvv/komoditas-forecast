"""
Leak-free time-series feature engineering for forecasting and direction classification.
Rule: Features for date t NEVER use information from date >= t (for forecasting)
or date > t (when predicting direction of t -> t+1).
"""

import numpy as np
import pandas as pd


def _merge_fx(df: pd.DataFrame, fx_df: pd.DataFrame | None) -> pd.DataFrame:
    out = df.sort_values("date").reset_index(drop=True).copy()
    if fx_df is not None and not fx_df.empty:
        fx = fx_df[["date", "fx_close"]].sort_values("date").drop_duplicates("date")
        out = pd.merge_asof(out, fx, on="date", direction="backward")
        out["fx_close"] = out["fx_close"].ffill().bfill()
    else:
        out["fx_close"] = np.nan
    return out


def build_forecast_features(series: pd.DataFrame, fx_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """
    Build strictly past-only features to predict `close` at date t.
    Every lag and rolling statistic is shifted by >= 1 so date t never peeks at close[t].
    """
    df = _merge_fx(series[["date", "close"]], fx_df)
    s = df["close"]
    past = s.shift(1)  # Strictly < t

    for lag in (1, 2, 3, 5, 10, 20):
        df[f"lag_{lag}"] = s.shift(lag)

    df["roll_mean_5"] = past.rolling(5).mean()
    df["roll_mean_20"] = past.rolling(20).mean()
    df["roll_std_5"] = past.rolling(5).std()
    df["roll_std_20"] = past.rolling(20).std()
    df["ret_1"] = past.pct_change(1)
    df["ret_5"] = past.pct_change(5)
    df["ret_20"] = past.pct_change(20)
    df["ma_ratio_5_20"] = df["roll_mean_5"] / df["roll_mean_20"].replace(0, np.nan)

    # Calendar features (known in advance for any future date t)
    df["day_of_week"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month

    if df["fx_close"].notna().any():
        fx_past = df["fx_close"].shift(1)
        df["fx_lag_1"] = fx_past
        df["fx_ret_5"] = fx_past.pct_change(5)
        df["fx_roll_mean_10"] = fx_past.rolling(10).mean()

    df = df.drop(columns=["fx_close"], errors="ignore")
    return df.dropna().reset_index(drop=True)


def build_classifier_dataset(series: pd.DataFrame, fx_df: pd.DataFrame | None = None) -> tuple[pd.DataFrame, list[str]]:
    """
    Build leak-free features at end of day t to predict whether tomorrow (t+1)
    closes higher than today (t): target_up = 1 if close[t+1] > close[t] else 0.
    """
    df = _merge_fx(series[["date", "close"]], fx_df)
    s = df["close"]

    # Features observable at end of day t (strictly <= t)
    df["ret_1"] = s.pct_change(1)
    df["ret_2"] = s.pct_change(2)
    df["ret_5"] = s.pct_change(5)
    df["ret_10"] = s.pct_change(10)
    df["ret_20"] = s.pct_change(20)

    ma5 = s.rolling(5).mean()
    ma10 = s.rolling(10).mean()
    ma20 = s.rolling(20).mean()
    ma50 = s.rolling(50).mean()

    df["close_to_ma5"] = s / ma5 - 1.0
    df["close_to_ma10"] = s / ma10 - 1.0
    df["close_to_ma20"] = s / ma20 - 1.0
    df["ma5_to_ma20"] = ma5 / ma20 - 1.0
    df["ma20_to_ma50"] = ma20 / ma50 - 1.0

    df["vol_5"] = df["ret_1"].rolling(5).std()
    df["vol_20"] = df["ret_1"].rolling(20).std()

    # RSI-14 (strictly <= t)
    delta = s.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean().replace(0, np.nan)
    rs = gain / loss
    df["rsi_14"] = 100.0 - (100.0 / (1.0 + rs))

    # MACD (12-26 EMA)
    ema12 = s.ewm(span=12, adjust=False).mean()
    ema26 = s.ewm(span=26, adjust=False).mean()
    df["macd"] = (ema12 - ema26) / s

    # Calendar
    df["day_of_week"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month

    if df["fx_close"].notna().any():
        df["fx_ret_1"] = df["fx_close"].pct_change(1)
        df["fx_ret_5"] = df["fx_close"].pct_change(5)
        df["fx_to_ma20"] = df["fx_close"] / df["fx_close"].rolling(20).mean() - 1.0

    # Target: next-day direction (t -> t+1)
    df["next_close"] = s.shift(-1)
    df["target_up"] = (df["next_close"] > s).astype(int)

    df = df.dropna().reset_index(drop=True)
    exclude = {"date", "close", "fx_close", "next_close", "target_up"}
    feature_cols = [c for c in df.columns if c not in exclude]
    return df, feature_cols
