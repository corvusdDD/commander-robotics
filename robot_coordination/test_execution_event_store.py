
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone

from robot_coordination.execution_event_store import (
    ExecutionEventStore
)


class TestExecutionEventStore(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_dir.name)
            / "test_execution.db"
        )

        self.store = ExecutionEventStore(
            self.database_path
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def make_event(
        self,
        execution_id,
        event_id,
        event_type="task_started",
        task_id="T1"
    ):
        return {
            "event_id": event_id,
            "execution_id": execution_id,
            "event_type": event_type,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "simulation_time": 0.0,
            "task_id": task_id,
            "robot_id": "R1",
            "details": {
                "message": "Test event"
            }
        }

    def test_database_is_created(self):
        self.assertTrue(
            self.database_path.exists()
        )

    def test_append_and_retrieve_event(self):
        event = self.make_event("EXEC-001", 1)

        self.store.append_event(event)

        results = self.store.get_events("EXEC-001")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["event_id"], 1)
        self.assertEqual(
            results[0]["event_type"],
            "task_started"
        )
        self.assertEqual(
            results[0]["details"]["message"],
            "Test event"
        )

    def test_event_order_is_preserved(self):
        for event_id in [1, 2, 3]:
            self.store.append_event(
                self.make_event(
                    "EXEC-001",
                    event_id
                )
            )

        results = self.store.get_events("EXEC-001")

        self.assertEqual(
            [event["event_id"] for event in results],
            [1, 2, 3]
        )

    def test_filter_by_event_type(self):
        self.store.append_event(
            self.make_event(
                "EXEC-001",
                1,
                "task_started"
            )
        )

        self.store.append_event(
            self.make_event(
                "EXEC-001",
                2,
                "task_completed"
            )
        )

        results = self.store.get_events(
            "EXEC-001",
            event_type="task_started"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["event_type"],
            "task_started"
        )

    def test_filter_by_task_id(self):
        self.store.append_event(
            self.make_event(
                "EXEC-001",
                1,
                task_id="T1"
            )
        )

        self.store.append_event(
            self.make_event(
                "EXEC-001",
                2,
                task_id="T2"
            )
        )

        results = self.store.get_events(
            "EXEC-001",
            task_id="T1"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["task_id"], "T1")

    def test_execution_sessions_are_isolated(self):
        self.store.append_event(
            self.make_event("EXEC-001", 1)
        )

        self.store.append_event(
            self.make_event("EXEC-002", 1)
        )

        self.assertEqual(
            self.store.get_event_count("EXEC-001"),
            1
        )

        self.assertEqual(
            self.store.get_event_count("EXEC-002"),
            1
        )

    def test_get_all_executions(self):
        self.store.append_event(
            self.make_event("EXEC-002", 1)
        )

        self.store.append_event(
            self.make_event("EXEC-001", 1)
        )

        self.assertEqual(
            self.store.get_all_executions(),
            ["EXEC-001", "EXEC-002"]
        )

    def test_persistence_after_reinitialization(self):
        self.store.append_event(
            self.make_event("EXEC-001", 1)
        )

        # Simulate application restart by creating a new Store.
        restarted_store = ExecutionEventStore(
            self.database_path
        )

        results = restarted_store.get_events("EXEC-001")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["event_id"], 1)

    def test_clear_execution_does_not_affect_other_sessions(self):
        self.store.append_event(
            self.make_event("EXEC-001", 1)
        )

        self.store.append_event(
            self.make_event("EXEC-002", 1)
        )

        self.store.clear_execution("EXEC-001")

        self.assertEqual(
            self.store.get_event_count("EXEC-001"),
            0
        )

        self.assertEqual(
            self.store.get_event_count("EXEC-002"),
            1
        )


    def test_append_events_assigns_sequential_ids(self):
        events = [
            self.make_event("EXEC-001", 999),
            self.make_event(
                "EXEC-001",
                999,
                event_type="task_reassigned",
                task_id="T2"
            )
        ]

        results = self.store.append_events(events)

        self.assertEqual(
            [event["event_id"] for event in results],
            [1, 2]
        )

        stored_events = self.store.get_events("EXEC-001")

        self.assertEqual(len(stored_events), 2)

    def test_append_events_rolls_back_entire_batch_on_failure(self):
        first_event = self.make_event("EXEC-001", 999)

        second_event = self.make_event(
            "EXEC-001",
            999,
            event_type="task_reassigned",
            task_id="T2"
        )

        # This value cannot be serialized into JSON.
        second_event["details"] = {
            "invalid": object()
        }

        with self.assertRaises(TypeError):
            self.store.append_events([
                first_event,
                second_event
            ])

        self.assertEqual(
            self.store.get_event_count("EXEC-001"),
            0
        )

    def test_event_id_is_assigned_automatically(self):
        first = self.store.append_event(
            self.make_event("EXEC-001", 999)
        )

        second = self.store.append_event(
            self.make_event("EXEC-001", 999)
        )

        third = self.store.append_event(
            self.make_event("EXEC-001", 999)
        )

        self.assertEqual(first["event_id"], 1)
        self.assertEqual(second["event_id"], 2)
        self.assertEqual(third["event_id"], 3)

    def test_event_id_continues_after_restart(self):
        self.store.append_event(
            self.make_event("EXEC-001", 999)
        )

        restarted_store = ExecutionEventStore(
            self.database_path
        )

        next_event = restarted_store.append_event(
            self.make_event("EXEC-001", 999)
        )

        self.assertEqual(next_event["event_id"], 2)



if __name__ == "__main__":
    unittest.main()
