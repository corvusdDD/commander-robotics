
import unittest

from robot_coordination.models import Task, Robot, Zone
from robot_coordination.robot_interface import run_robot_schedule


class TestRobotInterface(unittest.TestCase):

    def test_task_progress_is_returned(self):
        robots = [
            Robot("R1", {"pick"}, "A")
        ]

        zones = {
            "Z1": Zone("Z1", shared=True)
        }

        task = Task(
            "T1",
            10,
            {"pick"},
            zone="Z1"
        )

        task.record_progress(4)

        result = run_robot_schedule(
            robots,
            zones,
            [task]
        )

        self.assertEqual(result["status"], "success")

        state = result["task_states"][0]

        self.assertEqual(state["task_id"], "T1")
        self.assertEqual(state["status"], "in_progress")
        self.assertEqual(state["duration"], 10)
        self.assertEqual(state["completed_work"], 4)
        self.assertEqual(state["remaining_work"], 6)
        self.assertEqual(state["progress_percent"], 40)

        assignment = result["schedule"]["assignments"][0]

        self.assertEqual(assignment["task_id"], "T1")
        self.assertEqual(assignment["robot_id"], "R1")
        self.assertEqual(
            assignment["end"] - assignment["start"],
            6
        )

    def test_completed_task_is_not_unassigned(self):
        robots = [
            Robot("R1", {"pick"}, "A")
        ]

        zones = {
            "Z1": Zone("Z1", shared=True)
        }

        completed_task = Task(
            "T1",
            10,
            {"pick"},
            zone="Z1",
            status="completed"
        )

        pending_task = Task(
            "T2",
            5,
            {"pick"},
            zone="Z1"
        )

        result = run_robot_schedule(
            robots,
            zones,
            [completed_task, pending_task]
        )

        self.assertEqual(result["status"], "success")

        validation = result["validation"]

        self.assertEqual(validation["total_tasks"], 2)
        self.assertEqual(validation["completed_tasks"], 1)
        self.assertEqual(validation["schedulable_tasks"], 1)
        self.assertEqual(validation["assigned_tasks"], 1)
        self.assertEqual(validation["unassigned_tasks"], [])

        self.assertEqual(
            completed_task.status,
            "completed"
        )


if __name__ == "__main__":
    unittest.main()
