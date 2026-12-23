"""Commander Robotics - Execution Coordinator V1.0.

Coordinates simulated task scheduling, execution state,
event logging, and execution monitoring.

Simulation only. No physical robot control.
"""

from typing import Optional
from copy import deepcopy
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
        """Create the initial schedule and execution event."""

        if self.initialized:
            raise RuntimeError(
                "Execution session is already initialized."
            )

        self.schedule = self.scheduler.schedule_tasks(
            self.tasks
        )

        self.initialized = True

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
        # 2. Execute recovery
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
        # 3. Roll back if recovery failed
        # ----------------------------------

        if report.get("status") == "failed":

            for robot, available_at, failed in robot_snapshot:
                robot.available_at = available_at
                robot.failed = failed

            for task, status, completed_work in task_snapshot:
                task.status = status
                task.completed_work = completed_work

            old_schedule.assignments[:] = (
                schedule_snapshot["assignments"]
            )
            old_schedule.conflict_log[:] = (
                schedule_snapshot["conflict_log"]
            )
            old_schedule.decision_log[:] = (
                schedule_snapshot["decision_log"]
            )

            self.scheduler.current_schedule = old_schedule
            self.scheduler.occupancy = old_occupancy
            old_occupancy._occ = occupancy_snapshot

            self.schedule = old_coordinator_schedule
            self.current_time = old_current_time

            return report

        # ----------------------------------
        # 4. Synchronize successful recovery
        # ----------------------------------

        if self.scheduler.current_schedule is None:
            raise RuntimeError(
                "Recovery completed without a current schedule."
            )

        self.schedule = self.scheduler.current_schedule
        self.current_time = simulation_time

        # ----------------------------------
        # 5. Record recovery events
        # ----------------------------------

        self.event_log.record_event(
            event_type="robot_failed",
            simulation_time=self.current_time,
            robot_id=failed_robot_id,
            details={
                "recovery_status": report["status"],
                "summary": report.get("summary", {}),
            },
        )

        for assignment in report.get("reassigned_tasks", []):
            self.event_log.record_event(
                event_type="task_reassigned",
                simulation_time=self.current_time,
                task_id=assignment["task_id"],
                robot_id=assignment["robot_id"],
                details={
                    "failed_robot_id": failed_robot_id,
                    "start": assignment["start"],
                    "end": assignment["end"],
                    "reason": assignment["reason"],
                },
            )

        report["execution_report"] = self.get_execution_report()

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

        state = self.state_manager.start_task(task_id)

        self.event_log.record_event(
            event_type="task_started",
            simulation_time=self.current_time,
            task_id=task_id,
            robot_id=assignment.robot_id,
            details=state
        )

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

        # Update task state before advancing simulation time.
        state = self.state_manager.update_progress(
            task_id,
            completed_work
        )

        # Only advance time after the progress update succeeds.
        self.current_time = new_time

        event_type = (
            "task_completed"
            if state["status"] == "completed"
            else "progress_updated"
        )

        self.event_log.record_event(
            event_type=event_type,
            simulation_time=self.current_time,
            task_id=task_id,
            robot_id=assignment.robot_id,
            details=state
        )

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

        state = self.state_manager.complete_task(task_id)

        self.event_log.record_event(
            event_type="task_completed",
            simulation_time=self.current_time,
            task_id=task_id,
            robot_id=assignment.robot_id,
            details=state
        )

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
