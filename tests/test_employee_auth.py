import sqlite3
import hashlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.utils import database


class EmployeeAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_dir = database.DB_DIR
        self.original_db_path = database.DB_PATH
        database.DB_DIR = Path(self.temp_dir.name)
        database.DB_PATH = database.DB_DIR / "test.db"
        database.init_db()

    def tearDown(self):
        database.DB_DIR = self.original_db_dir
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_password_is_hashed_and_login_checks_credentials(self):
        database.register_employee(
            "EMP-100",
            "Test Employee",
            "+1 555 123 4567",
            "employee@gmail.com",
            "secure-password",
        )

        connection = sqlite3.connect(database.DB_PATH)
        try:
            row = connection.execute(
                "SELECT password_hash, password_salt FROM employees WHERE employee_id = ?",
                ("EMP-100",),
            ).fetchone()
        finally:
            connection.close()

        self.assertNotEqual(row[0], "secure-password")
        self.assertNotEqual(row[1], "")
        self.assertEqual(
            database.authenticate_employee("emp-100", "secure-password")["name"],
            "Test Employee",
        )
        self.assertIsNone(database.authenticate_employee("EMP-100", "wrong-password"))

    def test_duplicate_employee_id_is_rejected(self):
        database.register_employee(
            "EMP-100",
            "Test Employee",
            "+1 555 123 4567",
            "employee@gmail.com",
            "secure-password",
        )

        with self.assertRaisesRegex(ValueError, "already registered"):
            database.register_employee(
                "emp-100",
                "Another Employee",
                "+1 555 123 4568",
                "another@gmail.com",
                "another-password",
            )

    def test_registration_rejects_non_gmail_addresses(self):
        with self.assertRaisesRegex(ValueError, "@gmail.com"):
            database.register_employee(
                "EMP-200",
                "Test Employee",
                "+1 555 123 4567",
                "employee@example.com",
                "secure-password",
            )

    def test_employee_session_is_restored_and_revoked(self):
        database.register_employee(
            "EMP-300",
            "Test Employee",
            "+1 555 123 4567",
            "employee@gmail.com",
            "secure-password",
        )

        token = database.create_employee_session("EMP-300")

        self.assertEqual(
            database.get_employee_for_session(token)["employee_id"],
            "EMP-300",
        )
        connection = sqlite3.connect(database.DB_PATH)
        try:
            stored_hash = connection.execute(
                "SELECT token_hash FROM employee_sessions"
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(stored_hash, hashlib.sha256(token.encode("utf-8")).hexdigest())
        self.assertNotEqual(stored_hash, token)

        database.revoke_employee_session(token)
        self.assertIsNone(database.get_employee_for_session(token))

    def test_expired_employee_session_is_rejected(self):
        database.register_employee(
            "EMP-400",
            "Test Employee",
            "+1 555 123 4567",
            "employee@gmail.com",
            "secure-password",
        )
        token = database.create_employee_session("EMP-400")
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

        connection = sqlite3.connect(database.DB_PATH)
        try:
            connection.execute(
                "UPDATE employee_sessions SET expires_at = ? WHERE token_hash = ?",
                (
                    (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(
                        timespec="seconds"
                    ),
                    token_hash,
                ),
            )
            connection.commit()
        finally:
            connection.close()

        self.assertIsNone(database.get_employee_for_session(token))

    def test_employee_table_is_added_without_erasing_prediction_history(self):
        database.save_prediction(
            "EXISTING-1",
            0.42,
            "Medium",
            12,
            80,
            "Month-to-month",
            "Fiber optic",
            "No",
        )

        database.init_db()
        connection = sqlite3.connect(database.DB_PATH)
        try:
            history_count = connection.execute(
                "SELECT COUNT(*) FROM prediction_history"
            ).fetchone()[0]
            employee_table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'employees'"
            ).fetchone()
        finally:
            connection.close()

        self.assertEqual(history_count, 1)
        self.assertIsNotNone(employee_table)


if __name__ == "__main__":
    unittest.main()
