
import unittest

from coordinator import TaskCoordinator

from robot_coordination.models import (
    Robot,
    Zone,
    Task
)


class TestFailureRecoveryIntegration(unittest.TestCase):

    def setUp(self):
        self.coordinator = TaskCoordinator()

        self.robots = [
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

        self.zones = {
            "A": Zone(zone_id="A", shared=True),
            "B": Zone(zone_id="B", shared=True)
        }

        self.tasks = [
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

        result = self.coordinator.create_robot_execution(
            execution_id="TEST-001",
            robots=self.robots,
            zones=self.zones,
            tasks=self.tasks
        )

        self.assertEqual(result["status"], "success")

    def test_create_persistent_execution(self):
        self.assertIn(
            "TEST-001",
            self.coordinator.execution_state_managers
        )

        self.assertIn(
            "TEST-001",
            self.coordinator.robot_schedulers
        )

    def test_duplicate_execution_is_rejected(self):
        result = self.coordinator.create_robot_execution(
            execution_id="TEST-001",
            robots=self.robots,
            zones=self.zones,
            tasks=self.tasks
        )

        self.assertEqual(result["status"], "failed")

    def test_execution_state_is_isolated(self):
        other_tasks = [
            Task(
                task_id="T3",
                duration=5,
                required_capabilities={"pick"},
                zone="A"
            )
        ]

        result = self.coordinator.create_robot_execution(
            execution_id="TEST-002",
            robots=self.robots,
            zones=self.zones,
            tasks=other_tasks
        )

        self.assertEqual(result["status"], "success")

        self.assertNotEqual(
            self.coordinator.execution_state_managers["TEST-001"],
            self.coordinator.execution_state_managers["TEST-002"]
        )

        self.assertNotEqual(
            self.coordinator.robot_schedulers["TEST-001"],
            self.coordinator.robot_schedulers["TEST-002"]
        )

    def test_failure_recovery_through_coordinator(self):
        self.coordinator.start_robot_task(
            "TEST-001",
            "T1"
        )

        self.coordinator.update_robot_task_progress(
            "TEST-001",
            "T1",
            4
        )

        result = self.coordinator.recover_robot_failure(
            execution_id="TEST-001",
            failed_robot_id="R1",
            current_time=4
        )

        self.assertEqual(result["status"], "success")

        self.assertEqual(
            result["summary"]["reassigned_tasks"],
            1
        )

        self.assertEqual(
            result["summary"]["preserved_tasks"],
            1
        )

    def test_failed_robot_cannot_receive_new_assignment(self):
        self.coordinator.recover_robot_failure(
            execution_id="TEST-001",
            failed_robot_id="R1",
            current_time=0
        )

        scheduler = self.coordinator.robot_schedulers["TEST-001"]

        for assignment in scheduler.current_schedule.assignments:
            self.assertNotEqual(
                assignment.robot_id,
                "R1"
            )

    def test_execution_report_after_recovery(self):
        self.coordinator.recover_robot_failure(
            execution_id="TEST-001",
            failed_robot_id="R1",
            current_time=0
        )

        report = self.coordinator.get_execution_report(
            "TEST-001"
        )

        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["summary"]["failed_tasks"],
            0
        )

    def test_unknown_execution_recovery_is_rejected(self):
        result = self.coordinator.recover_robot_failure(
            execution_id="UNKNOWN",
            failed_robot_id="R1",
            current_time=0
        )

        self.assertEqual(result["status"], "failed")


if __name__ == "__main__":
    unittest.main()
