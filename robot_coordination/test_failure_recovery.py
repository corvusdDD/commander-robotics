
import unittest

from robot_coordination.models import Robot, Task, Zone
from robot_coordination.scheduler import AuctionScheduler
from robot_coordination.execution_state import ExecutionStateManager
from robot_coordination.failure_recovery import FailureRecovery


class TestFailureRecovery(unittest.TestCase):

    def setUp(self):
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

        self.state_manager = ExecutionStateManager(
            self.tasks
        )

        self.scheduler = AuctionScheduler(
            robots=self.robots,
            zones=self.zones
        )

        self.scheduler.schedule_tasks(self.tasks)

        self.recovery = FailureRecovery(
            scheduler=self.scheduler,
            state_manager=self.state_manager
        )

    def test_robot_failure_is_detected(self):
        result = self.recovery.recover_robot_failure(
            failed_robot_id="R1",
            current_time=0
        )

        self.assertEqual(result["status"], "success")
        self.assertTrue(self.robots[0].failed)

    def test_failed_task_is_reassigned(self):
        result = self.recovery.recover_robot_failure(
            failed_robot_id="R1",
            current_time=0
        )

        assigned = result["schedule"]["assignments"]

        t1_assignment = next(
            (
                item for item in assigned
                if item["task_id"] == "T1"
            ),
            None
        )

        self.assertIsNotNone(t1_assignment)
        self.assertEqual(t1_assignment["robot_id"], "R2")
        self.assertEqual(
            self.state_manager.get_task_state("T1")["status"],
            "pending"
        )

    def test_completed_work_is_preserved(self):
        task = self.state_manager.tasks["T1"]

        task.record_progress(4)

        result = self.recovery.recover_robot_failure(
            failed_robot_id="R1",
            current_time=0
        )

        state = self.state_manager.get_task_state("T1")

        self.assertEqual(state["completed_work"], 4)
        self.assertEqual(state["remaining_work"], 6)

        assignment = next(
            item for item in result["schedule"]["assignments"]
            if item["task_id"] == "T1"
        )

        self.assertEqual(
            assignment["end"] - assignment["start"],
            6
        )

    def test_healthy_robot_assignment_is_preserved(self):
        old_assignment = next(
            item
            for item in self.scheduler.current_schedule.assignments
            if item.robot_id == "R2"
        )

        result = self.recovery.recover_robot_failure(
            failed_robot_id="R1",
            current_time=0
        )

        new_assignment = next(
            item
            for item in result["schedule"]["assignments"]
            if item["task_id"] == old_assignment.task_id
        )

        self.assertEqual(
            new_assignment["robot_id"],
            old_assignment.robot_id
        )
        self.assertEqual(
            new_assignment["start"],
            old_assignment.start
        )
        self.assertEqual(
            new_assignment["end"],
            old_assignment.end
        )

    def test_unknown_robot_returns_failure(self):
        result = self.recovery.recover_robot_failure(
            failed_robot_id="UNKNOWN",
            current_time=0
        )

        self.assertEqual(result["status"], "failed")

    def test_negative_time_returns_failure(self):
        result = self.recovery.recover_robot_failure(
            failed_robot_id="R1",
            current_time=-1
        )

        self.assertEqual(result["status"], "failed")
    def test_unassigned_task_when_no_robot_has_required_capability(self):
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

        state_manager = ExecutionStateManager(tasks)

        scheduler = AuctionScheduler(
            robots=robots,
            zones=zones
        )

        scheduler.schedule_tasks(tasks)

        recovery = FailureRecovery(
            scheduler=scheduler,
            state_manager=state_manager
        )

        result = recovery.recover_robot_failure(
            failed_robot_id="R1",
            current_time=0
        )

        self.assertEqual(result["status"], "partial")

        self.assertTrue(robots[0].failed)

        self.assertEqual(
            state_manager.get_task_state("T2")["status"],
            "pending"
        )

        self.assertTrue(
            any(
                item["task_id"] == "T2"
                for item in result["unassigned_tasks"]
            )
        )

    def test_already_failed_robot_returns_failure(self):
        self.robots[0].failed = True

        result = self.recovery.recover_robot_failure(
            failed_robot_id="R1",
            current_time=0
        )

        self.assertEqual(result["status"], "failed")


if __name__ == "__main__":
    unittest.main()
