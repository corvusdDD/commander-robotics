
"""Commander Robotics - Execution State Manager.

Manages simulated task execution states and progress.

Simulation only. This module does not communicate with
or control physical robots.
"""

from typing import Dict, List

from .models import Task


class ExecutionStateManager:
    """Manage task lifecycle and execution progress."""

    def __init__(self, tasks: List[Task]):
        self.tasks: Dict[str, Task] = {}

        for task in tasks:
            if task.task_id in self.tasks:
                raise ValueError(
                    f"Duplicate task ID: {task.task_id}"
                )

            self.tasks[task.task_id] = task

    def _get_task(self, task_id: str) -> Task:
        task = self.tasks.get(task_id)

        if task is None:
            raise ValueError(
                f"Task not found: {task_id}"
            )

        return task

    def start_task(self, task_id: str) -> dict:
        """Start a pending task."""

        task = self._get_task(task_id)

        if task.status != "pending":
            raise ValueError(
                f"Cannot start task with status: {task.status}"
            )

        if task.remaining_work <= 0:
            raise ValueError(
                "Task has no remaining work."
            )

        task.status = "in_progress"

        return self.get_task_state(task_id)

    def update_progress(
        self,
        task_id: str,
        completed_work: float
    ) -> dict:
        """Record additional simulated completed work."""

        task = self._get_task(task_id)

        if task.status not in {"pending", "in_progress"}:
            raise ValueError(
                f"Cannot update task with status: {task.status}"
            )

        task.record_progress(completed_work)

        return self.get_task_state(task_id)

    def complete_task(self, task_id: str) -> dict:
        """Mark all remaining work as completed."""

        task = self._get_task(task_id)

        if task.status == "failed":
            raise ValueError(
                "A failed task cannot be completed directly."
            )

        if task.status == "completed":
            return self.get_task_state(task_id)

        if task.remaining_work > 0:
            task.record_progress(task.remaining_work)
        else:
            task.status = "completed"

        return self.get_task_state(task_id)

    def fail_task(self, task_id: str) -> dict:
        """Mark a task as failed."""

        task = self._get_task(task_id)

        task.mark_failed()

        return self.get_task_state(task_id)

    def get_task_state(self, task_id: str) -> dict:
        """Return the current state of one task."""

        task = self._get_task(task_id)

        progress_percent = (
            round(
                task.completed_work / task.duration * 100,
                2
            )
            if task.duration > 0
            else 0
        )

        return {
            "task_id": task.task_id,
            "status": task.status,
            "duration": task.duration,
            "completed_work": task.completed_work,
            "remaining_work": task.remaining_work,
            "progress_percent": progress_percent,
        }

    def get_all_task_states(self) -> List[dict]:
        """Return the current state of every task."""

        return [
            self.get_task_state(task_id)
            for task_id in self.tasks
        ]
