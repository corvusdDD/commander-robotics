
"""Commander Robotics - Failure Recovery V1.0.

Coordinates simulated robot failure recovery with the
existing AuctionScheduler and ExecutionStateManager.

Simulation only. No physical robot control.
"""

from typing import Dict, List, Any

from .execution_state import ExecutionStateManager
from .scheduler import AuctionScheduler


class FailureRecovery:
    """Coordinate incremental recovery after a robot failure."""

    def __init__(
        self,
        scheduler: AuctionScheduler,
        state_manager: ExecutionStateManager
    ):
        if not isinstance(scheduler, AuctionScheduler):
            raise TypeError(
                "scheduler must be an AuctionScheduler instance."
            )

        if not isinstance(
            state_manager,
            ExecutionStateManager
        ):
            raise TypeError(
                "state_manager must be an ExecutionStateManager instance."
            )

        self.scheduler = scheduler
        self.state_manager = state_manager

    def recover_robot_failure(
        self,
        failed_robot_id: str,
        current_time: float
    ) -> Dict[str, Any]:
        """Recover from a simulated robot failure.

        Preserves unfinished assignments on healthy robots,
        then uses the scheduler's incremental rescheduling.

        Returns a structured recovery report.
        """

        if not failed_robot_id:
            return self._failure_report(
                failed_robot_id,
                current_time,
                "failed_robot_id cannot be empty."
            )

        if current_time < 0:
            return self._failure_report(
                failed_robot_id,
                current_time,
                "current_time cannot be negative."
            )

        robots = self.scheduler.robots

        failed_robot = next(
            (
                robot for robot in robots
                if robot.robot_id == failed_robot_id
            ),
            None
        )

        if failed_robot is None:
            return self._failure_report(
                failed_robot_id,
                current_time,
                f"Robot not found: {failed_robot_id}"
            )

        if failed_robot.failed:
            return self._failure_report(
                failed_robot_id,
                current_time,
                f"Robot is already marked as failed: "
                f"{failed_robot_id}"
            )

        if not hasattr(self.scheduler, "current_schedule"):
            return self._failure_report(
                failed_robot_id,
                current_time,
                "Scheduler has no current_schedule."
            )

        if self.scheduler.current_schedule is None:
            return self._failure_report(
                failed_robot_id,
                current_time,
                "No current schedule is available."
            )

        tasks = list(self.state_manager.tasks.values())

        if not tasks:
            return self._failure_report(
                failed_robot_id,
                current_time,
                "No tasks are available for recovery."
            )

        task_by_id = {
            task.task_id: task for task in tasks
        }

        old_assignments = list(
            self.scheduler.current_schedule.assignments
        )

        # Record unfinished assignments that should be preserved.
        preserved_before_recovery = [
            assignment
            for assignment in old_assignments
            if (
                assignment.robot_id != failed_robot_id
                and assignment.task_id in task_by_id
                and task_by_id[assignment.task_id].status
                != "completed"
                and assignment.end > current_time
            )
        ]

        # Record unfinished tasks previously assigned to the failed robot.
        affected_task_ids = [
            assignment.task_id
            for assignment in old_assignments
            if (
                assignment.robot_id == failed_robot_id
                and assignment.task_id in task_by_id
                and task_by_id[assignment.task_id].status
                != "completed"
            )
        ]

        try:
            new_schedule = self.scheduler.reschedule_incremental(
                tasks=tasks,
                failed_robot_id=failed_robot_id,
                current_time=current_time
            )

        except Exception as error:
            return self._failure_report(
                failed_robot_id,
                current_time,
                str(error)
            )

        new_assignments = list(
            new_schedule.assignments
        )

        assigned_task_ids = {
            assignment.task_id
            for assignment in new_assignments
        }

        preserved_task_ids = {
            assignment.task_id
            for assignment in preserved_before_recovery
            if assignment.task_id in assigned_task_ids
        }

        preserved_tasks = [
            self._assignment_to_dict(assignment)
            for assignment in new_assignments
            if assignment.task_id in preserved_task_ids
        ]

        reassigned_tasks = [
            self._assignment_to_dict(assignment)
            for assignment in new_assignments
            if (
                assignment.task_id in affected_task_ids
                and assignment.task_id not in preserved_task_ids
            )
        ]

        unassigned_tasks = [
            {
                "task_id": task.task_id,
                "status": task.status,
                "remaining_work": task.remaining_work
            }
            for task in tasks
            if (
                task.status != "completed"
                and task.task_id not in assigned_task_ids
            )
        ]

        completed_tasks = [
            task.task_id
            for task in tasks
            if task.status == "completed"
        ]

        retry_pending_tasks = [
            task.task_id
            for task in tasks
            if (
                task.task_id in affected_task_ids
                and task.status == "pending"
            )
        ]

        retry_failed_tasks = [
            task.task_id
            for task in tasks
            if (
                task.task_id in affected_task_ids
                and task.status == "failed"
            )
        ]

        recovery_status = (
            "success"
            if not unassigned_tasks
            else "partial"
        )

        return {
            "component": "failure_recovery",
            "status": recovery_status,
            "failure_event": {
                "failed_robot_id": failed_robot_id,
                "current_time": current_time,
                "robot_marked_failed": failed_robot.failed
            },
            "summary": {
                "total_tasks": len(tasks),
                "affected_tasks": len(affected_task_ids),
                "reassigned_tasks": len(reassigned_tasks),
                "preserved_tasks": len(preserved_tasks),
                "completed_tasks": len(completed_tasks),
                "unassigned_tasks": len(unassigned_tasks),
                "retry_pending_tasks": len(retry_pending_tasks),
                "retry_failed_tasks": len(retry_failed_tasks)
            },
            "reassigned_tasks": reassigned_tasks,
            "preserved_tasks": preserved_tasks,
            "unassigned_tasks": unassigned_tasks,
            "completed_task_ids": completed_tasks,
            "retry_pending_task_ids": retry_pending_tasks,
            "retry_failed_task_ids": retry_failed_tasks,
            "task_states": (
                self.state_manager.get_all_task_states()
            ),
            "schedule": {
                "assignments": [
                    self._assignment_to_dict(item)
                    for item in new_assignments
                ],
                "decision_log": list(
                    new_schedule.decision_log
                ),
                "conflict_log": list(
                    new_schedule.conflict_log
                ),
                "makespan": new_schedule.makespan
            }
        }

    @staticmethod
    def _assignment_to_dict(assignment) -> dict:
        """Convert one assignment into a serializable dictionary."""

        return {
            "task_id": assignment.task_id,
            "robot_id": assignment.robot_id,
            "start": assignment.start,
            "end": assignment.end,
            "reason": assignment.reason
        }

    @staticmethod
    def _failure_report(
        failed_robot_id,
        current_time,
        error
    ) -> dict:
        """Build a standard failure response."""

        return {
            "component": "failure_recovery",
            "status": "failed",
            "failure_event": {
                "failed_robot_id": failed_robot_id,
                "current_time": current_time
            },
            "error": error
        }
