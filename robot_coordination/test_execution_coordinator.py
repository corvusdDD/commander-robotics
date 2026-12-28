import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from copy import deepcopy

from robot_coordination.execution_coordinator import ExecutionCoordinator
from robot_coordination.models import Robot, Zone, Task


class TestExecutionCoordinator(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_dir.name) / "test_execution.db"
        )

        self.robots = [
            Robot(
                robot_id="R1",
                capabilities={"transport", "inspection"},
                location="Z1"
            )
        ]

        self.zones = {
            "Z1": Zone(zone_id="Z1")
        }

        self.tasks = [
            Task(
                task_id="T1",
                duration=10,
                required_capabilities={"transport"},
                zone="Z1"
            )
        ]

        self.coordinator = ExecutionCoordinator(
            robots=self.robots,
            zones=self.zones,
            tasks=self.tasks,
            execution_id="TEST-EXEC-001",
            database_path=self.database_path
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_recovery_coordinator(self):
        robots = [
            Robot(
                robot_id="R1",
                capabilities={"pick"},
                location="A"
            ),
            Robot(
                robot_id="R2",
                capabilities={"pick", "inspect"},
                location="B"
            )
        ]

        zones = {
            "A": Zone(zone_id="A", shared=True),
            "B": Zone(zone_id="B", shared=True)
        }

        tasks = [
            Task(
                task_id="T1",
                duration=10,
                required_capabilities={"pick"},
                zone="A",
                priority=10
            ),
            Task(
                task_id="T2",
                duration=8,
                required_capabilities={"inspect"},
                zone="B",
                priority=5
            )
        ]

        coordinator = ExecutionCoordinator(
            robots=robots,
            zones=zones,
            tasks=tasks,
            execution_id="RECOVERY-TEST",
            database_path=(
                Path(self.temp_dir.name)
                / "recovery_test.db"
            )
        )

        return coordinator, robots, tasks

    def test_initialize_creates_schedule_and_event(self):
        report = self.coordinator.initialize()

        self.assertTrue(self.coordinator.initialized)
        self.assertEqual(report["summary"]["total_tasks"], 1)
        self.assertEqual(report["event_count"], 1)

        events = self.coordinator.get_event_history()

        self.assertEqual(len(events), 1)
        self.assertEqual(
            events[0]["event_type"],
            "execution_created"
        )

    def test_initialize_rolls_back_when_event_logging_fails(self):
        original_schedule = self.coordinator.scheduler.current_schedule
        original_occupancy = self.coordinator.scheduler.occupancy
        original_occupancy_data = deepcopy(
            original_occupancy._occ
        )

        original_robot_states = [
            robot.available_at
            for robot in self.robots
        ]

        original_task_states = [
            (task.status, task.completed_work)
            for task in self.tasks
        ]

        with patch.object(
            self.coordinator.event_log,
            "record_event",
            side_effect=RuntimeError(
                "Simulated event write failure"
            )
        ):
            with self.assertRaises(RuntimeError):
                self.coordinator.initialize()

        # Coordinator state must be restored.
        self.assertFalse(self.coordinator.initialized)
        self.assertIsNone(self.coordinator.schedule)
        self.assertEqual(self.coordinator.current_time, 0.0)

        # Scheduler references must be restored.
        self.assertIs(
            self.coordinator.scheduler.current_schedule,
            original_schedule
        )

        self.assertIs(
            self.coordinator.scheduler.occupancy,
            original_occupancy
        )

        self.assertEqual(
            original_occupancy._occ,
            original_occupancy_data
        )

        # Robot states must be restored.
        self.assertEqual(
            [
                robot.available_at
                for robot in self.robots
            ],
            original_robot_states
        )

        # Task states must be restored.
        self.assertEqual(
            [
                (task.status, task.completed_work)
                for task in self.tasks
            ],
            original_task_states
        )

        # No event should have been persisted.
        self.assertEqual(
            self.coordinator.event_log.get_event_count(),
            0
        )

    def test_start_task_updates_state_and_logs_event(self):
        self.coordinator.initialize()

        state = self.coordinator.start_task("T1")

        self.assertEqual(state["status"], "in_progress")

        events = self.coordinator.get_event_history()

        self.assertEqual(len(events), 2)
        self.assertEqual(
            events[-1]["event_type"],
            "task_started"
        )

        details = events[-1]["details"]

        self.assertEqual(details["previous_status"], "pending")
        self.assertEqual(details["new_status"], "in_progress")
        self.assertEqual(details["previous_completed_work"], 0)
        self.assertEqual(details["completed_work"], 0)

    def test_start_task_rolls_back_when_event_logging_fails(self):
        self.coordinator.initialize()

        original_state = self.coordinator.state_manager.get_task_state("T1")

        with patch.object(
            self.coordinator.event_log,
            "record_event",
            side_effect=RuntimeError("Simulated event write failure")
        ):
            with self.assertRaises(RuntimeError):
                self.coordinator.start_task("T1")

        restored_state = self.coordinator.state_manager.get_task_state("T1")

        self.assertEqual(
            restored_state["status"],
            original_state["status"]
        )
        self.assertEqual(
            restored_state["completed_work"],
            original_state["completed_work"]
        )

        events = self.coordinator.get_event_history()

        self.assertEqual(len(events), 1)
        self.assertEqual(
            events[0]["event_type"],
            "execution_created"
        )

    def test_progress_update_records_incremental_work(self):
        self.coordinator.initialize()
        self.coordinator.start_task("T1")

        state = self.coordinator.update_progress(
            "T1",
            4,
            simulation_time=5
        )

        self.assertEqual(state["completed_work"], 4)
        self.assertEqual(state["remaining_work"], 6)
        self.assertEqual(state["status"], "in_progress")

        report = self.coordinator.get_execution_report()

        self.assertEqual(report["simulation_time"], 5)

        events = self.coordinator.get_event_history()

        self.assertEqual(
            events[-1]["event_type"],
            "progress_updated"
        )

        details = events[-1]["details"]

        self.assertEqual(details["previous_status"], "in_progress")
        self.assertEqual(details["new_status"], "in_progress")
        self.assertEqual(details["previous_completed_work"], 0)
        self.assertEqual(details["completed_work"], 4)
        self.assertEqual(details["previous_remaining_work"], 10)
        self.assertEqual(details["remaining_work"], 6)

    def test_progress_update_rolls_back_when_event_logging_fails(self):
        self.coordinator.initialize()
        self.coordinator.start_task("T1")

        original_state = self.coordinator.state_manager.get_task_state("T1")
        original_time = self.coordinator.current_time

        with patch.object(
            self.coordinator.event_log,
            "record_event",
            side_effect=RuntimeError("Simulated event write failure")
        ):
            with self.assertRaises(RuntimeError):
                self.coordinator.update_progress(
                    "T1",
                    4,
                    simulation_time=5
                )

        restored_state = self.coordinator.state_manager.get_task_state("T1")

        self.assertEqual(
            restored_state["status"],
            original_state["status"]
        )
        self.assertEqual(
            restored_state["completed_work"],
            original_state["completed_work"]
        )
        self.assertEqual(
            self.coordinator.current_time,
            original_time
        )

        events = self.coordinator.get_event_history()

        self.assertEqual(len(events), 2)
        self.assertEqual(
            events[-1]["event_type"],
            "task_started"
        )


    def test_progress_update_completion_rolls_back_when_event_logging_fails(self):
        self.coordinator.initialize()
        self.coordinator.start_task("T1")
        self.coordinator.update_progress("T1", 4)

        original_state = self.coordinator.state_manager.get_task_state("T1")
        original_time = self.coordinator.current_time

        with patch.object(
            self.coordinator.event_log,
            "record_event",
            side_effect=RuntimeError("Simulated event write failure")
        ):
            with self.assertRaises(RuntimeError):
                self.coordinator.update_progress(
                    "T1",
                    6,
                    simulation_time=8
                )

        restored_state = self.coordinator.state_manager.get_task_state("T1")

        self.assertEqual(
            restored_state["status"],
            "in_progress"
        )
        self.assertEqual(
            restored_state["completed_work"],
            original_state["completed_work"]
        )
        self.assertEqual(
            restored_state["remaining_work"],
            original_state["remaining_work"]
        )
        self.assertEqual(
            self.coordinator.current_time,
            original_time
        )

        events = self.coordinator.get_event_history()

        self.assertEqual(len(events), 3)
        self.assertEqual(
            events[-1]["event_type"],
            "progress_updated"
        )

    def test_failed_progress_update_does_not_advance_time(self):
        self.coordinator.initialize()

        with self.assertRaises(ValueError):
            self.coordinator.update_progress(
                "UNKNOWN",
                1,
                simulation_time=5
            )

        report = self.coordinator.get_execution_report()

        self.assertEqual(report["simulation_time"], 0.0)

    def test_invalid_progress_does_not_advance_time(self):
        self.coordinator.initialize()

        with self.assertRaises(ValueError):
            self.coordinator.update_progress(
                "T1",
                0,
                simulation_time=5
            )

        report = self.coordinator.get_execution_report()

        self.assertEqual(report["simulation_time"], 0.0)

        state = self.coordinator.state_manager.get_task_state("T1")

        self.assertEqual(state["completed_work"], 0)
        self.assertEqual(state["status"], "pending")

    def test_non_finite_or_invalid_simulation_time_is_rejected(self):
        invalid_times = [
            float("nan"),
            float("inf"),
            float("-inf"),
            "5",
        ]

        for index, invalid_time in enumerate(invalid_times):
            with self.subTest(simulation_time=invalid_time):
                database_path = (
                    Path(self.temp_dir.name)
                    / f"invalid_time_{index}.db"
                )

                coordinator = ExecutionCoordinator(
                    robots=[
                        Robot(
                            robot_id="R1",
                            capabilities={"transport", "inspection"},
                            location="Z1"
                        )
                    ],
                    zones={
                        "Z1": Zone(zone_id="Z1")
                    },
                    tasks=[
                        Task(
                            task_id="T1",
                            duration=10,
                            required_capabilities={"transport"},
                            zone="Z1"
                        )
                    ],
                    execution_id=f"INVALID-TIME-{index}",
                    database_path=database_path
                )

                coordinator.initialize()

                initial_event_count = len(
                    coordinator.event_log.events
                )

                with self.assertRaises(ValueError):
                    coordinator.update_progress(
                        "T1",
                        1,
                        simulation_time=invalid_time
                    )

                state = coordinator.state_manager.get_task_state("T1")
                report = coordinator.get_execution_report()

                self.assertEqual(state["status"], "pending")
                self.assertEqual(state["completed_work"], 0)
                self.assertEqual(report["simulation_time"], 0.0)
                self.assertEqual(
                    len(coordinator.event_log.events),
                    initial_event_count
                )

    def test_complete_task_rolls_back_when_event_logging_fails(self):
        self.coordinator.initialize()
        self.coordinator.start_task("T1")
        self.coordinator.update_progress("T1", 4)

        original_state = self.coordinator.state_manager.get_task_state("T1")

        with patch.object(
            self.coordinator.event_log,
            "record_event",
            side_effect=RuntimeError("Simulated event write failure")
        ):
            with self.assertRaises(RuntimeError):
                self.coordinator.complete_task("T1")

        restored_state = self.coordinator.state_manager.get_task_state("T1")

        self.assertEqual(
            restored_state["status"],
            original_state["status"]
        )
        self.assertEqual(
            restored_state["completed_work"],
            original_state["completed_work"]
        )
        self.assertEqual(
            restored_state["remaining_work"],
            original_state["remaining_work"]
        )

        events = self.coordinator.get_event_history()

        self.assertEqual(len(events), 3)
        self.assertEqual(
            events[-1]["event_type"],
            "progress_updated"
        )


    def test_completion_event_is_not_duplicated(self):
        self.coordinator.initialize()
        self.coordinator.start_task("T1")
        self.coordinator.update_progress(
            "T1",
            4,
            simulation_time=5
        )
        first = self.coordinator.complete_task("T1")
        second = self.coordinator.complete_task("T1")

        self.assertEqual(first["status"], "completed")
        self.assertEqual(second["status"], "completed")

        events = self.coordinator.get_event_history()

        completion_events = [
            event for event in events
            if event["event_type"] == "task_completed"
        ]

        self.assertEqual(len(completion_events), 1)
        details = completion_events[0]["details"]

        self.assertEqual(details["previous_status"], "in_progress")
        self.assertEqual(details["new_status"], "completed")
        self.assertEqual(details["previous_completed_work"], 4)
        self.assertEqual(details["completed_work"], 10)
        self.assertEqual(details["previous_remaining_work"], 6)
        self.assertEqual(details["remaining_work"], 0)

    def test_cannot_operate_before_initialization(self):
        with self.assertRaises(RuntimeError):
            self.coordinator.start_task("T1")

    def test_cannot_initialize_twice(self):
        self.coordinator.initialize()

        with self.assertRaises(RuntimeError):
            self.coordinator.initialize()

    def test_robot_failure_reassigns_task_and_logs_events(self):
        coordinator, robots, tasks = (
            self.create_recovery_coordinator()
        )

        coordinator.initialize()

        result = coordinator.recover_robot_failure(
            failed_robot_id="R1",
            simulation_time=0
        )

        self.assertEqual(result["status"], "success")
        self.assertTrue(robots[0].failed)

        # T1 should now be assigned to R2.
        assignment = coordinator._get_assignment("T1")

        self.assertIsNotNone(assignment)
        self.assertEqual(assignment.robot_id, "R2")

        # The coordinator should use the scheduler's new schedule.
        self.assertIs(
            coordinator.schedule,
            coordinator.scheduler.current_schedule
        )

        events = coordinator.get_event_history()
        event_types = [
            event["event_type"]
            for event in events
        ]

        self.assertIn("robot_failed", event_types)
        self.assertIn("task_reassigned", event_types)

        reassignment_event = next(
            event for event in events
            if event["event_type"] == "task_reassigned"
        )

        self.assertEqual(
            reassignment_event["task_id"],
            "T1"
        )
        self.assertEqual(
            reassignment_event["robot_id"],
            "R2"
        )

    def test_reassigned_task_can_start(self):
        coordinator, robots, tasks = (
            self.create_recovery_coordinator()
        )

        coordinator.initialize()

        coordinator.recover_robot_failure(
            failed_robot_id="R1",
            simulation_time=0
        )

        state = coordinator.start_task("T1")

        self.assertEqual(
            state["status"],
            "in_progress"
        )

        events = coordinator.get_event_history()

        self.assertEqual(
            events[-1]["event_type"],
            "task_started"
        )
        self.assertEqual(
            events[-1]["robot_id"],
            "R2"
        )
    def test_partial_recovery_reports_unassigned_task(self):
        robots = [
            Robot(
                robot_id="R1",
                capabilities={"pick"},
                location="A"
            ),
            Robot(
                robot_id="R2",
                capabilities={"inspect"},
                location="B"
            )
        ]

        zones = {
            "A": Zone(zone_id="A", shared=True),
            "B": Zone(zone_id="B", shared=True)
        }

        tasks = [
            Task(
                task_id="T1",
                duration=10,
                required_capabilities={"pick"},
                zone="A"
            ),
            Task(
                task_id="T2",
                duration=8,
                required_capabilities={"special_welding"},
                zone="B"
            )
        ]

        coordinator = ExecutionCoordinator(
            robots=robots,
            zones=zones,
            tasks=tasks,
            execution_id="PARTIAL-TEST",
            database_path=(
                Path(self.temp_dir.name)
                / "partial_test.db"
            )
        )

        coordinator.initialize()

        result = coordinator.recover_robot_failure(
            failed_robot_id="R1",
            simulation_time=0
        )

        self.assertEqual(result["status"], "partial")

        report = coordinator.get_execution_report()

        self.assertGreater(
            report["summary"]["failed_tasks"],
            0
        )

        self.assertTrue(report["attention_required"])

        events = coordinator.get_event_history()

        self.assertTrue(
            any(
                event["event_type"] == "robot_failed"
                for event in events
            )
        )
        reassigned_task_ids = {
            event["task_id"]
            for event in events
            if event["event_type"] == "task_reassigned"
        }

        self.assertNotIn("T1", reassigned_task_ids)
        self.assertNotIn("T2", reassigned_task_ids)

    def test_recovery_preserves_completed_work(self):
        coordinator, robots, tasks = (
            self.create_recovery_coordinator()
        )

        coordinator.initialize()
        coordinator.start_task("T1")

        coordinator.update_progress(
            "T1",
            4,
            simulation_time=4
        )

        result = coordinator.recover_robot_failure(
            failed_robot_id="R1",
            simulation_time=4
        )

        self.assertEqual(result["status"], "success")

        state = coordinator.state_manager.get_task_state("T1")

        self.assertEqual(state["completed_work"], 4)
        self.assertEqual(state["remaining_work"], 6)
        self.assertEqual(state["status"], "pending")

        assignment = coordinator._get_assignment("T1")

        self.assertIsNotNone(assignment)
        self.assertEqual(assignment.robot_id, "R2")
        self.assertEqual(
            assignment.end - assignment.start,
            6
        )

        reassignment_events = [
            event
            for event in coordinator.event_log.events
            if (
                event.event_type == "task_reassigned"
                and event.task_id == "T1"
            )
        ]

        self.assertEqual(len(reassignment_events), 1)

        details = reassignment_events[0].details

        self.assertEqual(details["previous_status"], "in_progress")
        self.assertEqual(details["new_status"], "pending")
        self.assertEqual(details["previous_completed_work"], 4)
        self.assertEqual(details["completed_work"], 4)
        self.assertEqual(details["previous_remaining_work"], 6)
        self.assertEqual(details["remaining_work"], 6)
        self.assertEqual(details["failed_robot_id"], "R1")


    def test_recovery_rejects_backward_simulation_time(self):
        coordinator, robots, tasks = (
            self.create_recovery_coordinator()
        )

        coordinator.initialize()
        coordinator.start_task("T1")

        coordinator.update_progress(
            "T1",
            2,
            simulation_time=5
        )

        with self.assertRaises(ValueError):
            coordinator.recover_robot_failure(
                failed_robot_id="R1",
                simulation_time=4
            )

        self.assertFalse(robots[0].failed)

    def test_recovery_rejects_non_finite_or_invalid_simulation_time(self):
        coordinator, robots, tasks = (
            self.create_recovery_coordinator()
        )

        coordinator.initialize()

        invalid_times = [
            float("nan"),
            float("inf"),
            float("-inf"),
            "5",
            True,
            False,
        ]

        old_schedule = coordinator.scheduler.current_schedule
        old_occupancy = coordinator.scheduler.occupancy
        old_occupancy_data = {
            key: list(value)
            for key, value in old_occupancy._occ.items()
        }

        old_current_time = coordinator.current_time
        old_events = coordinator.get_event_history()

        old_robot_states = [
            (robot.failed, robot.available_at)
            for robot in robots
        ]

        old_task_states = [
            (task.status, task.completed_work)
            for task in tasks
        ]

        for invalid_time in invalid_times:
            with self.subTest(simulation_time=invalid_time):
                with self.assertRaises(ValueError):
                    coordinator.recover_robot_failure(
                        failed_robot_id="R1",
                        simulation_time=invalid_time
                    )

                self.assertIs(
                    coordinator.scheduler.current_schedule,
                    old_schedule
                )

                self.assertIs(
                    coordinator.scheduler.occupancy,
                    old_occupancy
                )

                self.assertEqual(
                    old_occupancy._occ,
                    old_occupancy_data
                )

                self.assertEqual(
                    coordinator.current_time,
                    old_current_time
                )

                self.assertEqual(
                    coordinator.get_event_history(),
                    old_events
                )

                self.assertEqual(
                    [
                        (robot.failed, robot.available_at)
                        for robot in robots
                    ],
                    old_robot_states
                )

                self.assertEqual(
                    [
                        (task.status, task.completed_work)
                        for task in tasks
                    ],
                    old_task_states
                )

    def test_recovery_rolls_back_after_scheduling_exception(self):
        coordinator, robots, tasks = (
            self.create_recovery_coordinator()
        )

        coordinator.initialize()

        robot_r1 = robots[0]
        robot_r2 = robots[1]
        task_t1 = tasks[0]

        # Prepare a task with existing progress.
        task_t1.status = "in_progress"
        task_t1.completed_work = 3

        # Use a sentinel availability value so that
        # the test can detect whether it was modified.
        robot_r2.available_at = 42

        old_schedule = coordinator.scheduler.current_schedule
        old_occupancy = coordinator.scheduler.occupancy
        old_occupancy_data = {
            key: list(value)
            for key, value in old_occupancy._occ.items()
        }
        old_current_time = coordinator.current_time

        old_events = coordinator.get_event_history()
        old_event_count = len(old_events)

        # Simulate a scheduling exception after recovery
        # has already modified internal state.
        with patch.object(
            coordinator.scheduler,
            "assign_task",
            side_effect=RuntimeError(
                "Simulated scheduling failure"
            )
        ):
            report = coordinator.recover_robot_failure(
                failed_robot_id="R1",
                simulation_time=0
            )

        # Recovery must report failure.
        self.assertEqual(report["status"], "failed")

        # Robot states must be restored.
        self.assertFalse(robot_r1.failed)
        self.assertEqual(robot_r2.available_at, 42)

        # Task state and completed work must be restored.
        self.assertEqual(task_t1.status, "in_progress")
        self.assertEqual(task_t1.completed_work, 3)

        # Original schedule object must be preserved.
        self.assertIs(
            coordinator.scheduler.current_schedule,
            old_schedule
        )
        self.assertIs(
            coordinator.schedule,
            old_schedule
        )

        # Original occupancy object and contents must be restored.
        self.assertIs(
            coordinator.scheduler.occupancy,
            old_occupancy
        )
        self.assertEqual(
            old_occupancy._occ,
            old_occupancy_data
        )

        # Coordinator time must remain unchanged.
        self.assertEqual(
            coordinator.current_time,
            old_current_time
        )

        # No successful recovery events may be recorded.
        new_events = coordinator.get_event_history()

        self.assertEqual(
            len(new_events),
            old_event_count
        )

        self.assertFalse(
            any(
                event["event_type"] in {
                    "robot_failed",
                    "task_reassigned"
                }
                for event in new_events[old_event_count:]
            )
        )

    def test_recovery_rolls_back_when_batch_event_logging_fails(self):
        coordinator, robots, tasks = self.create_recovery_coordinator()
        coordinator.initialize()

        robot_snapshot = [
            (robot.available_at, robot.failed)
            for robot in robots
        ]
        task_snapshot = [
            (task.status, task.completed_work)
            for task in tasks
        ]

        old_schedule = coordinator.scheduler.current_schedule
        old_occupancy = coordinator.scheduler.occupancy
        old_occupancy_data = deepcopy(old_occupancy._occ)
        old_current_time = coordinator.current_time
        old_events = coordinator.get_event_history()

        with patch.object(
            coordinator.event_log,
            "record_events",
            side_effect=RuntimeError(
                "Simulated batch event write failure"
            )
        ) as mock_record_events:

            result = coordinator.recover_robot_failure(
                failed_robot_id="R1",
                simulation_time=5
            )

        self.assertEqual(result["status"], "failed")
        self.assertIn(
            "Recovery event logging failed",
            result["error"]
        )
        self.assertEqual(result["rollback_status"], "complete")
        self.assertEqual(result["rollback_errors"], [])

        self.assertEqual(
            [
                (robot.available_at, robot.failed)
                for robot in robots
            ],
            robot_snapshot
        )

        self.assertEqual(
            [
                (task.status, task.completed_work)
                for task in tasks
            ],
            task_snapshot
        )

        self.assertIs(
            coordinator.scheduler.current_schedule,
            old_schedule
        )
        self.assertIs(coordinator.schedule, old_schedule)

        self.assertIs(
            coordinator.scheduler.occupancy,
            old_occupancy
        )
        self.assertEqual(
            old_occupancy._occ,
            old_occupancy_data
        )

        self.assertEqual(
            coordinator.current_time,
            old_current_time
        )

        self.assertEqual(
            coordinator.get_event_history(),
            old_events
        )

        mock_record_events.assert_called_once()

    def test_recovery_rolls_back_when_recovery_component_raises_after_mutation(self):
        coordinator, robots, tasks = (
            self.create_recovery_coordinator()
        )

        coordinator.initialize()

        robot_snapshot = [
            (robot.available_at, robot.failed)
            for robot in robots
        ]

        task_snapshot = [
            (task.status, task.completed_work)
            for task in tasks
        ]
        old_schedule = coordinator.scheduler.current_schedule
        old_occupancy = coordinator.scheduler.occupancy
        old_occupancy_data = {
            key: list(value)
            for key, value in old_occupancy._occ.items()
        }
        old_current_time = coordinator.current_time
        old_event_count = len(coordinator.get_event_history())

        original_recovery = (
            coordinator.failure_recovery.recover_robot_failure
        )

        def recover_then_raise(*args, **kwargs):
            result = original_recovery(*args, **kwargs)

            if result["status"] not in {"success", "partial"}:
                raise AssertionError(
                    "Test setup did not produce a successful recovery."
                )

            raise RuntimeError(
                "Simulated exception after recovery mutation"
            )

        with patch.object(
            coordinator.failure_recovery,
            "recover_robot_failure",
            side_effect=recover_then_raise
        ):
            report = coordinator.recover_robot_failure(
                failed_robot_id="R1",
                simulation_time=5
            )

        self.assertEqual(report["status"], "failed")
        self.assertIn("Simulated exception", report["error"])

        # All robot states must be restored.
        for robot, snapshot in zip(robots, robot_snapshot):
            self.assertEqual(
                (robot.available_at, robot.failed),
                snapshot
            )

        # All task states must be restored.
        for task, snapshot in zip(tasks, task_snapshot):
            self.assertEqual(
                (task.status, task.completed_work),
                snapshot
            )

        # Original schedule and occupancy must be restored.
        self.assertIs(
            coordinator.scheduler.current_schedule,
            old_schedule
        )
        self.assertIs(
            coordinator.schedule,
            old_schedule
        )
        self.assertIs(
            coordinator.scheduler.occupancy,
            old_occupancy
        )
        self.assertEqual(
            old_occupancy._occ,
            old_occupancy_data
        )

        # Simulation time and event history must be unchanged.
        self.assertEqual(
            coordinator.current_time,
            old_current_time
        )
        self.assertEqual(
            len(coordinator.get_event_history()),
            old_event_count
        )
    def test_rollback_exception_does_not_silently_report_success(self):
        coordinator, robots, tasks = (
            self.create_recovery_coordinator()
        )

        coordinator.initialize()

        # Capture robot states before fault injection.
        robot_snapshot = [
            (robot, robot.available_at, robot.failed)
            for robot in robots
        ]

        # Capture task states.
        task_snapshot = [
            (task, task.status, task.completed_work)
            for task in tasks
        ]

        # Capture schedule state.
        old_schedule = coordinator.schedule
        old_coordinator_schedule = coordinator.schedule
        old_scheduler_schedule = coordinator.scheduler.current_schedule

        schedule_assignments = list(
            old_schedule.assignments
        )
        schedule_conflicts = list(
            old_schedule.conflict_log
        )
        schedule_decisions = list(
            old_schedule.decision_log
        )

        # Capture occupancy state.
        old_occupancy = coordinator.scheduler.occupancy
        old_occupancy_data = deepcopy(old_occupancy._occ)

        # Capture coordinator history and time.
        old_current_time = coordinator.current_time
        old_event_count = len(
            coordinator.get_event_history()
        )

        robot_r1 = robots[0]
        original_setattr = type(robot_r1).__setattr__

        rollback_phase = {"enabled": False}

        def failing_setattr(instance, name, value):
            if (
                rollback_phase["enabled"]
                and instance is robot_r1
                and name == "failed"
            ):
                raise RuntimeError(
                    "Simulated rollback failure"
                )

            original_setattr(instance, name, value)
        original_recovery = (
            coordinator.failure_recovery.recover_robot_failure
        )

        def recover_then_raise(*args, **kwargs):
            result = original_recovery(*args, **kwargs)

            if result["status"] not in {"success", "partial"}:
                raise AssertionError(
                    "Test setup did not produce successful recovery."
                )

            rollback_phase["enabled"] = True
            raise RuntimeError(
                "Simulated recovery exception"
            )

        with patch.object(
            type(robot_r1),
            "__setattr__",
            failing_setattr
        ):
            with patch.object(
                coordinator.failure_recovery,
                "recover_robot_failure",
                side_effect=recover_then_raise
            ):
                report = coordinator.recover_robot_failure(
                    failed_robot_id="R1",
                    simulation_time=5
                )

        # Recovery must be reported as failed.
        self.assertEqual(
            report["status"],
            "failed"
        )

        # Rollback must explicitly report incomplete restoration.
        self.assertEqual(
            report["rollback_status"],
            "incomplete"
        )

        self.assertTrue(
            report["rollback_errors"]
        )

        self.assertTrue(
            any(
                error["operation"] == "robot R1 failed"
                and "Simulated rollback failure" in error["error"]
                for error in report["rollback_errors"]
            )
        )

        # R1.failed cannot be restored because of the injected failure.
        self.assertNotEqual(
            robot_r1.failed,
            robot_snapshot[0][2]
        )

        # Other robot fields must still be restored.
        for robot, available_at, failed in robot_snapshot:
            self.assertEqual(
                robot.available_at,
                available_at
            )

            if robot is not robot_r1:
                self.assertEqual(
                    robot.failed,
                    failed
                )

        # All task states must still be restored.
        for task, status, completed_work in task_snapshot:
            self.assertEqual(task.status, status)
            self.assertEqual(
                task.completed_work,
                completed_work
            )

        # Original schedule and its contents must be preserved.
        self.assertIs(
            coordinator.schedule,
            old_coordinator_schedule
        )
        self.assertIs(
            coordinator.scheduler.current_schedule,
            old_scheduler_schedule
        )
        self.assertEqual(
            old_schedule.assignments,
            schedule_assignments
        )
        self.assertEqual(
            old_schedule.conflict_log,
            schedule_conflicts
        )
        self.assertEqual(
            old_schedule.decision_log,
            schedule_decisions
        )

        # Occupancy must be restored.
        self.assertIs(
            coordinator.scheduler.occupancy,
            old_occupancy
        )
        self.assertEqual(
            old_occupancy._occ,
            old_occupancy_data
        )

        # Time and event history must remain unchanged.
        self.assertEqual(
            coordinator.current_time,
            old_current_time
        )
        self.assertEqual(
            len(coordinator.get_event_history()),
            old_event_count
        )



    def test_fail_task_updates_state_and_logs_event(self):
        self.coordinator.initialize()
        self.coordinator.start_task("T1")
        self.coordinator.update_progress("T1", 3)

        state = self.coordinator.fail_task("T1")

        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["completed_work"], 3)
        self.assertEqual(state["remaining_work"], 7)

        events = self.coordinator.event_log.get_events(
            event_type="task_failed",
            task_id="T1"
        )

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "task_failed")
        self.assertEqual(events[0]["task_id"], "T1")
        self.assertEqual(events[0]["robot_id"], "R1")
        self.assertEqual(events[0]["details"]["previous_status"], "in_progress")
        self.assertEqual(events[0]["details"]["new_status"], "failed")
        self.assertEqual(events[0]["details"]["completed_work"], 3)

    def test_fail_task_rolls_back_when_event_logging_fails(self):
        self.coordinator.initialize()
        self.coordinator.start_task("T1")
        self.coordinator.update_progress("T1", 4)

        task = self.coordinator.state_manager.tasks["T1"]
        previous_status = task.status
        previous_completed_work = task.completed_work
        previous_event_count = self.coordinator.event_log.get_event_count()

        with patch.object(
            self.coordinator.event_log,
            "record_event",
            side_effect=RuntimeError("Simulated event logging failure")
        ):
            with self.assertRaises(RuntimeError):
                self.coordinator.fail_task("T1")

        self.assertEqual(task.status, previous_status)
        self.assertEqual(task.completed_work, previous_completed_work)
        self.assertEqual(
            self.coordinator.event_log.get_event_count(),
            previous_event_count
        )

    def test_fail_task_does_not_duplicate_failure_event(self):
        self.coordinator.initialize()

        first_state = self.coordinator.fail_task("T1")
        second_state = self.coordinator.fail_task("T1")

        self.assertEqual(first_state["status"], "failed")
        self.assertEqual(second_state["status"], "failed")

        events = self.coordinator.event_log.get_events(
            event_type="task_failed",
            task_id="T1"
        )

        self.assertEqual(len(events), 1)

    def test_fail_task_rejects_completed_task(self):
        self.coordinator.initialize()
        self.coordinator.start_task("T1")
        self.coordinator.update_progress("T1", 10)

        with self.assertRaises(ValueError):
            self.coordinator.fail_task("T1")

        state = self.coordinator.state_manager.get_task_state("T1")
        self.assertEqual(state["status"], "completed")

        events = self.coordinator.event_log.get_events(
            event_type="task_failed",
            task_id="T1"
        )

        self.assertEqual(len(events), 0)

    def test_fail_task_rejects_unknown_task(self):
        self.coordinator.initialize()

        previous_event_count = (
            self.coordinator.event_log.get_event_count()
        )

        with self.assertRaises(ValueError):
            self.coordinator.fail_task("UNKNOWN_TASK")

        self.assertEqual(
            self.coordinator.event_log.get_event_count(),
            previous_event_count
        )

if __name__ == "__main__":
    unittest.main()

