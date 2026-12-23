
import unittest

from robot_coordination.models import Task
from robot_coordination.execution_state import (
    ExecutionStateManager
)


class TestExecutionStateManager(unittest.TestCase):

    def setUp(self):
        self.task = Task(
            "T1",
            10,
            {"pick"}
        )

        self.manager = ExecutionStateManager(
            [self.task]
        )

    def test_start_task(self):
        result = self.manager.start_task("T1")

        self.assertEqual(result["status"], "in_progress")
        self.assertEqual(result["progress_percent"], 0)

    def test_update_progress(self):
        self.manager.start_task("T1")

        result = self.manager.update_progress(
            "T1",
            4
        )

        self.assertEqual(result["status"], "in_progress")
        self.assertEqual(result["completed_work"], 4)
        self.assertEqual(result["remaining_work"], 6)
        self.assertEqual(result["progress_percent"], 40)

    def test_complete_task(self):
        self.manager.start_task("T1")

        result = self.manager.complete_task("T1")

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["completed_work"], 10)
        self.assertEqual(result["remaining_work"], 0)
        self.assertEqual(result["progress_percent"], 100)

    def test_fail_task(self):
        self.manager.start_task("T1")

        result = self.manager.fail_task("T1")

        self.assertEqual(result["status"], "failed")

    def test_cannot_update_completed_task(self):
        self.manager.complete_task("T1")

        with self.assertRaises(ValueError):
            self.manager.update_progress("T1", 1)

    def test_cannot_complete_failed_task(self):
        self.manager.fail_task("T1")

        with self.assertRaises(ValueError):
            self.manager.complete_task("T1")

    def test_unknown_task(self):
        with self.assertRaises(ValueError):
            self.manager.get_task_state("UNKNOWN")

    def test_get_all_task_states(self):
        result = self.manager.get_all_task_states()

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["task_id"], "T1")


if __name__ == "__main__":
    unittest.main()
