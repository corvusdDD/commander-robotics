
"""Commander Robotics - Execution History Auditor V1.1.

Read-only integrity checks for persisted execution event history.
Simulation only. No physical robot control.
"""

import json
import math
import sqlite3
from pathlib import Path


from robot_coordination.execution_event_log import (
    VALID_EVENT_TYPES
)


class ExecutionHistoryAuditor:
    """Audit persisted execution events without modifying the database."""

    def __init__(self, database_path):
        self.database_path = Path(database_path).resolve()

        if not self.database_path.is_file():
            raise FileNotFoundError(
                f"Database file does not exist: {self.database_path}"
            )

    def _error_report(self, execution_id, issue_type, message):
        return {
            "execution_id": execution_id,
            "event_count": 0,
            "is_valid": False,
            "issues": [
                {
                    "type": issue_type,
                    "message": message,
                }
            ],
        }

    def audit_execution(self, execution_id):
        """Return an integrity report for one execution."""

        if not isinstance(execution_id, str) or not execution_id.strip():
            raise ValueError("execution_id cannot be empty")

        database_uri = (
            f"{self.database_path.as_uri()}?mode=ro"
        )

        try:
            connection = sqlite3.connect(
                database_uri,
                uri=True,
                timeout=10
            )
            connection.row_factory = sqlite3.Row

            try:
                table = connection.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    AND name = 'execution_events'
                    """
                ).fetchone()

                if table is None:
                    return self._error_report(
                        execution_id,
                        "database_schema_error",
                        "execution_events table does not exist",
                    )

                rows = connection.execute(
                    """
                    SELECT
                        execution_id,
                        event_id,
                        event_type,
                        timestamp,
                        simulation_time,
                        task_id,
                        robot_id,
                        details
                    FROM execution_events
                    WHERE execution_id = ?
                    ORDER BY event_id ASC
                    """,
                    (execution_id,)
                ).fetchall()

            finally:
                connection.close()

        except sqlite3.Error as exc:
            return self._error_report(
                execution_id,
                "database_read_error",
                str(exc),
            )

        issues = []

        if not rows:
            return {
                "execution_id": execution_id,
                "event_count": 0,
                "is_valid": False,
                "issues": [
                    {
                        "type": "empty_history",
                    }
                ],
            }

        # Check event ID sequence.
        expected_id = 1

        for row in rows:
            event_id = row["event_id"]

            if (
                isinstance(event_id, bool)
                or not isinstance(event_id, int)
                or event_id != expected_id
            ):
                issues.append({
                    "type": "event_id_gap",
                    "expected_event_id": expected_id,
                    "actual_event_id": event_id,
                })

            if (
                isinstance(event_id, int)
                and not isinstance(event_id, bool)
            ):
                expected_id = event_id + 1

        # Check event contents and simulation time ordering.
        previous_simulation_time = None

        for row in rows:
            event_id = row["event_id"]
            event_type = row["event_type"]

            if event_type not in VALID_EVENT_TYPES:
                issues.append({
                    "type": "invalid_event_type",
                    "event_id": event_id,
                    "actual_event_type": event_type,
                })

            try:
                details = json.loads(row["details"])

                if not isinstance(details, dict):
                    raise ValueError(
                        "Event details must be a JSON object"
                    )

            except (TypeError, ValueError):
                issues.append({
                    "type": "invalid_event_details",
                    "event_id": event_id,
                })

            simulation_time = row["simulation_time"]

            if simulation_time is None:
                continue

            if (
                isinstance(simulation_time, bool)
                or not isinstance(simulation_time, (int, float))
            ):
                issues.append({
                    "type": "invalid_simulation_time",
                    "event_id": event_id,
                    "actual_simulation_time": simulation_time,
                })
                continue

            try:
                valid_time = (
                    math.isfinite(simulation_time)
                    and simulation_time >= 0
                )
            except (OverflowError, TypeError, ValueError):
                valid_time = False

            if not valid_time:
                issues.append({
                    "type": "invalid_simulation_time",
                    "event_id": event_id,
                    "actual_simulation_time": simulation_time,
                })
                continue

            if (
                previous_simulation_time is not None
                and simulation_time < previous_simulation_time
            ):
                issues.append({
                    "type": "simulation_time_regression",
                    "event_id": event_id,
                    "previous_simulation_time": previous_simulation_time,
                    "actual_simulation_time": simulation_time,
                })

            previous_simulation_time = simulation_time

        return {
            "execution_id": execution_id,
            "event_count": len(rows),
            "is_valid": len(issues) == 0,
            "issues": issues,
        }
