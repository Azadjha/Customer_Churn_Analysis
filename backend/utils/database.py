"""SQLite persistence helpers for employee accounts and prediction history."""
import hashlib
import hmac
import re
import secrets
import sqlite3
import pandas as pd
from datetime import datetime, timedelta, timezone

from backend.paths import DATABASE_DIR, DATABASE_PATH

DB_DIR = DATABASE_DIR
DB_PATH = DATABASE_PATH
PASSWORD_ITERATIONS = 600_000
EMPLOYEE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
GMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@gmail\.com$", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"^\+?[0-9()\s.-]+$")


def _connect():
    DB_DIR.mkdir(parents=True, exist_ok=True)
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
    conn.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            employee_id        TEXT PRIMARY KEY COLLATE NOCASE,
            name               TEXT NOT NULL,
            phone_number       TEXT NOT NULL,
            gmail              TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash      TEXT NOT NULL,
            password_salt      TEXT NOT NULL,
            password_iterations INTEGER NOT NULL,
            created_at         TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS employee_sessions (
            token_hash TEXT PRIMARY KEY,
            employee_id TEXT NOT NULL COLLATE NOCASE
                REFERENCES employees(employee_id),
            expires_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def register_employee(
    employee_id: str,
    name: str,
    phone_number: str,
    gmail: str,
    password: str,
) -> None:
    employee_id = employee_id.strip()
    name = name.strip()
    phone_number = phone_number.strip()
    gmail = gmail.strip().lower()

    if not EMPLOYEE_ID_PATTERN.fullmatch(employee_id):
        raise ValueError("Employee ID must use only letters, numbers, hyphens, or underscores.")
    if not name or len(name) > 100:
        raise ValueError("Enter a name between 1 and 100 characters.")
    digits = re.sub(r"\D", "", phone_number)
    if not PHONE_PATTERN.fullmatch(phone_number) or not 7 <= len(digits) <= 15:
        raise ValueError("Enter a valid phone number with 7 to 15 digits.")
    if not GMAIL_PATTERN.fullmatch(gmail):
        raise ValueError("Enter a valid @gmail.com address.")
    if not 8 <= len(password) <= 128:
        raise ValueError("Password must be between 8 and 128 characters.")

    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    ).hex()
    conn = _connect()
    try:
        conn.execute(
            """
            INSERT INTO employees
                (employee_id, name, phone_number, gmail, password_hash,
                 password_salt, password_iterations, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                employee_id,
                name,
                phone_number,
                gmail,
                password_hash,
                salt.hex(),
                PASSWORD_ITERATIONS,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise ValueError("That employee ID or Gmail address is already registered.") from exc
    finally:
        conn.close()


def authenticate_employee(employee_id: str, password: str) -> dict | None:
    conn = _connect()
    try:
        row = conn.execute(
            """
            SELECT employee_id, name, phone_number, gmail, password_hash,
                   password_salt, password_iterations
            FROM employees
            WHERE employee_id = ?
            """,
            (employee_id.strip(),),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    stored_hash = row[4]
    salt = bytes.fromhex(row[5])
    iterations = row[6]
    candidate_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    ).hex()
    if not hmac.compare_digest(candidate_hash, stored_hash):
        return None

    return {
        "employee_id": row[0],
        "name": row[1],
        "phone_number": row[2],
        "gmail": row[3],
    }


def create_employee_session(employee_id: str) -> str:
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(hours=24)).isoformat(timespec="seconds")
    conn = _connect()
    try:
        conn.execute(
            "DELETE FROM employee_sessions WHERE expires_at <= ?",
            (now.isoformat(timespec="seconds"),),
        )
        employee = conn.execute(
            "SELECT employee_id FROM employees WHERE employee_id = ?",
            (employee_id.strip(),),
        ).fetchone()
        if employee is None:
            raise ValueError("Employee account does not exist.")
        conn.execute(
            """
            INSERT INTO employee_sessions (token_hash, employee_id, expires_at)
            VALUES (?, ?, ?)
            """,
            (token_hash, employee[0], expires_at),
        )
        conn.commit()
    finally:
        conn.close()
    return token


def get_employee_for_session(token: str) -> dict | None:
    if not token:
        return None

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn = _connect()
    try:
        row = conn.execute(
            """
            SELECT e.employee_id, e.name, e.gmail
            FROM employee_sessions AS s
            JOIN employees AS e ON e.employee_id = s.employee_id
            WHERE s.token_hash = ? AND s.expires_at > ?
            """,
            (token_hash, now),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None
    return {"employee_id": row[0], "name": row[1], "gmail": row[2]}


def revoke_employee_session(token: str) -> None:
    if not token:
        return

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    conn = _connect()
    try:
        conn.execute(
            "DELETE FROM employee_sessions WHERE token_hash = ?",
            (token_hash,),
        )
        conn.commit()
    finally:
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

