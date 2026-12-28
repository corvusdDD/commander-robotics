"""Commander Robotics - Execution Coordinator V1.0.

Coordinates simulated task scheduling, execution state,
event logging, and execution monitoring.

Simulation only. No physical robot control.
"""

from typing import Optional
from copy import deepcopy
from math import isfinite
from .execution_event_log import ExecutionEventLog
from .execution_monitor import ExecutionMonitor
from .execution_state import ExecutionStateManager
from .models import Task
from .scheduler import AuctionScheduler
from .failure_recovery import FailureRecovery


class ExecutionCoordinator:
    """Unified entry point for one simulated execution session."""

    def __init__(
        self,
        robots,
        zones,
        tasks,
        safety=None,
        execution_id: str = "EXEC-001",
        database_path=None,
    ):
        if not execution_id:
            raise ValueError("execution_id cannot be empty.")

        self.robots = robots
        self.zones = zones
        self.tasks = tasks
        self.safety = safety
        self.execution_id = execution_id

        self.state_manager = ExecutionStateManager(tasks)

        self.scheduler = AuctionScheduler(
            robots,
            zones,
            safety=safety
        )
        self.failure_recovery = FailureRecovery(
            scheduler=self.scheduler,
            state_manager=self.state_manager
)

        self.monitor = ExecutionMonitor(
            self.state_manager
        )

        self.event_log = ExecutionEventLog(
            execution_id=execution_id,
            database_path=database_path
        )

        self.schedule = None
        self.current_time = 0.0
        self.initialized = False


    def initialize(self) -> dict:
        """Create the initial schedule and execution event transactionally."""

        if self.initialized:
            raise RuntimeError(
                "Execution session is already initialized."
            )

        # Capture coordinator state.
        original_schedule = self.schedule
        original_initialized = self.initialized
        original_time = self.current_time

        # Capture scheduler state.
        original_scheduler_schedule = (
            self.scheduler.current_schedule
        )

        original_occupancy = self.scheduler.occupancy
        original_occupancy_data = deepcopy(
            original_occupancy._occ
        )

        # Capture robot state.
        original_robot_states = [
            (robot, robot.available_at)
            for robot in self.robots
        ]

        # Capture task state.
        original_task_states = [
            (
                task,
                task.status,
                task.completed_work
            )
            for task in self.tasks
        ]

        try:
            self.schedule = self.scheduler.schedule_tasks(
                self.tasks
            )

            self.event_log.record_event(
                event_type="execution_created",
                simulation_time=self.current_time,
                details={
                    "execution_id": self.execution_id,
                    "total_tasks": len(self.tasks),
                    "assigned_tasks": len(
                        self.schedule.assignments
                    ),
                    "makespan": self.schedule.makespan,
                }
            )

            self.initialized = True

        except Exception:
            # Restore coordinator state.
            self.schedule = original_schedule
            self.initialized = original_initialized
            self.current_time = original_time

            # Restore scheduler state.
            self.scheduler.current_schedule = (
                original_scheduler_schedule
            )

            original_occupancy._occ.clear()
            original_occupancy._occ.update(
                deepcopy(original_occupancy_data)
            )

            self.scheduler.occupancy = original_occupancy

            # Restore robot state.
            for robot, available_at in original_robot_states:
                robot.available_at = available_at

            # Restore task state.
            for task, status, completed_work in original_task_states:
                task.status = status
                task.completed_work = completed_work

            raise

        return self.get_execution_report()


    def _require_initialized(self):
        if not self.initialized:
            raise RuntimeError(
                "Initialize execution before operating on tasks."
            )

    def recover_robot_failure(
        self,
        failed_robot_id: str,
        simulation_time: float,
    ) -> dict:
        """Recover from a robot failure transactionally."""

        self._require_initialized()

        if (
            isinstance(simulation_time, bool)
            or not isinstance(simulation_time, (int, float))
            or not isfinite(simulation_time)
        ):
            raise ValueError(
                "simulation_time must be a finite number."
            )

        if simulation_time < 0:
            raise ValueError(
                "simulation_time cannot be negative."
            )

        if simulation_time < self.current_time:
            raise ValueError(
                "simulation_time cannot move backwards."
            )

        # ----------------------------------
        # 1. Capture the original state
        # ----------------------------------

        robot_snapshot = [
            (
                robot,
                robot.available_at,
                robot.failed,
            )
            for robot in self.scheduler.robots
        ]

        task_snapshot = [
            (
                task,
                task.status,
                task.completed_work,
            )
            for task in self.state_manager.tasks.values()
        ]
        original_task_states = {
            task.task_id: {
                "status": task.status,
                "completed_work": task.completed_work,
                "remaining_work": task.remaining_work,
            }
            for task in self.state_manager.tasks.values()
        }

        old_schedule = self.scheduler.current_schedule

        schedule_snapshot = {
            "assignments": list(old_schedule.assignments),
            "conflict_log": list(old_schedule.conflict_log),
            "decision_log": list(old_schedule.decision_log),
        }

        old_occupancy = self.scheduler.occupancy
        occupancy_snapshot = deepcopy(
            old_occupancy._occ
        )

        old_coordinator_schedule = self.schedule
        old_current_time = self.current_time

        # ----------------------------------
        # 2. Define rollback operation
        # ----------------------------------

        def rollback(report):
            rollback_errors = []

            def restore(description, operation):
                try:
                    operation()
                except Exception as error:
                    rollback_errors.append({
                        "operation": description,
                        "error": str(error),
                    })

            # Restore robot states.
            for robot, available_at, failed in robot_snapshot:
                restore(
                    f"robot {robot.robot_id} available_at",
                    lambda robot=robot, value=available_at:
                        setattr(robot, "available_at", value)
                )

                restore(
                    f"robot {robot.robot_id} failed",
                    lambda robot=robot, value=failed:
                        setattr(robot, "failed", value)
                )

            # Restore task states.
            for task, status, completed_work in task_snapshot:
                restore(
                    f"task {task.task_id} status",
                    lambda task=task, value=status:
                        setattr(task, "status", value)
                )

                restore(
                    f"task {task.task_id} completed_work",
                    lambda task=task, value=completed_work:
                        setattr(task, "completed_work", value)
                )

            # Restore the original schedule contents.
            restore(
                "schedule assignments",
                lambda: old_schedule.assignments.__setitem__(
                    slice(None),
                    schedule_snapshot["assignments"]
                )
            )

            restore(
                "schedule conflict_log",
                lambda: old_schedule.conflict_log.__setitem__(
                    slice(None),
                    schedule_snapshot["conflict_log"]
                )
            )

            restore(
                "schedule decision_log",
                lambda: old_schedule.decision_log.__setitem__(
                    slice(None),
                    schedule_snapshot["decision_log"]
                )
            )

            # Restore scheduler references.
            restore(
                "scheduler current_schedule",
                lambda: setattr(
                    self.scheduler,
                    "current_schedule",
                    old_schedule
                )
            )

            restore(
                "scheduler occupancy reference",
                lambda: setattr(
                    self.scheduler,
                    "occupancy",
                    old_occupancy
                )
            )

            restore(
                "occupancy data",
                lambda: setattr(
                    old_occupancy,
                    "_occ",
                    deepcopy(occupancy_snapshot)
                )
            )

            # Restore coordinator state.
            restore(
                "coordinator schedule",
                lambda: setattr(
                    self,
                    "schedule",
                    old_coordinator_schedule
                )
            )

            restore(
                "coordinator current_time",
                lambda: setattr(
                    self,
                    "current_time",
                    old_current_time
                )
            )

            report["rollback_status"] = (
                "complete"
                if not rollback_errors
                else "incomplete"
            )

            report["rollback_errors"] = rollback_errors

            return report

        # ----------------------------------
        # 3. Execute recovery
        # ----------------------------------

        try:
            report = self.failure_recovery.recover_robot_failure(
                failed_robot_id=failed_robot_id,
                current_time=simulation_time,
            )

        except Exception as error:
            report = {
                "component": "failure_recovery",
                "status": "failed",
                "failure_event": {
                    "failed_robot_id": failed_robot_id,
                    "current_time": simulation_time,
                },
                "error": str(error),
            }

        # ----------------------------------
        # 4. Roll back failed recovery
        # ----------------------------------

        if report.get("status") == "failed":
            return rollback(report)

        # ----------------------------------
        # 5. Validate successful recovery
        # ----------------------------------

        if self.scheduler.current_schedule is None:
            report["status"] = "failed"
            report["error"] = (
                "Recovery completed without a current schedule."
            )

            return rollback(report)

        # Synchronize coordinator state.
        self.schedule = self.scheduler.current_schedule
        self.current_time = simulation_time

        # ----------------------------------
        # 6. Prepare recovery event batch
        # ----------------------------------

        recovery_events = [
            {
                "event_type": "robot_failed",
                "simulation_time": self.current_time,
                "robot_id": failed_robot_id,
                "details": {
                    "recovery_status": report["status"],
                    "summary": report.get("summary", {}),
                },
            }
        ]

        for assignment in report.get("reassigned_tasks", []):
            task_id = assignment["task_id"]
            task = self.state_manager.tasks[task_id]

            previous_state = original_task_states[task_id]

            recovery_events.append({
                "event_type": "task_reassigned",
                "simulation_time": self.current_time,
                "task_id": task_id,
                "robot_id": assignment["robot_id"],
                "details": {
                    "failed_robot_id": failed_robot_id,
                    "start": assignment["start"],
                    "end": assignment["end"],
                    "reason": assignment["reason"],
                    "previous_status": previous_state["status"],
                    "new_status": task.status,
                    "previous_completed_work": (
                        previous_state["completed_work"]
                    ),
                    "completed_work": task.completed_work,
                    "previous_remaining_work": (
                        previous_state["remaining_work"]
                    ),
                    "remaining_work": task.remaining_work,
                },
            })

        # ----------------------------------
        # 7. Commit all recovery events atomically
        # ----------------------------------

        try:
            self.event_log.record_events(
                recovery_events
            )

        except Exception as error:
            report["status"] = "failed"
            report["error"] = (
                f"Recovery event logging failed: {error}"
            )

            return rollback(report)

        # ----------------------------------
        # 8. Return successful recovery report
        # ----------------------------------

        report["execution_report"] = (
            self.get_execution_report()
        )

        return report

    def _get_assignment(self, task_id: str):
        """Find the current assignment for a task."""

        if self.schedule is None:
            return None

        return next(
            (
                item for item in self.schedule.assignments
                if item.task_id == task_id
            ),
            None
        )


    def start_task(self, task_id: str) -> dict:
        """Start a task that has a current robot assignment."""

        self._require_initialized()

        assignment = self._get_assignment(task_id)

        if assignment is None:
            raise ValueError(
                f"Task has no current assignment: {task_id}"
            )

        robot = next(
            (
                item for item in self.robots
                if item.robot_id == assignment.robot_id
            ),
            None
        )

        if robot is None or robot.failed:
            raise ValueError(
                f"Assigned robot is unavailable: "
                f"{assignment.robot_id}"
            )

        task = self.state_manager.tasks[task_id]

        previous_status = task.status
        previous_completed_work = task.completed_work

        state = self.state_manager.start_task(task_id)

        try:
            self.event_log.record_event(
                event_type="task_started",
                simulation_time=self.current_time,
                task_id=task_id,
                robot_id=assignment.robot_id,
                details={
                    **state,
                    "previous_status": previous_status,
                    "new_status": task.status,
                    "previous_completed_work": previous_completed_work,
                    "completed_work": task.completed_work,
                }
            )
        except Exception:
            task.status = previous_status
            task.completed_work = previous_completed_work
            raise

        return state


    def update_progress(
        self,
        task_id: str,
        completed_work: float,
        simulation_time: Optional[float] = None,
    ) -> dict:
        """Record additional simulated work for a task."""

        self._require_initialized()

        new_time = self.current_time

        if simulation_time is not None:
            if (
                isinstance(simulation_time, bool)
                or not isinstance(simulation_time, (int, float))
                or not isfinite(simulation_time)
            ):
                raise ValueError(
                    "simulation_time must be a finite number."
                )

            if simulation_time < 0:
                raise ValueError(
                    "simulation_time cannot be negative."
                )

            if simulation_time < self.current_time:
                raise ValueError(
                    "simulation_time cannot move backwards."
                )

            new_time = simulation_time
        assignment = self._get_assignment(task_id)

        if assignment is None:
            raise ValueError(
                f"Task has no current assignment: {task_id}"
            )

        task = self.state_manager.tasks[task_id]

        previous_status = task.status
        previous_completed_work = task.completed_work
        previous_time = self.current_time

        state = self.state_manager.update_progress(
            task_id,
            completed_work
        )

        event_type = (
            "task_completed"
            if state["status"] == "completed"
            else "progress_updated"
        )

        try:
            self.event_log.record_event(
                event_type=event_type,
                simulation_time=new_time,
                task_id=task_id,
                robot_id=assignment.robot_id,
                details={
                    **state,
                    "previous_status": previous_status,
                    "new_status": task.status,
                    "previous_completed_work": previous_completed_work,
                    "completed_work": task.completed_work,
                    "previous_remaining_work": (
                        task.duration - previous_completed_work
                    ),
                    "remaining_work": task.remaining_work,
                }
            )
        except Exception:
            task.status = previous_status
            task.completed_work = previous_completed_work
            self.current_time = previous_time
            raise

        self.current_time = new_time

        return state



    def complete_task(self, task_id: str) -> dict:
        """Complete all remaining work for a task."""

        self._require_initialized()

        assignment = self._get_assignment(task_id)

        if assignment is None:
            raise ValueError(
                f"Task has no current assignment: {task_id}"
            )

        # Check the current state before changing it.
        previous_state = self.state_manager.get_task_state(
            task_id
        )

        # Avoid recording duplicate completion events.
        if previous_state["status"] == "completed":
            return previous_state

        task = self.state_manager.tasks[task_id]

        previous_status = task.status
        previous_completed_work = task.completed_work

        state = self.state_manager.complete_task(task_id)

        try:
            self.event_log.record_event(
                event_type="task_completed",
                simulation_time=self.current_time,
                task_id=task_id,
                robot_id=assignment.robot_id,
                details={
                    **state,
                    "previous_status": previous_status,
                    "new_status": task.status,
                    "previous_completed_work": previous_completed_work,
                    "completed_work": task.completed_work,
                    "previous_remaining_work": (
                        task.duration - previous_completed_work
                    ),
                    "remaining_work": task.remaining_work,
                }
            )
        except Exception:
            task.status = previous_status
            task.completed_work = previous_completed_work
            raise

        return state

    def fail_task(self, task_id: str) -> dict:
        """Mark a task as failed and record the event transactionally."""

        self._require_initialized()

        # Validate the task ID using the state manager's public interface.
        self.state_manager.get_task_state(task_id)

        task = self.state_manager.tasks[task_id]

        previous_status = task.status
        previous_completed_work = task.completed_work
        previous_remaining_work = task.remaining_work

        # Avoid duplicate failure events.
        if previous_status == "failed":
            return self.state_manager.get_task_state(task_id)

        # A completed task cannot be marked as failed.
        state = self.state_manager.fail_task(task_id)

        assignment = self._get_assignment(task_id)

        robot_id = (
            assignment.robot_id
            if assignment is not None
            else None
        )

        try:
            self.event_log.record_event(
                event_type="task_failed",
                simulation_time=self.current_time,
                task_id=task_id,
                robot_id=robot_id,
                details={
                    **state,
                    "previous_status": previous_status,
                    "new_status": task.status,
                    "previous_completed_work": previous_completed_work,
                    "completed_work": task.completed_work,
                    "previous_remaining_work": previous_remaining_work,
                    "remaining_work": task.remaining_work,
                }
            )

        except Exception:
            # Restore the task if event recording fails.
            task.status = previous_status
            task.completed_work = previous_completed_work
            raise

        return state

    def get_execution_report(self) -> dict:
        """Return the current monitoring report."""

        self._require_initialized()

        report = self.monitor.get_execution_report()

        report["execution_id"] = self.execution_id
        report["simulation_time"] = self.current_time
        report["event_count"] = (
            self.event_log.get_event_count()
        )

        return report

    def get_event_history(self) -> list:
        """Return all events for this execution session."""

        return self.event_log.get_events()
