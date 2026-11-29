"""database.py – all SQLite CRUD helpers for prediction history."""
import os
import sqlite3
import pandas as pd
from datetime import datetime

DB_DIR  = os.path.join(os.path.dirname(__file__), "..", "..", "data")
DB_PATH = os.path.join(DB_DIR, "churn.db")


def _connect():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    return conn


def init_db():
    """Create tables if they don't already exist."""
    conn = _connect()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS prediction_history (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id      TEXT,
            predicted_at     TEXT,
            churn_probability REAL,
            risk_level       TEXT,
            tenure           REAL,
            monthly_charges  REAL,
            contract         TEXT,
            internet_service TEXT,
            tech_support     TEXT,
            notes            TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS batch_runs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            run_at       TEXT,
            filename     TEXT,
            total_rows   INTEGER,
            churn_count  INTEGER
        )
    """)
    conn.commit()
    conn.close()


def save_prediction(customer_id, prob, risk, tenure, monthly, contract,
                    internet, tech_support, notes=""):
    conn = _connect()
    conn.execute("""
        INSERT INTO prediction_history
        (customer_id, predicted_at, churn_probability, risk_level,
         tenure, monthly_charges, contract, internet_service, tech_support, notes)
        VALUES (?,?,?,?,?,?,?,?,?,?)
    """, (customer_id, datetime.now().isoformat(timespec="seconds"),
          round(float(prob), 4), risk,
          float(tenure), float(monthly), contract, internet, tech_support, notes))
    conn.commit()
    conn.close()


def get_history(risk_filter=None, days=None) -> pd.DataFrame:
    conn = _connect()
    query = "SELECT * FROM prediction_history"
    clauses = []
    if risk_filter and risk_filter != "All":
        clauses.append(f"risk_level = '{risk_filter}'")
    if days:
        clauses.append(f"predicted_at >= datetime('now', '-{days} days')")
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY predicted_at DESC"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def delete_record(record_id: int):
    conn = _connect()
    conn.execute("DELETE FROM prediction_history WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()


def get_summary_stats() -> dict:
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*), AVG(churn_probability) FROM prediction_history")
    total, avg_prob = cur.fetchone()
    cur.execute("SELECT COUNT(*) FROM prediction_history WHERE risk_level='High'")
    high = cur.fetchone()[0]
    conn.close()
    return {"total": total or 0, "avg_prob": avg_prob or 0.0, "high_risk": high or 0}

