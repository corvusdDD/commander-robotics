
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone

from robot_coordination.execution_event_store import (
    ExecutionEventStore
)
from robot_coordination.execution_history_auditor import (
    ExecutionHistoryAuditor
)


class TestExecutionHistoryAuditor(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_dir.name)
            / "test_execution.db"
        )

        self.store = ExecutionEventStore(
            self.database_path
        )

        self.auditor = ExecutionHistoryAuditor(
            self.database_path
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def make_event(
        self,
        simulation_time=0.0,
        event_type="task_started",
        details=None
    ):
        return {
            "event_id": 0,
            "execution_id": "EXEC-001",
            "event_type": event_type,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "simulation_time": simulation_time,
            "task_id": "T1",
            "robot_id": "R1",
            "details": details or {
                "message": "Test event"
            }
        }

    def append_events(self, times):
        self.store.append_events([
            self.make_event(simulation_time=value)
            for value in times
        ])

    def execute_sql(self, query, parameters=()):
        import sqlite3

        connection = sqlite3.connect(
            str(self.database_path)
        )

        try:
            connection.execute(query, parameters)
            connection.commit()
        finally:
            connection.close()

    def test_valid_history_passes_audit(self):
        self.append_events([0.0, 1.0, 2.0])

        report = self.auditor.audit_execution(
            "EXEC-001"
        )

        self.assertTrue(report["is_valid"])
        self.assertEqual(report["event_count"], 3)
        self.assertEqual(report["issues"], [])

    def test_missing_event_id_is_detected(self):
        self.append_events([0.0, 1.0, 2.0])

        self.execute_sql(
            """
            DELETE FROM execution_events
            WHERE execution_id = ?
            AND event_id = ?
            """,
            ("EXEC-001", 2)
        )

        report = self.auditor.audit_execution(
            "EXEC-001"
        )

        self.assertFalse(report["is_valid"])
        self.assertTrue(
            any(
                issue["type"] == "event_id_gap"
                for issue in report["issues"]
            )
        )

    def test_simulation_time_regression_is_detected(self):
        self.append_events([2.0, 1.0, 3.0])

        report = self.auditor.audit_execution(
            "EXEC-001"
        )

        self.assertFalse(report["is_valid"])
        self.assertTrue(
            any(
                issue["type"] == "simulation_time_regression"
                for issue in report["issues"]
            )
        )

    def test_invalid_event_type_is_detected(self):
        self.store.append_event(
            self.make_event()
        )

        self.execute_sql(
            """
            UPDATE execution_events
            SET event_type = ?
            WHERE execution_id = ?
            AND event_id = ?
            """,
            ("unknown_event", "EXEC-001", 1)
        )

        report = self.auditor.audit_execution(
            "EXEC-001"
        )

        self.assertFalse(report["is_valid"])
        self.assertTrue(
            any(
                issue["type"] == "invalid_event_type"
                for issue in report["issues"]
            )
        )

    def test_invalid_event_details_are_detected(self):
        self.store.append_event(
            self.make_event()
        )

        self.execute_sql(
            """
            UPDATE execution_events
            SET details = ?
            WHERE execution_id = ?
            AND event_id = ?
            """,
            ("{invalid-json", "EXEC-001", 1)
        )

        report = self.auditor.audit_execution(
            "EXEC-001"
        )

        self.assertFalse(report["is_valid"])
        self.assertTrue(
            any(
                issue["type"] == "invalid_event_details"
                for issue in report["issues"]
            )
        )

    def test_negative_simulation_time_is_detected(self):
        self.store.append_event(
            self.make_event()
        )

        self.execute_sql(
            """
            UPDATE execution_events
            SET simulation_time = ?
            WHERE execution_id = ?
            AND event_id = ?
            """,
            (-1.0, "EXEC-001", 1)
        )

        report = self.auditor.audit_execution(
            "EXEC-001"
        )

        self.assertFalse(report["is_valid"])
        self.assertTrue(
            any(
                issue["type"] == "invalid_simulation_time"
                for issue in report["issues"]
            )
        )

    def test_empty_history_is_detected(self):
        report = self.auditor.audit_execution(
            "EXEC-EMPTY"
        )

        self.assertFalse(report["is_valid"])
        self.assertEqual(report["event_count"], 0)

        self.assertTrue(
            any(
                issue["type"] == "empty_history"
                for issue in report["issues"]
            )
        )

    def test_database_without_event_table_returns_schema_error(self):
        import sqlite3

        empty_database = (
            Path(self.temp_dir.name)
            / "empty.db"
        )

        connection = sqlite3.connect(str(empty_database))
        connection.close()

        auditor = ExecutionHistoryAuditor(empty_database)

        report = auditor.audit_execution("EXEC-001")

        self.assertFalse(report["is_valid"])
        self.assertEqual(report["event_count"], 0)
        self.assertEqual(
            report["issues"][0]["type"],
            "database_schema_error"
        )

    def test_auditor_does_not_modify_database(self):
        import hashlib

        def file_hash(path):
            digest = hashlib.sha256()

            with open(path, "rb") as file:
                for chunk in iter(
                    lambda: file.read(8192),
                    b""
                ):
                    digest.update(chunk)

            return digest.hexdigest()

        self.append_events([0.0, 1.0])

        before_hash = file_hash(self.database_path)

        report = self.auditor.audit_execution("EXEC-001")

        after_hash = file_hash(self.database_path)

        self.assertTrue(report["is_valid"])
        self.assertEqual(before_hash, after_hash)

    def test_auditor_rejects_non_finite_simulation_time(self):
        self.store.append_event(self.make_event())

        for invalid_time in (float("inf"), float("-inf")):
            self.execute_sql(
                """
                UPDATE execution_events
                SET simulation_time = ?
                WHERE execution_id = ?
                AND event_id = ?
                """,
                (invalid_time, "EXEC-001", 1)
            )

            report = self.auditor.audit_execution("EXEC-001")

            self.assertFalse(report["is_valid"])
            self.assertTrue(
                any(
                    issue["type"] == "invalid_simulation_time"
                    for issue in report["issues"]
                )
            )

if __name__ == "__main__":
    unittest.main()
