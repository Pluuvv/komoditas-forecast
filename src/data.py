"""Data ingestion module for yfinance commodities, USD/IDR FX, and ASEAN trade CSV."""

import os
import pandas as pd
import yfinance as yf

from src.config import ASEAN_CSV_PATH, CACHE_DIR, COMMODITIES, FX_TICKER, START_DATE


def load_prices(ticker: str, start: str = START_DATE) -> pd.DataFrame:
    """
    Download daily closing prices for a given yfinance ticker.
    Contract: returns DataFrame with columns ['date', 'close'] sorted ascending by date.
    """
    try:
        raw = yf.download(ticker, start=start, progress=False, auto_adjust=True)
    except Exception:
        return pd.DataFrame(columns=["date", "close"])
    if raw is None or raw.empty:
        return pd.DataFrame(columns=["date", "close"])

    # Handle yfinance MultiIndex columns if present
    if isinstance(raw.columns, pd.MultiIndex):
        close = raw["Close"].iloc[:, 0]
    else:
        close = raw["Close"]

    df = pd.DataFrame({
        "date": pd.to_datetime(raw.index).tz_localize(None),
        "close": pd.to_numeric(close.values, errors="coerce"),
    })
    df = df.dropna(subset=["close"])
    df = df[df["close"] > 0].drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
    return df


def load_fx(start: str = START_DATE) -> pd.DataFrame:
    """Load daily USD/IDR exchange rate as DataFrame['date', 'fx_close']."""
    df = load_prices(FX_TICKER, start=start)
    return df.rename(columns={"close": "fx_close"})


def load_all_commodities(start: str = START_DATE) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load all configured commodities into a long DataFrame['date', 'commodity', 'close']
    plus the USD/IDR FX DataFrame['date', 'fx_close'].
    """
    frames = []
    for name, meta in COMMODITIES.items():
        df_c = load_prices(meta["ticker"], start=start)
        if not df_c.empty:
            df_c["commodity"] = name
            frames.append(df_c[["date", "commodity", "close"]])

    prices_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["date", "commodity", "close"])
    fx_df = load_fx(start=start)
    return prices_df, fx_df


def load_asean_trade() -> pd.DataFrame:
    """Load ASEAN Mineral & Coal bilateral trade CSV if present."""
    if os.path.exists(ASEAN_CSV_PATH):
        return pd.read_csv(ASEAN_CSV_PATH)
    return pd.DataFrame()
