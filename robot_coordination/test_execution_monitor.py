
import unittest

from robot_coordination.models import Task
from robot_coordination.execution_state import ExecutionStateManager
from robot_coordination.execution_monitor import ExecutionMonitor


class TestExecutionMonitor(unittest.TestCase):

    def create_monitor(self, tasks):
        manager = ExecutionStateManager(tasks)
        return manager, ExecutionMonitor(manager)

    def test_pending_execution_report(self):
        tasks = [
            Task("T1", 10, {"pick"}),
            Task("T2", 20, {"move"})
        ]

        manager, monitor = self.create_monitor(tasks)
        report = monitor.get_execution_report()

        self.assertEqual(report["status"], "success")
        self.assertEqual(report["execution_status"], "pending")
        self.assertEqual(report["summary"]["total_tasks"], 2)
        self.assertEqual(report["summary"]["pending_tasks"], 2)
        self.assertEqual(report["summary"]["progress_percent"], 0.0)

    def test_running_execution_report(self):
        tasks = [
            Task("T1", 10, {"pick"}),
            Task("T2", 20, {"move"})
        ]

        manager, monitor = self.create_monitor(tasks)

        manager.start_task("T1")
        manager.update_progress("T1", 4)

        report = monitor.get_execution_report()

        self.assertEqual(report["execution_status"], "running")
        self.assertEqual(report["summary"]["running_tasks"], 1)
        self.assertEqual(report["summary"]["pending_tasks"], 1)
        self.assertEqual(report["summary"]["completed_work"], 4.0)
        self.assertEqual(report["summary"]["progress_percent"], 13.33)

    def test_completed_execution_report(self):
        tasks = [
            Task("T1", 10, {"pick"}),
            Task("T2", 20, {"move"})
        ]

        manager, monitor = self.create_monitor(tasks)

        manager.complete_task("T1")
        manager.complete_task("T2")

        report = monitor.get_execution_report()

        self.assertEqual(report["execution_status"], "completed")
        self.assertEqual(report["summary"]["completed_tasks"], 2)
        self.assertEqual(report["summary"]["progress_percent"], 100.0)

    def test_failed_task_requires_attention(self):
        tasks = [
            Task("T1", 10, {"pick"}),
            Task("T2", 20, {"move"})
        ]

        manager, monitor = self.create_monitor(tasks)

        manager.start_task("T1")
        manager.update_progress("T1", 4)
        manager.fail_task("T1")

        report = monitor.get_execution_report()

        self.assertEqual(
            report["execution_status"],
            "attention_required"
        )
        self.assertEqual(report["summary"]["failed_tasks"], 1)
        self.assertEqual(len(report["attention_required"]), 1)
        self.assertEqual(
            report["attention_required"][0]["task_id"],
            "T1"
        )

    def test_empty_execution_report(self):
        manager, monitor = self.create_monitor([])

        report = monitor.get_execution_report()

        self.assertEqual(report["execution_status"], "empty")
        self.assertEqual(report["summary"]["total_tasks"], 0)
        self.assertEqual(report["summary"]["progress_percent"], 0.0)

    def test_invalid_state_manager(self):
        with self.assertRaises(TypeError):
            ExecutionMonitor(object())


if __name__ == "__main__":
    unittest.main()
