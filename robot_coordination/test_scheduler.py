
import unittest

from robot_coordination.models import Task, Robot, Zone
from robot_coordination.scheduler import AuctionScheduler, SafetyConstraintLayer


class TestAuctionScheduler(unittest.TestCase):

    def create_basic_data(self):
        robots = [
            Robot("R1", {"pick", "weld"}, "A"),
            Robot("R2", {"pick", "inspect"}, "B"),
        ]

        zones = {
            "Z1": Zone("Z1", shared=True),
            "Z2": Zone("Z2", shared=True),
        }

        tasks = [
            Task("T1", 10, {"pick"}, zone="Z1", priority=2),
            Task("T2", 12, {"weld"}, zone="Z1", priority=1),
            Task("T3", 8, {"inspect"}, zone="Z2", priority=1),
        ]

        return robots, zones, tasks

    def test_all_tasks_assigned(self):
        robots, zones, tasks = self.create_basic_data()

        scheduler = AuctionScheduler(robots, zones)
        schedule = scheduler.schedule_tasks(tasks)

        self.assertEqual(len(schedule.assignments), 3)

    def test_capability_filtering(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"weld"}, "B"),
        ]

        zones = {}
        task = Task("T1", 10, {"weld"}, priority=1)

        scheduler = AuctionScheduler(robots, zones)
        schedule = scheduler.schedule_tasks([task])

        self.assertEqual(len(schedule.assignments), 1)
        self.assertEqual(schedule.assignments[0].robot_id, "R2")

    def test_zone_conflict_serialized(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
        ]

        zones = {
            "Z1": Zone("Z1", shared=True),
        }

        tasks = [
            Task("T1", 10, {"pick"}, zone="Z1", priority=2),
            Task("T2", 10, {"pick"}, zone="Z1", priority=1),
        ]

        scheduler = AuctionScheduler(robots, zones)
        schedule = scheduler.schedule_tasks(tasks)

        assignments = sorted(
            schedule.assignments,
            key=lambda item: item.start
        )

        self.assertEqual(len(assignments), 2)

        self.assertTrue(
            assignments[0].end <= assignments[1].start
            or assignments[1].end <= assignments[0].start
        )

    def test_human_presence_slows_task(self):
        robots = [Robot("R1", {"pick"}, "A")]
        zones = {"Z1": Zone("Z1", shared=True)}

        safety = SafetyConstraintLayer(speed_factor=0.5)
        safety.set_human_presence("Z1", True)

        task = Task("T1", 10, {"pick"}, zone="Z1")

        scheduler = AuctionScheduler(
            robots,
            zones,
            safety
        )

        schedule = scheduler.schedule_tasks([task])

        self.assertEqual(len(schedule.assignments), 1)

        assignment = schedule.assignments[0]

        self.assertAlmostEqual(
            assignment.end - assignment.start,
            20.0
        )

    def test_pause_window_respected(self):
        robots = [Robot("R1", {"pick"}, "A")]
        zones = {"Z1": Zone("Z1", shared=True)}

        safety = SafetyConstraintLayer()
        safety.add_pause_window("Z1", 0.0, 15.0)

        task = Task("T1", 10, {"pick"}, zone="Z1")

        scheduler = AuctionScheduler(
            robots,
            zones,
            safety
        )

        schedule = scheduler.schedule_tasks([task])

        self.assertEqual(len(schedule.assignments), 1)

        self.assertGreaterEqual(
            schedule.assignments[0].start,
            15.0
        )

    def test_reschedule_on_failure(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
        ]

        zones = {"Z1": Zone("Z1", shared=True)}

        tasks = [
            Task("T1", 10, {"pick"}, zone="Z1"),
            Task("T2", 10, {"pick"}, zone="Z1"),
        ]

        scheduler = AuctionScheduler(robots, zones)

        scheduler.schedule_tasks(tasks)

        new_schedule = scheduler.reschedule(
            tasks,
            failed_robot_id="R1"
        )

        self.assertTrue(
            all(
                assignment.robot_id != "R1"
                for assignment in new_schedule.assignments
            )
        )

        self.assertTrue(robots[0].failed)

    
    def test_completed_task_is_skipped_during_reschedule(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
        ]

        zones = {"Z1": Zone("Z1", shared=True)}

        completed_task = Task(
            "DONE", 10, {"pick"}, zone="Z1"
        )
        completed_task.status = "completed"

        pending_task = Task(
            "PENDING", 10, {"pick"}, zone="Z1"
        )

        tasks = [completed_task, pending_task]

        scheduler = AuctionScheduler(robots, zones)

        new_schedule = scheduler.reschedule(
            tasks,
            failed_robot_id="R1"
        )

        assigned_ids = [
            item.task_id
            for item in new_schedule.assignments
        ]

        self.assertNotIn("DONE", assigned_ids)
        self.assertIn("PENDING", assigned_ids)

        self.assertTrue(
            any(
                "[SKIP_COMPLETED] DONE" in item
                for item in new_schedule.decision_log
            )
        )

    def test_unassignable_task_is_logged_after_failure(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"inspect"}, "B"),
        ]

        task = Task(
            "WELD_TASK",
            10,
            {"weld"}
        )

        scheduler = AuctionScheduler(robots, {})

        new_schedule = scheduler.reschedule(
            [task],
            failed_robot_id="R1"
        )

        self.assertEqual(
            len(new_schedule.assignments),
            0
        )

        self.assertTrue(
            any(
                "[NO_ROBOT]" in item
                for item in new_schedule.conflict_log
            )
        )

    
    def test_incremental_preserves_healthy_robot_assignments(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
        ]

        zones = {"Z1": Zone("Z1", shared=True)}

        tasks = [
            Task("T1", 10, {"pick"}, zone="Z1"),
            Task("T2", 10, {"pick"}, zone="Z1"),
            Task("T3", 10, {"pick"}, zone="Z1"),
        ]

        scheduler = AuctionScheduler(robots, zones)

        initial = scheduler.schedule_tasks(tasks)

        # Identify a task originally assigned to R2.
        r2_assignment = next(
            item for item in initial.assignments
            if item.robot_id == "R2"
        )

        r2_task_id = r2_assignment.task_id

        result = scheduler.reschedule_incremental(
            tasks,
            failed_robot_id="R1",
            current_time=0
        )

        preserved = [
            item for item in result.assignments
            if item.task_id == r2_task_id
        ]

        self.assertEqual(len(preserved), 1)
        self.assertEqual(
            preserved[0].robot_id,
            "R2"
        )

        self.assertTrue(
            any(
                "[RESCHEDULE_MODE] INCREMENTAL" in item
                for item in result.decision_log
            )
        )

    def test_incremental_does_not_assign_failed_robot(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
        ]

        tasks = [
            Task("T1", 10, {"pick"}),
            Task("T2", 10, {"pick"}),
        ]

        scheduler = AuctionScheduler(robots, {})

        scheduler.schedule_tasks(tasks)

        result = scheduler.reschedule_incremental(
            tasks,
            failed_robot_id="R1",
            current_time=0
        )

        self.assertTrue(robots[0].failed)

        self.assertTrue(
            all(
                item.robot_id != "R1"
                for item in result.assignments
            )
        )

    def test_incremental_skips_completed_tasks(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
        ]

        completed = Task("DONE", 10, {"pick"})
        pending = Task("PENDING", 10, {"pick"})

        scheduler = AuctionScheduler(robots, {})

        scheduler.schedule_tasks([completed, pending])

        completed.status = "completed"

        result = scheduler.reschedule_incremental(
            [completed, pending],
            failed_robot_id="R1",
            current_time=0
        )

        assigned_ids = [
            item.task_id for item in result.assignments
        ]

        self.assertNotIn("DONE", assigned_ids)
        self.assertIn("PENDING", assigned_ids)

    
    def test_incremental_preserves_future_healthy_assignment(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
        ]

        zones = {"Z1": Zone("Z1", shared=True)}

        tasks = [
            Task("T1", 10, {"pick"}, zone="Z1"),
            Task("T2", 10, {"pick"}, zone="Z1"),
            Task("T3", 10, {"pick"}, zone="Z1"),
        ]

        scheduler = AuctionScheduler(robots, zones)
        initial = scheduler.schedule_tasks(tasks)

        healthy_assignment = next(
            item for item in initial.assignments
            if item.robot_id == "R2"
        )

        result = scheduler.reschedule_incremental(
            tasks,
            failed_robot_id="R1",
            current_time=2
        )

        preserved = [
            item for item in result.assignments
            if item.task_id == healthy_assignment.task_id
        ]

        self.assertEqual(len(preserved), 1)
        self.assertEqual(
            preserved[0].robot_id,
            "R2"
        )
        self.assertEqual(
            preserved[0].start,
            healthy_assignment.start
        )
        self.assertEqual(
            preserved[0].end,
            healthy_assignment.end
        )

    def test_incremental_handles_second_robot_failure(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
            Robot("R3", {"pick"}, "C"),
        ]

        zones = {"Z1": Zone("Z1", shared=True)}

        tasks = [
            Task("T1", 10, {"pick"}, zone="Z1"),
            Task("T2", 10, {"pick"}, zone="Z1"),
            Task("T3", 10, {"pick"}, zone="Z1"),
        ]

        scheduler = AuctionScheduler(robots, zones)

        scheduler.schedule_tasks(tasks)

        first_result = scheduler.reschedule_incremental(
            tasks,
            failed_robot_id="R1",
            current_time=0
        )

        self.assertTrue(robots[0].failed)

        second_result = scheduler.reschedule_incremental(
            tasks,
            failed_robot_id="R2",
            current_time=1
        )

        self.assertTrue(robots[1].failed)

        assigned_ids = [
            item.task_id
            for item in second_result.assignments
        ]

        self.assertEqual(
            len(assigned_ids),
            len(set(assigned_ids))
        )

        self.assertTrue(
            all(
                item.robot_id != "R1"
                and item.robot_id != "R2"
                for item in second_result.assignments
            )
        )

    def test_priority_ordering(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
        ]

        zones = {}

        tasks = [
            Task("LOW", 5, {"pick"}, priority=1),
            Task("HIGH", 5, {"pick"}, priority=10),
            Task("MEDIUM", 5, {"pick"}, priority=5),
        ]

        scheduler = AuctionScheduler(robots, zones)
        schedule = scheduler.schedule_tasks(tasks)

        self.assertEqual(
            schedule.assignments[0].task_id,
            "HIGH"
        )
    
    def test_incremental_reassigns_only_remaining_work(self):
        robots = [
            Robot("R1", {"pick"}, "A"),
            Robot("R2", {"pick"}, "B"),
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

        scheduler = AuctionScheduler(robots, zones)

        initial = scheduler.schedule_tasks([task])

        self.assertEqual(len(initial.assignments), 1)
        self.assertEqual(
            initial.assignments[0].robot_id,
            "R1"
        )

        # Simulate four units of completed work.
        task.record_progress(4)

        self.assertEqual(task.completed_work, 4)
        self.assertEqual(task.remaining_work, 6)

        result = scheduler.reschedule_incremental(
            [task],
            failed_robot_id="R1",
            current_time=4
        )

        self.assertTrue(robots[0].failed)

        self.assertEqual(len(result.assignments), 1)

        assignment = result.assignments[0]

        self.assertEqual(assignment.robot_id, "R2")
        self.assertEqual(assignment.start, 4)
        self.assertEqual(assignment.end, 10)

        self.assertEqual(task.duration, 10)
        self.assertEqual(task.completed_work, 4)
        self.assertEqual(task.remaining_work, 6)
        self.assertEqual(task.status, "pending")


if __name__ == "__main__":
    unittest.main(verbosity=2)
