"""Database storage layer for monthly Stratum tables."""
import json, os, datetime, pandas as pd
from src.config import CACHE_DIR
from src.db import _get_conn

MONTHLY_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS commodity_prices_monthly (series_id TEXT NOT NULL, commodity TEXT NOT NULL, basket TEXT NOT NULL, obs_date DATE NOT NULL, value DOUBLE PRECISION NOT NULL, unit TEXT, source TEXT, retrieved_at DATE, PRIMARY KEY (series_id, obs_date));
CREATE TABLE IF NOT EXISTS fx_usdidr_monthly (obs_date DATE NOT NULL PRIMARY KEY, fx_mean DOUBLE PRECISION NOT NULL, n_days INTEGER, source TEXT, retrieved_at DATE, is_missing BOOLEAN);
CREATE TABLE IF NOT EXISTS data_freshness (series_id TEXT NOT NULL PRIMARY KEY, commodity TEXT NOT NULL, last_obs_date DATE NOT NULL, retrieved_at DATE NOT NULL, n_obs INTEGER, age_days INTEGER);
CREATE TABLE IF NOT EXISTS price_revisions (series_id TEXT NOT NULL, obs_date DATE NOT NULL, old_value DOUBLE PRECISION, new_value DOUBLE PRECISION, detected_at DATE NOT NULL, PRIMARY KEY (series_id, obs_date, detected_at));
CREATE TABLE IF NOT EXISTS forecast_log (kind TEXT NOT NULL, data_vintage DATE NOT NULL, run_date DATE NOT NULL, series_id TEXT NOT NULL, model TEXT NOT NULL, horizon INTEGER NOT NULL, target_date DATE NOT NULL, yhat DOUBLE PRECISION NOT NULL, lower DOUBLE PRECISION, upper DOUBLE PRECISION, interval_method TEXT, interval_level DOUBLE PRECISION, PRIMARY KEY (kind, data_vintage, series_id, model, horizon, target_date));
CREATE TABLE IF NOT EXISTS metrics_monthly (run_date DATE NOT NULL, data_vintage DATE NOT NULL, series_id TEXT NOT NULL, model TEXT NOT NULL, horizon INTEGER NOT NULL, mae DOUBLE PRECISION, rmse DOUBLE PRECISION, mape DOUBLE PRECISION, PRIMARY KEY (run_date, data_vintage, series_id, model, horizon));
"""

def _monthly_cache_path(table): return os.path.join(CACHE_DIR, f"{table}.csv")

def save_monthly_table(table: str, df: pd.DataFrame, key_cols: list[str]) -> bool:
    if df.empty: return False
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = _monthly_cache_path(table)
    if os.path.exists(path):
        try:
            old_df = pd.read_csv(path)
            combined = pd.concat([old_df, df], ignore_index=True)
            df_to_save = combined.drop_duplicates(subset=key_cols, keep="last").sort_values(key_cols).reset_index(drop=True)
        except Exception: df_to_save = df
    else: df_to_save = df
    df_to_save.to_csv(path, index=False)
    conn = _get_conn()
    if conn is None: return False
    try:
        from psycopg2.extras import execute_values
        with conn:
            with conn.cursor() as cur:
                cur.execute(MONTHLY_SCHEMA_SQL)
                cols = list(df.columns); db_cols = [c.lower() for c in cols]
                if table == "forecast_log": conflict_cols = "kind, data_vintage, series_id, model, horizon, target_date"; update = "DO NOTHING"
                elif table == "data_freshness": conflict_cols = "series_id"; update = "DO UPDATE SET last_obs_date = EXCLUDED.last_obs_date, retrieved_at = EXCLUDED.retrieved_at, n_obs = EXCLUDED.n_obs, age_days = EXCLUDED.age_days"
                else: conflict_cols = ", ".join(key_cols); update = "DO UPDATE SET value = EXCLUDED.value" if table == "commodity_prices_monthly" else "DO NOTHING"
                sql = f"INSERT INTO {table} ({', '.join(db_cols)}) VALUES %s ON CONFLICT ({conflict_cols}) {update}"
                rows = []
                for tup in df.itertuples(index=False, name=None):
                    clean = []
                    for v in tup:
                        if isinstance(v, (pd.Timestamp, datetime.date)): clean.append(str(v)[:10])
                        elif pd.isna(v): clean.append(None)
                        else: clean.append(v)
                    rows.append(tuple(clean))
                execute_values(cur, sql, rows)
        return True
    except Exception as e: print(f"[WARN] Failed Neon write {table}: {e}"); return False
    finally: conn.close()

def load_monthly_table(table: str) -> pd.DataFrame:
    conn = _get_conn()
    if conn is not None:
        try:
            with conn.cursor() as cur:
                cur.execute(f"SELECT * FROM {table}")
                cols = [d[0] for d in cur.description]
                data = cur.fetchall()
            conn.close()
            if data: return pd.DataFrame(data, columns=cols)
        except Exception: conn.close()
    path = _monthly_cache_path(table)
    if os.path.exists(path):
        df = pd.read_csv(path)
        for col in ("obs_date", "target_date", "data_vintage", "run_date", "last_obs_date", "retrieved_at", "detected_at"):
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce").astype('datetime64[ns]')
        return df
    return pd.DataFrame()

def load_forecast_log(kind: str = "live") -> pd.DataFrame:
    df = load_monthly_table("forecast_log")
    if df.empty or "kind" not in df.columns: return pd.DataFrame()
    return df[df["kind"] == kind].reset_index(drop=True)