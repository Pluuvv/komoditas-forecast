"""Quick ticker verification script for yfinance commodity & FX series."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yfinance as yf
from src.config import COMMODITIES, FX_TICKER, START_DATE


def main():
    print(f"Testing yfinance tickers since {START_DATE}...\n")
    total_rows = 0
    all_tickers = {k: v["ticker"] for k, v in COMMODITIES.items()}
    all_tickers["USD/IDR FX"] = FX_TICKER

    for name, ticker in all_tickers.items():
        df = yf.download(ticker, start=START_DATE, progress=False, auto_adjust=True)
        n = len(df)
        if name != "USD/IDR FX":
            total_rows += n
        if n > 0:
            first_dt = df.index.min().strftime("%Y-%m-%d")
            last_dt = df.index.max().strftime("%Y-%m-%d")
            last_close = float(df["Close"].iloc[-1].item() if hasattr(df["Close"].iloc[-1], "item") else df["Close"].iloc[-1])
            print(f"  [OK] {name:<18} ({ticker:<6}): {n:>5,} rows | {first_dt} -> {last_dt} | Last: {last_close:,.2f}")
        else:
            print(f"  [FAIL] {name:<18} ({ticker:<6}): 0 rows returned")

    print(f"\nTotal combined commodity rows: {total_rows:,}")


if __name__ == "__main__":
    main()
