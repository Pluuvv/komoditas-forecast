"""Lightweight analytics for monthly dashboard (no model training)."""
from __future__ import annotations
import pandas as pd
import numpy as np


def pct_change_n(series: pd.Series, n: int) -> float | None:
    s = pd.to_numeric(series, errors='coerce').dropna()
    if len(s) <= n:
        return None
    last = float(s.iloc[-1])
    prev = float(s.iloc[-1-n])
    if prev == 0:
        return None
    return (last - prev) / prev * 100.0


def indexed_base100(df: pd.DataFrame, value_col: str = 'value', date_col: str = 'obs_date', group_col: str = 'commodity') -> pd.DataFrame:
    out = df.copy()
    out[date_col] = pd.to_datetime(out[date_col])
    out = out.sort_values([group_col, date_col])
    out['indexed'] = out.groupby(group_col)[value_col].transform(lambda s: (s / s.iloc[0]) * 100.0)
    return out


def drawdown_pct(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors='coerce')
    peak = s.cummax()
    return (s / peak - 1.0) * 100.0


def rolling_volatility(log_ret: pd.Series, window: int = 6) -> pd.Series:
    return log_ret.rolling(window).std()


def regime_from_expanding_median(log_ret: pd.Series, window: int = 6, min_history: int = 60) -> pd.Series:
    """High when rolling std > expanding median of rolling std (min_history months)."""
    vol = rolling_volatility(log_ret, window=window)
    labels = pd.Series(index=log_ret.index, dtype='object')
    for i in range(len(vol)):
        v = vol.iloc[i]
        if pd.isna(v) or i < min_history:
            labels.iloc[i] = None
            continue
        hist = vol.iloc[:i+1].dropna()
        if len(hist) < min_history:
            labels.iloc[i] = None
            continue
        med = float(hist.iloc[:-1].median()) if len(hist) > 1 else float(hist.median())
        labels.iloc[i] = 'Tinggi' if float(v) > med else 'Rendah'
    return labels


def latest_regime(df: pd.DataFrame, value_col='value', date_col='obs_date') -> dict:
    d = df[[date_col, value_col]].copy()
    d[date_col] = pd.to_datetime(d[date_col])
    d = d.sort_values(date_col)
    d['log_ret'] = np.log(d[value_col] / d[value_col].shift(1))
    d['vol_6m'] = rolling_volatility(d['log_ret'], 6)
    d['regime'] = regime_from_expanding_median(d['log_ret'], 6, 60)
    last = d.dropna(subset=['regime']).tail(1)
    if last.empty:
        return {'regime': None, 'vol_6m': None, 'drawdown_pct': None}
    dd = drawdown_pct(d[value_col])
    return {
        'regime': str(last['regime'].iloc[0]),
        'vol_6m': float(last['vol_6m'].iloc[0]) if pd.notna(last['vol_6m'].iloc[0]) else None,
        'drawdown_pct': float(dd.iloc[-1]) if pd.notna(dd.iloc[-1]) else None,
        'last_date': d[date_col].iloc[-1],
    }
