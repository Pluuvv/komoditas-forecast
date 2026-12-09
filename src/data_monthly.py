"""Monthly data ingestion module for FRED commodities (Stratum)."""
import datetime, io, os, numpy as np, pandas as pd, requests, yfinance as yf
from src.config import COMMODITIES_MONTHLY, FRED_CSV_URL, FX_TICKER, MONTHLY_START_DATE

def load_fred_series(series_id, start_date=MONTHLY_START_DATE):
    url = FRED_CSV_URL.format(series_id=series_id)
    try:
        r = requests.get(url, timeout=30)
        if r.status_code != 200: return pd.DataFrame(columns=["obs_date", "value"])
        df = pd.read_csv(io.StringIO(r.text))
        if df.empty or len(df.columns) < 2: return pd.DataFrame(columns=["obs_date", "value"])
        date_col = [c for c in df.columns if "date" in c.lower() or "observation" in c.lower()][0]
        val_col = [c for c in df.columns if c != date_col][0]
        df["obs_date"] = pd.to_datetime(df[date_col], errors="coerce")
        df["value"] = pd.to_numeric(df[val_col].replace(".", pd.NA), errors="coerce")
        df = df.dropna(subset=["obs_date", "value"])
        df = df[df["value"] > 0].sort_values("obs_date").reset_index(drop=True)
        if start_date: df = df[df["obs_date"] >= pd.to_datetime(start_date)].reset_index(drop=True)
        return df[["obs_date", "value"]]
    except Exception as e: print(f"[WARN] Failed FRED {series_id}: {e}"); return pd.DataFrame()

def load_monthly_fx(start_date=MONTHLY_START_DATE):
    try:
        raw = yf.download(FX_TICKER, start=start_date, progress=False, auto_adjust=True)
        if raw is None or raw.empty: return pd.DataFrame()
        close = raw["Close"].iloc[:, 0] if isinstance(raw.columns, pd.MultiIndex) else raw["Close"]
        fx_df = pd.DataFrame({"date": pd.to_datetime(raw.index).tz_localize(None), "close": pd.to_numeric(close.values, errors="coerce")}).dropna()
        fx_df["obs_date"] = fx_df["date"].dt.to_period("M").dt.to_timestamp()
        agg = fx_df.groupby("obs_date")["close"].agg(fx_mean="mean", n_days="count").reset_index()
        agg["source"], agg["retrieved_at"], agg["is_missing"] = "yfinance", datetime.date.today().isoformat(), False
        return agg.sort_values("obs_date").reset_index(drop=True)
    except Exception as e: print(f"[WARN] Failed FX: {e}"); return pd.DataFrame()

def validate_and_flag_series(df, series_id, spike_threshold=0.35):
    if df.empty: return df, []
    flags = []
    if df["obs_date"].duplicated().any(): flags.append(f"[{series_id}] Dup dates."); df = df.drop_duplicates("obs_date", keep="last")
    df = df.sort_values("obs_date").reset_index(drop=True)
    if (df["value"] <= 0).any(): flags.append(f"[{series_id}] Non-pos values."); df = df[df["value"] > 0].reset_index(drop=True)
    df["log_ret"] = np.log(df["value"] / df["value"].shift(1))
    spikes = df[df["log_ret"].abs() > spike_threshold]
    for _, row in spikes.iterrows(): flags.append(f"[{series_id}] Spike {row['obs_date'].strftime('%Y-%m')}: {row['log_ret']:.3f}")
    return df.drop(columns=["log_ret"], errors="ignore"), flags

def detect_revisions(series_id, new_df, old_df):
    if old_df.empty or new_df.empty: return pd.DataFrame(columns=["series_id", "obs_date", "old_value", "new_value", "detected_at"])
    old = old_df.copy(); new = new_df.copy()
    old["obs_date"] = pd.to_datetime(old["obs_date"])
    new["obs_date"] = pd.to_datetime(new["obs_date"])
    merged = pd.merge(old[["obs_date", "value"]], new[["obs_date", "value"]], on="obs_date", suffixes=("_old", "_new"))
    diffs = merged[merged["value_old"] != merged["value_new"]].copy()
    if diffs.empty: return pd.DataFrame()
    return pd.DataFrame({"series_id": series_id, "obs_date": diffs["obs_date"], "old_value": diffs["value_old"], "new_value": diffs["value_new"], "detected_at": datetime.date.today().isoformat()})

def ingest_all_monthly_commodities():
    retrieved_at = datetime.date.today().isoformat()
    price_frames, freshness_rows, revision_frames = [], [], []
    from src.db_monthly import load_monthly_table
    existing_prices = load_monthly_table("commodity_prices_monthly")
    for name, meta in COMMODITIES_MONTHLY.items():
        sid = meta["series_id"]; raw_df = load_fred_series(sid)
        if raw_df.empty: continue
        val_df, flags = validate_and_flag_series(raw_df, sid)
        for f in flags: print(f"  [FLAG] {f}")
        val_df["series_id"], val_df["commodity"], val_df["basket"], val_df["unit"], val_df["source"], val_df["retrieved_at"] = sid, name, meta["basket"], meta["unit"], meta["source"], retrieved_at
        price_frames.append(val_df)
        last_obs = val_df["obs_date"].max()
        freshness_rows.append({"series_id": sid, "commodity": name, "last_obs_date": last_obs, "retrieved_at": retrieved_at, "n_obs": len(val_df), "age_days": (datetime.datetime.now() - pd.to_datetime(last_obs)).days})
        if not existing_prices.empty and "series_id" in existing_prices.columns:
            old_sub = existing_prices[existing_prices["series_id"] == sid]
            if not old_sub.empty:
                revs = detect_revisions(sid, val_df, old_sub)
                if not revs.empty: revision_frames.append(revs)
    prices_out = pd.concat(price_frames, ignore_index=True) if price_frames else pd.DataFrame()
    revisions_out = pd.concat(revision_frames, ignore_index=True) if revision_frames else pd.DataFrame()
    return prices_out, load_monthly_fx(), pd.DataFrame(freshness_rows), revisions_out
