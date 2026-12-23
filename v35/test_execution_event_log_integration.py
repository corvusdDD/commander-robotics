
import unittest

from coordinator import TaskCoordinator

from robot_coordination.models import (
    Robot,
    Zone,
    Task
)


class TestExecutionEventLogIntegration(unittest.TestCase):

    def setUp(self):
        import uuid
        self.execution_id = "EVENT-TEST-" + uuid.uuid4().hex
        self.other_execution_id = "EVENT-TEST-OTHER-" + uuid.uuid4().hex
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
            execution_id=self.execution_id,
            robots=self.robots,
            zones=self.zones,
            tasks=self.tasks
        )

        self.assertEqual(result["status"], "success")

    def get_events(self):
        return self.coordinator.get_execution_events(
            self.execution_id
        )["events"]

    def test_execution_created_event(self):
        events = self.get_events()

        self.assertEqual(len(events), 1)
        self.assertEqual(
            events[0]["event_type"],
            "execution_created"
        )

        self.assertEqual(
            events[0]["execution_id"],
            self.execution_id
        )

    def test_task_started_event(self):
        result = self.coordinator.start_robot_task(
            self.execution_id,
            "T1"
        )

        self.assertEqual(result["status"], "success")

        events = self.get_events()

        started = [
            event for event in events
            if event["event_type"] == "task_started"
        ]

        self.assertEqual(len(started), 1)
        self.assertEqual(started[0]["task_id"], "T1")

    def test_progress_updated_event(self):
        result = self.coordinator.update_robot_task_progress(
            self.execution_id,
            "T1",
            3
        )

        self.assertEqual(result["status"], "success")

        events = self.get_events()

        progress_events = [
            event for event in events
            if event["event_type"] == "progress_updated"
        ]

        self.assertEqual(len(progress_events), 1)
        self.assertEqual(
            progress_events[0]["details"]["completed_work"],
            3
        )

    def test_automatic_completion_event(self):
        self.coordinator.start_robot_task(
            self.execution_id,
            "T1"
        )

        result = self.coordinator.update_robot_task_progress(
            self.execution_id,
            "T1",
            10
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(
            result["task_state"]["status"],
            "completed"
        )

        events = self.get_events()

        progress_events = [
            event for event in events
            if event["event_type"] == "progress_updated"
        ]

        completion_events = [
            event for event in events
            if event["event_type"] == "task_completed"
        ]

        self.assertEqual(len(progress_events), 1)
        self.assertEqual(len(completion_events), 1)

    def test_manual_completion_event_is_not_duplicated(self):
        first = self.coordinator.complete_robot_task(
            self.execution_id,
            "T1"
        )

        second = self.coordinator.complete_robot_task(
            self.execution_id,
            "T1"
        )

        self.assertEqual(first["status"], "success")
        self.assertEqual(second["status"], "success")

        events = self.get_events()

        completion_events = [
            event for event in events
            if (
                event["event_type"] == "task_completed"
                and event["task_id"] == "T1"
            )
        ]

        self.assertEqual(len(completion_events), 1)

    def test_task_failed_event(self):
        result = self.coordinator.fail_robot_task(
            self.execution_id,
            "T1"
        )

        self.assertEqual(result["status"], "success")

        events = self.get_events()

        failed_events = [
            event for event in events
            if event["event_type"] == "task_failed"
        ]

        self.assertEqual(len(failed_events), 1)
        self.assertEqual(failed_events[0]["task_id"], "T1")

    def test_robot_failure_and_reassignment_events(self):
        self.coordinator.start_robot_task(
            self.execution_id,
            "T1"
        )

        self.coordinator.update_robot_task_progress(
            self.execution_id,
            "T1",
            4
        )

        result = self.coordinator.recover_robot_failure(
            execution_id=self.execution_id,
            failed_robot_id="R1",
            current_time=4
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(
            result["summary"]["reassigned_tasks"],
            1
        )

        events = self.get_events()

        robot_failed = [
            event for event in events
            if event["event_type"] == "robot_failed"
        ]

        reassigned = [
            event for event in events
            if event["event_type"] == "task_reassigned"
        ]

        recovered = [
            event for event in events
            if event["event_type"] == "task_recovered"
        ]

        self.assertEqual(len(robot_failed), 1)
        self.assertEqual(len(reassigned), 1)
        self.assertEqual(len(recovered), 1)

        self.assertEqual(reassigned[0]["task_id"], "T1")
        self.assertEqual(
            reassigned[0]["details"]["from_robot"],
            "R1"
        )
        self.assertEqual(
            reassigned[0]["details"]["to_robot"],
            "R2"
        )

    def test_execution_event_logs_are_isolated(self):
        other_tasks = [
            Task(
                task_id="T3",
                duration=5,
                required_capabilities={"pick"},
                zone="A"
            )
        ]

        result = self.coordinator.create_robot_execution(
            execution_id=self.other_execution_id,
            robots=self.robots,
            zones=self.zones,
            tasks=other_tasks
        )

        self.assertEqual(result["status"], "success")

        self.coordinator.start_robot_task(
            self.execution_id,
            "T1"
        )

        self.coordinator.start_robot_task(
            self.other_execution_id,
            "T3"
        )

        events_1 = self.coordinator.get_execution_events(
            self.execution_id
        )["events"]

        events_2 = self.coordinator.get_execution_events(
            self.other_execution_id
        )["events"]

        self.assertTrue(
            all(
                event["execution_id"] == self.execution_id
                for event in events_1
            )
        )

        self.assertTrue(
            all(
                event["execution_id"] == self.other_execution_id
                for event in events_2
            )
        )

        self.assertEqual(
            len([
                event for event in events_1
                if event["event_type"] == "task_started"
            ]),
            1
        )

        self.assertEqual(
            len([
                event for event in events_2
                if event["event_type"] == "task_started"
            ]),
            1
        )

    def test_event_query_filters(self):
        self.coordinator.start_robot_task(
            self.execution_id,
            "T1"
        )

        self.coordinator.start_robot_task(
            self.execution_id,
            "T2"
        )

        result = self.coordinator.get_execution_events(
            self.execution_id,
            event_type="task_started"
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["event_count"], 2)

        result = self.coordinator.get_execution_events(
            self.execution_id,
            task_id="T1"
        )

        self.assertEqual(result["status"], "success")

        self.assertTrue(
            all(
                event["task_id"] == "T1"
                for event in result["events"]
            )
        )

    def test_failed_recovery_does_not_create_success_events(self):
        result = self.coordinator.recover_robot_failure(
            execution_id=self.execution_id,
            failed_robot_id="UNKNOWN-ROBOT",
            current_time=0
        )

        self.assertEqual(result["status"], "failed")

        events = self.get_events()

        event_types = [
            event["event_type"]
            for event in events
        ]

        self.assertEqual(
            event_types,
            ["execution_created"]
        )


if __name__ == "__main__":
    unittest.main()


