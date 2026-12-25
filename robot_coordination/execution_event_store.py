
"""Commander Robotics - SQLite Execution Event Store V2.0.

Persistent storage for simulated robot execution events.
Simulation only. No physical robot control.
"""

import json
import sqlite3
from pathlib import Path
from typing import Optional
from contextlib import contextmanager


DEFAULT_DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "commander_execution.db"
)


class ExecutionEventStore:
    """Persist and query execution events using SQLite."""

    def __init__(self, database_path=None):
        self.database_path = Path(
            database_path or DEFAULT_DB_PATH
        ).resolve()

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._initialize_database()

    @contextmanager
    def _connect(self):
        """Open a database connection and always close it."""

        connection = sqlite3.connect(
            str(self.database_path),
            timeout=10
        )

        connection.row_factory = sqlite3.Row

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize_database(self):
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS execution_events (
                    execution_id TEXT NOT NULL,
                    event_id INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    simulation_time REAL,
                    task_id TEXT,
                    robot_id TEXT,
                    details TEXT NOT NULL,
                    PRIMARY KEY (execution_id, event_id)
                )
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_execution_events_task
                ON execution_events (
                    execution_id,
                    task_id
                )
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_execution_events_type
                ON execution_events (
                    execution_id,
                    event_type
                )
                """
            )



    def append_event(self, event):
        results = self.append_events([event])
        return results[0]

    def append_events(self, events):
        """Append multiple events in one SQLite transaction."""

        stored_events = []

        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")

            for event in events:
                stored_event = dict(event)

                row = connection.execute(
                    """
                    SELECT COALESCE(MAX(event_id), 0) + 1
                    FROM execution_events
                    WHERE execution_id = ?
                    """,
                    (stored_event["execution_id"],)
                ).fetchone()

                stored_event["event_id"] = row[0]

                connection.execute(
                    """
                    INSERT INTO execution_events (
                        execution_id,
                        event_id,
                        event_type,
                        timestamp,
                        simulation_time,
                        task_id,
                        robot_id,
                        details
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        stored_event["execution_id"],
                        stored_event["event_id"],
                        stored_event["event_type"],
                        stored_event["timestamp"],
                        stored_event["simulation_time"],
                        stored_event["task_id"],
                        stored_event["robot_id"],
                        json.dumps(
                            stored_event["details"],
                            ensure_ascii=False
                        ),
                    )
                )

                stored_events.append(stored_event)

        return stored_events



    def get_events(
        self,
        execution_id,
        event_type: Optional[str] = None,
        task_id: Optional[str] = None
    ):
        """Retrieve events for one execution, in event order."""

        query = """
            SELECT *
            FROM execution_events
            WHERE execution_id = ?
        """

        parameters = [execution_id]

        if event_type is not None:
            query += " AND event_type = ?"
            parameters.append(event_type)

        if task_id is not None:
            query += " AND task_id = ?"
            parameters.append(task_id)

        query += " ORDER BY event_id ASC"

        with self._connect() as connection:
            rows = connection.execute(
                query,
                parameters
            ).fetchall()

        results = []

        for row in rows:
            event = dict(row)
            event["details"] = json.loads(
                event["details"]
            )
            results.append(event)

        return results

    def get_event_count(self, execution_id):
        """Return the number of events for one execution."""

        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT COUNT(*)
                FROM execution_events
                WHERE execution_id = ?
                """,
                (execution_id,)
            ).fetchone()

        return row[0]

    def get_all_executions(self):
        """Return all execution IDs stored in the database."""

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT DISTINCT execution_id
                FROM execution_events
                ORDER BY execution_id
                """
            ).fetchall()

        return [
            row["execution_id"]
            for row in rows
        ]

    def clear_execution(self, execution_id):
        """Delete events belonging to one execution only."""

        with self._connect() as connection:
            connection.execute(
                """
                DELETE FROM execution_events
                WHERE execution_id = ?
                """,
                (execution_id,)
            )
