"""Test monthly ticker verification script."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import COMMODITIES_MONTHLY, FRED_CSV_URL, FX_TICKER, MONTHLY_START_DATE
from src.data_monthly import load_fred_series, load_monthly_fx


def main():
    print("Testing monthly tickers since", MONTHLY_START_DATE, "\n")
    results = []
    
    # Test commodities
    for name, meta in COMMODITIES_MONTHLY.items():
        sid = meta["series_id"]
        df = load_fred_series(sid)
        n = len(df)
        if n > 0:
            first = df["obs_date"].min().strftime("%Y-%m")
            last = df["obs_date"].max().strftime("%Y-%m")
            print(f"  [OK] {name:<18} ({sid:<10}): {n:>4} months | {first} -> {last}")
        else:
            print(f"  [FAIL] {name:<18} ({sid:<10}): 0 months returned")
        results.append((name, sid, n, df.empty))
    
    # Test FX
    df = load_monthly_fx()
    if not df.empty:
        print(f"  [OK] USD/IDR FX monthly      ({FX_TICKER:<10}): {len(df):>4} months | {df['obs_date'].min().strftime('%Y-%m')} -> {df['obs_date'].max().strftime('%Y-%m')}")
    else:
        print(f"  [FAIL] USD/IDR FX monthly    ({FX_TICKER:<10}): 0 months returned")
        results.append(("USD/IDR FX", FX_TICKER, 0, True))
    
    total = sum(n for _, _, n, _ in results)
    print(f"\nTotal combined monthly commodities: {total}")


if __name__ == "__main__":
    main()
