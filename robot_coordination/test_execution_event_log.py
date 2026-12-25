import unittest
import tempfile
from pathlib import Path

from robot_coordination.execution_event_log import (
    ExecutionEventLog
)


class TestExecutionEventLog(unittest.TestCase):

    def setUp(self):
        # Create an isolated temporary database for each test.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = (
            Path(self.temp_dir.name) / "test_execution.db"
        )

        self.log = ExecutionEventLog(
            "EXEC-001",
            database_path=self.database_path
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_record_event(self):
        event = self.log.record_event(
            event_type="task_started",
            simulation_time=0,
            task_id="T1",
            robot_id="R1"
        )

        self.assertEqual(event["event_id"], 1)
        self.assertEqual(event["event_type"], "task_started")
        self.assertEqual(event["task_id"], "T1")

    def test_event_ids_are_sequential(self):
        self.log.record_event("task_started")
        self.log.record_event("progress_updated")
        self.log.record_event("task_completed")

        events = self.log.get_events()

        self.assertEqual(
            [event["event_id"] for event in events],
            [1, 2, 3]
        )

    def test_record_events_assigns_sequential_ids(self):
        events = self.log.record_events([
            {
                "event_type": "robot_failed",
                "simulation_time": 10,
                "robot_id": "R1",
                "details": {"reason": "simulated_failure"},
            },
            {
                "event_type": "task_reassigned",
                "simulation_time": 10,
                "task_id": "T1",
                "robot_id": "R2",
                "details": {"failed_robot_id": "R1"},
            },
        ])

        self.assertEqual(
            [event["event_id"] for event in events],
            [1, 2]
        )

        stored_events = self.log.get_events()

        self.assertEqual(len(stored_events), 2)
        self.assertEqual(
            [event["event_type"] for event in stored_events],
            ["robot_failed", "task_reassigned"]
        )

    def test_event_history_persists_after_recreating_log(self):
        # Record events using the original log object.
        self.log.record_event(
            event_type="task_started",
            simulation_time=0,
            task_id="T1",
            robot_id="R1",
            details={"status": "in_progress"}
        )

        self.log.record_event(
            event_type="progress_updated",
            simulation_time=5,
            task_id="T1",
            robot_id="R1",
            details={"completed_work": 4}
        )

        original_events = self.log.get_events()

        # Simulate a new application session.
        restarted_log = ExecutionEventLog(
            "EXEC-001",
            database_path=self.database_path
        )

        restored_events = restarted_log.get_events()

        # Verify event history survived object recreation.
        self.assertEqual(len(restored_events), 2)

        self.assertEqual(
            [event["event_id"] for event in restored_events],
            [1, 2]
        )

        self.assertEqual(
            [event["event_type"] for event in restored_events],
            ["task_started", "progress_updated"]
        )

        self.assertEqual(
            restored_events[0]["details"],
            original_events[0]["details"]
        )

        self.assertEqual(
            restored_events[1]["details"],
            original_events[1]["details"]
        )

        self.assertEqual(
            restarted_log.get_event_count(),
            2
        )

    def test_record_events_with_empty_list(self):
        events = self.log.record_events([])

        self.assertEqual(events, [])
        self.assertEqual(self.log.get_event_count(), 0)

    def test_record_events_rejects_invalid_batch(self):
        with self.assertRaises(ValueError):
            self.log.record_events([
                {
                    "event_type": "robot_failed",
                    "robot_id": "R1",
                },
                {
                    "event_type": "invalid_event",
                },
            ])

        self.assertEqual(self.log.get_event_count(), 0)

    def test_filter_by_event_type(self):
        self.log.record_event("task_started", task_id="T1")
        self.log.record_event("task_completed", task_id="T1")
        self.log.record_event("task_started", task_id="T2")

        events = self.log.get_events(
            event_type="task_started"
        )

        self.assertEqual(len(events), 2)

    def test_filter_by_task_id(self):
        self.log.record_event("task_started", task_id="T1")
        self.log.record_event("task_started", task_id="T2")

        events = self.log.get_events(task_id="T1")

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["task_id"], "T1")

    def test_execution_sessions_are_isolated(self):
        another_log = ExecutionEventLog(
            "EXEC-002",
            database_path=self.database_path
        )

        self.log.record_event("task_started")
        another_log.record_event("task_completed")

        self.assertEqual(self.log.get_event_count(), 1)
        self.assertEqual(another_log.get_event_count(), 1)

        self.assertEqual(
            self.log.get_events()[0]["execution_id"],
            "EXEC-001"
        )

        self.assertEqual(
            another_log.get_events()[0]["execution_id"],
            "EXEC-002"
        )

    def test_invalid_event_type_is_rejected(self):
        with self.assertRaises(ValueError):
            self.log.record_event("invalid_event")

    def test_negative_simulation_time_is_rejected(self):
        with self.assertRaises(ValueError):
            self.log.record_event(
                "task_started",
                simulation_time=-1
            )

    def test_non_finite_or_invalid_simulation_time_is_rejected(self):
        invalid_times = [
            float("nan"),
            float("inf"),
            float("-inf"),
            "5",
            True,
            False,
        ]

        for index, invalid_time in enumerate(invalid_times):
            with self.subTest(simulation_time=invalid_time):
                database_path = (
                    Path(self.temp_dir.name)
                    / f"invalid_log_time_{index}.db"
                )

                log = ExecutionEventLog(
                    f"INVALID-LOG-TIME-{index}",
                    database_path=database_path
                )

                with self.assertRaises(ValueError):
                    log.record_event(
                        event_type="task_started",
                        simulation_time=invalid_time
                    )

                self.assertEqual(log.get_event_count(), 0)

    def test_invalid_simulation_time_rolls_back_entire_batch(self):
        with self.assertRaises(ValueError):
            self.log.record_events([
                {
                    "event_type": "robot_failed",
                    "simulation_time": 5,
                    "robot_id": "R1",
                },
                {
                    "event_type": "task_reassigned",
                    "simulation_time": float("nan"),
                    "task_id": "T1",
                    "robot_id": "R2",
                },
            ])

        self.assertEqual(self.log.get_event_count(), 0)

    def test_clear_events(self):
        self.log.record_event("task_started")
        self.log.clear()

        self.assertEqual(self.log.get_event_count(), 0)


if __name__ == "__main__":
    unittest.main()