"""
Storage layer supporting Neon Postgres (via DATABASE_URL in env, .env, or Streamlit secrets)
with automatic local CSV cache fallback so the core dashboard works out-of-the-box without Neon.
"""

import json
import os
import pandas as pd

from src.config import CACHE_DIR, ROOT_DIR

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS prices (
    date DATE NOT NULL,
    commodity TEXT NOT NULL,
    close DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (date, commodity)
);

CREATE TABLE IF NOT EXISTS fx_usdidr (
    date DATE NOT NULL PRIMARY KEY,
    fx_close DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS forecasts (
    commodity TEXT NOT NULL,
    model TEXT NOT NULL,
    date DATE NOT NULL,
    yhat DOUBLE PRECISION NOT NULL,
    lower DOUBLE PRECISION,
    upper DOUBLE PRECISION,
    run_date DATE NOT NULL,
    PRIMARY KEY (commodity, model, date, run_date)
);

CREATE TABLE IF NOT EXISTS metrics (
    commodity TEXT NOT NULL,
    model TEXT NOT NULL,
    mae DOUBLE PRECISION,
    rmse DOUBLE PRECISION,
    mape DOUBLE PRECISION,
    mase DOUBLE PRECISION,
    run_date DATE NOT NULL,
    PRIMARY KEY (commodity, model, run_date)
);

CREATE TABLE IF NOT EXISTS clf_metrics (
    commodity TEXT NOT NULL,
    model TEXT NOT NULL,
    accuracy DOUBLE PRECISION,
    precision_score DOUBLE PRECISION,
    recall DOUBLE PRECISION,
    f1 DOUBLE PRECISION,
    roc_auc DOUBLE PRECISION,
    train_accuracy DOUBLE PRECISION,
    confusion_matrix TEXT,
    run_date DATE NOT NULL,
    PRIMARY KEY (commodity, model, run_date)
);

CREATE TABLE IF NOT EXISTS feature_importance (
    commodity TEXT NOT NULL,
    feature TEXT NOT NULL,
    importance DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (commodity, feature)
);
"""


def _load_dotenv_database_url() -> str | None:
    """Read DATABASE_URL from process env, .env file, or Streamlit secrets."""
    url = os.environ.get("DATABASE_URL")
    if url:
        return url.strip()

    for env_name in (".env.local", ".env"):
        env_path = os.path.join(ROOT_DIR, env_name)
        if os.path.exists(env_path):
            with open(env_path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    if k.strip() == "DATABASE_URL":
                        val = v.strip().strip('"').strip("'")
                        if val:
                            return val

    try:
        import streamlit as st
        if "DATABASE_URL" in st.secrets:
            return str(st.secrets["DATABASE_URL"]).strip()
    except Exception:
        pass

    return None


_NEON_STATE = {"available": None, "last_fail_ts": 0.0}


def _get_conn():
    """Return a Neon connection when configured/available.

    Performance note: avoid retrying slow/unavailable Neon connections on every
    table load. After a failure, use local CSV cache for a short cooldown.
    """
    import time

    url = _load_dotenv_database_url()
    if not url:
        return None

    now = time.time()
    # Cooldown failed connections for 120s to keep UI responsive.
    if _NEON_STATE["available"] is False and (now - float(_NEON_STATE["last_fail_ts"])) < 120:
        return None

    try:
        import psycopg2

        conn = psycopg2.connect(url, connect_timeout=3)
        _NEON_STATE["available"] = True
        return conn
    except Exception as e:
        _NEON_STATE["available"] = False
        _NEON_STATE["last_fail_ts"] = now
        print(f"[WARN] Neon DB unavailable, using local cache fallback: {e}")
        return None


def _cache_path(table: str) -> str:
    return os.path.join(CACHE_DIR, f"{table}.csv")


def save_table(table: str, df: pd.DataFrame) -> bool:
    """
    Persist to local CSV cache and also sync to Neon Postgres if DATABASE_URL is configured.
    Returns True if synced to Neon Postgres, False if local-only.
    """
    os.makedirs(CACHE_DIR, exist_ok=True)
    df.to_csv(_cache_path(table), index=False)

    conn = _get_conn()
    if conn is None or df.empty:
        return False

    try:
        from psycopg2.extras import execute_values

        with conn:
            with conn.cursor() as cur:
                cur.execute(SCHEMA_SQL)
                cur.execute(f"TRUNCATE TABLE {table};")
                cols = list(df.columns)
                db_cols = ["precision_score" if c == "precision" else c.lower() for c in cols]
                insert_sql = f"INSERT INTO {table} ({', '.join(db_cols)}) VALUES %s"
                rows = []
                for tup in df.itertuples(index=False, name=None):
                    clean_row = []
                    for v in tup:
                        if isinstance(v, (list, dict)):
                            clean_row.append(json.dumps(v))
                        elif isinstance(v, pd.Timestamp):
                            clean_row.append(v.date())
                        elif pd.isna(v):
                            clean_row.append(None)
                        else:
                            clean_row.append(v.item() if hasattr(v, "item") else v)
                    rows.append(tuple(clean_row))
                execute_values(cur, insert_sql, rows, page_size=1000)
        return True
    except Exception as e:
        print(f"[WARN] Failed writing `{table}` to Neon (local cache still saved): {e}")
        return False
    finally:
        conn.close()


def load_table(table: str) -> pd.DataFrame:
    """Load table from Neon Postgres if configured & reachable, otherwise from local CSV cache."""
    conn = _get_conn()
    if conn is not None:
        try:
            with conn.cursor() as cur:
                cur.execute(f"SELECT * FROM {table}")
                cols = [desc[0] for desc in cur.description]
                data = cur.fetchall()
            conn.close()
            if data:
                df = pd.DataFrame(data, columns=cols)
                # Normalize column names back to contract casing
                rename_map = {
                    "precision_score": "precision",
                    "mae": "MAE",
                    "rmse": "RMSE",
                    "mape": "MAPE",
                    "mase": "MASE",
                }
                df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
                if "date" in df.columns:
                    df["date"] = pd.to_datetime(df["date"])
                return df
        except Exception:
            conn.close()

    path = _cache_path(table)
    if os.path.exists(path):
        df = pd.read_csv(path)
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        return df
    return pd.DataFrame()
