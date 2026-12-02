"""
Storage layer supporting Neon Postgres (via DATABASE_URL) with automatic
local CSV cache fallback so the core dashboard works out-of-the-box without Neon.
"""

import json
import os
import pandas as pd

from src.config import CACHE_DIR

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS prices (
    date DATE NOT NULL,
    commodity TEXT NOT NULL,
    close DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (date, commodity)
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
    confusion_matrix TEXT,
    run_date DATE NOT NULL,
    PRIMARY KEY (commodity, model, run_date)
);
"""


def _get_conn():
    url = os.environ.get("DATABASE_URL")
    if not url:
        return None
    try:
        import psycopg2
        return psycopg2.connect(url)
    except Exception as e:
        print(f"[WARN] Neon DB unavailable, using local cache fallback: {e}")
        return None


def _cache_path(table: str) -> str:
    return os.path.join(CACHE_DIR, f"{table}.csv")


def save_table(table: str, df: pd.DataFrame) -> None:
    """Always persist to local cache, and also upsert to Neon Postgres if DATABASE_URL is configured."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    df.to_csv(_cache_path(table), index=False)

    conn = _get_conn()
    if conn is None or df.empty:
        return

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(SCHEMA_SQL)
                cur.execute(f"DELETE FROM {table};")
                cols = list(df.columns)
                # Map 'precision' -> 'precision_score' for Postgres reserved keyword safety
                db_cols = ["precision_score" if c == "precision" else c.lower() for c in cols]
                placeholders = ", ".join(["%s"] * len(cols))
                insert_sql = f"INSERT INTO {table} ({', '.join(db_cols)}) VALUES ({placeholders})"
                rows = []
                for tup in df.itertuples(index=False, name=None):
                    rows.append(tuple(
                        json.dumps(v) if isinstance(v, (list, dict)) else (None if pd.isna(v) else v)
                        for v in tup
                    ))
                cur.executemany(insert_sql, rows)
    except Exception as e:
        print(f"[WARN] Failed writing `{table}` to Neon (local cache still saved): {e}")
    finally:
        conn.close()


def load_table(table: str) -> pd.DataFrame:
    """Load table from Neon Postgres if configured & reachable, otherwise from local cache."""
    conn = _get_conn()
    if conn is not None:
        try:
            df = pd.read_sql(f"SELECT * FROM {table}", conn)
            conn.close()
            if not df.empty:
                if "precision_score" in df.columns:
                    df = df.rename(columns={"precision_score": "precision"})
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
