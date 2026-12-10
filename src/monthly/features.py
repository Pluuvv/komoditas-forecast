"""Monthly features (no leakage)."""
from __future__ import annotations
import pandas as pd
import numpy as np


def make_monthly_frame(prices: pd.DataFrame, series_id: str) -> pd.DataFrame:
    df = prices[prices['series_id'] == series_id][['obs_date','value']].copy()
    df['obs_date'] = pd.to_datetime(df['obs_date'])
    df = df.sort_values('obs_date').reset_index(drop=True)
    df = df.rename(columns={'obs_date':'date','value':'y'})
    return df


def add_lag_features(df: pd.DataFrame, lags=(1,2,3,6,12), roll_windows=(3,6)) -> pd.DataFrame:
    out = df.copy()
    out['log_ret'] = np.log(out['y'] / out['y'].shift(1))
    for l in lags:
        out[f'lag_ret_{l}'] = out['log_ret'].shift(l)
        out[f'lag_y_{l}'] = out['y'].shift(l)
    for w in roll_windows:
        out[f'roll_mean_ret_{w}'] = out['log_ret'].shift(1).rolling(w).mean()
        out[f'roll_std_ret_{w}'] = out['log_ret'].shift(1).rolling(w).std()
    out['month'] = out['date'].dt.month
    # cyclical month encoding
    out['month_sin'] = np.sin(2*np.pi*out['month']/12)
    out['month_cos'] = np.cos(2*np.pi*out['month']/12)
    return out


def build_supervised(df: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Target is log-return over h months ahead: log(y_{t+h}/y_t). Features use data <= t."""
    feat = add_lag_features(df)
    feat[f'target_ret_{horizon}'] = np.log(feat['y'].shift(-horizon) / feat['y'])
    # drop rows where features/target unavailable
    needed = [c for c in feat.columns if c.startswith('lag_') or c.startswith('roll_') or c in ('month_sin','month_cos')]
    needed += [f'target_ret_{horizon}']
    out = feat.dropna(subset=needed).copy()
    return out


def regime_labels(df: pd.DataFrame, window: int = 6, min_history: int = 60) -> pd.DataFrame:
    """Compute monthly regime labels (for next-month prediction setup).
    label_high_t = 1 if vol_t > expanding median(vol up to t-1) with min history.
    """
    out = df.copy().sort_values('date').reset_index(drop=True)
    out['log_ret'] = np.log(out['y'] / out['y'].shift(1))
    out['vol_6m'] = out['log_ret'].rolling(window).std()
    labels = []
    meds = []
    for i in range(len(out)):
        v = out.loc[i,'vol_6m']
        hist = out.loc[:i-1,'vol_6m'].dropna()  # up to t-1 only
        if pd.isna(v) or len(hist) < min_history:
            labels.append(np.nan); meds.append(np.nan)
        else:
            med = float(hist.median())
            labels.append(1 if float(v) > med else 0)
            meds.append(med)
    out['regime_high'] = labels
    out['vol_median_expanding'] = meds
    return out
