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
CREATE TABLE IF NOT EXISTS metrics_monthly (run_date DATE NOT NULL, data_vintage DATE NOT NULL, series_id TEXT NOT NULL, model TEXT NOT NULL, horizon INTEGER NOT NULL, mae_mean DOUBLE PRECISION, mae_ratio_mean DOUBLE PRECISION, mae_ratio_std DOUBLE PRECISION, win_rate_vs_naive DOUBLE PRECISION, coverage_95 DOUBLE PRECISION, n INTEGER, PRIMARY KEY (run_date, data_vintage, series_id, model, horizon));
CREATE TABLE IF NOT EXISTS eda_tests (series_id TEXT NOT NULL PRIMARY KEY, commodity TEXT, n_obs INTEGER, start_date DATE, end_date DATE, adf_stat_level DOUBLE PRECISION, adf_p_level DOUBLE PRECISION, kpss_stat_level DOUBLE PRECISION, kpss_p_level DOUBLE PRECISION, adf_stat_diff DOUBLE PRECISION, adf_p_diff DOUBLE PRECISION, acf_lag12_diff DOUBLE PRECISION, seasonal_strength_fs DOUBLE PRECISION, arch_lm_stat DOUBLE PRECISION, arch_lm_p DOUBLE PRECISION, ljungbox_p_lag12 DOUBLE PRECISION, model_decision TEXT, decision_reason TEXT);
CREATE TABLE IF NOT EXISTS regime_metrics (run_date DATE NOT NULL, series_id TEXT NOT NULL, commodity TEXT, model TEXT NOT NULL, auc DOUBLE PRECISION, balanced_accuracy DOUBLE PRECISION, n_train INTEGER, n_test INTEGER, positive_rate_test DOUBLE PRECISION, PRIMARY KEY (run_date, series_id, model));
CREATE TABLE IF NOT EXISTS regime_lr_coefs (run_date DATE NOT NULL, series_id TEXT NOT NULL, commodity TEXT, feature TEXT NOT NULL, coef DOUBLE PRECISION, PRIMARY KEY (run_date, series_id, feature));
CREATE TABLE IF NOT EXISTS regime_prob (run_date DATE NOT NULL, series_id TEXT NOT NULL, commodity TEXT, as_of_date DATE, target_month DATE, model TEXT NOT NULL, prob_high_next DOUBLE PRECISION, threshold DOUBLE PRECISION, n_train INTEGER, PRIMARY KEY (run_date, series_id, model));
"""

def _monthly_cache_path(table): return os.path.join(CACHE_DIR, f"{table}.csv")

def save_monthly_table(table: str, df: pd.DataFrame, key_cols: list[str]) -> bool:
    if df.empty: return False
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = _monthly_cache_path(table)
    # Normalize date-like columns for stable dedup
    df = df.copy()
    for col in ("obs_date", "target_date", "target_month", "as_of_date", "data_vintage", "run_date", "last_obs_date", "retrieved_at", "detected_at"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d")
    if os.path.exists(path):
        try:
            old_df = pd.read_csv(path)
            for col in ("obs_date", "target_date", "target_month", "as_of_date", "data_vintage", "run_date", "last_obs_date", "retrieved_at", "detected_at"):
                if col in old_df.columns:
                    old_df[col] = pd.to_datetime(old_df[col], errors="coerce", format="mixed").dt.strftime("%Y-%m-%d")
            combined = pd.concat([old_df, df], ignore_index=True)
            df_to_save = combined.drop_duplicates(subset=key_cols, keep="last").sort_values(key_cols).reset_index(drop=True)
        except Exception: df_to_save = df.drop_duplicates(subset=key_cols, keep="last").reset_index(drop=True)
    else: df_to_save = df.drop_duplicates(subset=key_cols, keep="last").reset_index(drop=True)
    tmp_path = path + ".tmp"
    df_to_save.to_csv(tmp_path, index=False)
    os.replace(tmp_path, path)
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
    # Prefer local CSV cache for fast dashboard loads (CSV is written first by pipeline).
    # Fall back to Neon when local cache is missing.
    path = _monthly_cache_path(table)
    if os.path.exists(path):
        try:
            df = pd.read_csv(path)
            for col in ("obs_date", "target_date", "target_month", "as_of_date", "data_vintage", "run_date", "last_obs_date", "retrieved_at", "detected_at"):
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors="coerce").astype('datetime64[ns]')
            return df
        except Exception:
            pass

    conn = _get_conn()
    if conn is not None:
        try:
            with conn.cursor() as cur:
                cur.execute(f"SELECT * FROM {table}")
                cols = [d[0] for d in cur.description]
                data = cur.fetchall()
            conn.close()
            if data:
                return pd.DataFrame(data, columns=cols)
        except Exception:
            try:
                conn.close()
            except Exception:
                pass
    return pd.DataFrame()

def load_forecast_log(kind: str = "live") -> pd.DataFrame:
    df = load_monthly_table("forecast_log")
    if df.empty or "kind" not in df.columns: return pd.DataFrame()
    return df[df["kind"] == kind].reset_index(drop=True)