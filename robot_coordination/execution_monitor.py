
"""Commander Robotics - Execution Monitor V1.0.

Provides execution summaries, progress tracking,
and failure visibility for simulated robot tasks.

Simulation only. This module does not monitor
physical robot hardware.
"""


class ExecutionMonitor:

    def __init__(self, state_manager):
        if not hasattr(state_manager, "get_all_task_states"):
            raise TypeError(
                "state_manager must provide get_all_task_states()."
            )

        self.state_manager = state_manager

    def get_execution_report(self):
        """Build a monitoring report from current task states."""

        task_states = self.state_manager.get_all_task_states()

        total_tasks = len(task_states)

        completed_tasks = [
            task for task in task_states
            if task["status"] == "completed"
        ]

        running_tasks = [
            task for task in task_states
            if task["status"] == "in_progress"
        ]

        pending_tasks = [
            task for task in task_states
            if task["status"] == "pending"
        ]

        failed_tasks = [
            task for task in task_states
            if task["status"] == "failed"
        ]

        total_work = sum(
            task["duration"] for task in task_states
        )

        completed_work = sum(
            task["completed_work"] for task in task_states
        )

        progress_percent = (
            round(completed_work / total_work * 100, 2)
            if total_work > 0 else 0.0
        )

        if total_tasks == 0:
            execution_status = "empty"
        elif failed_tasks:
            execution_status = "attention_required"
        elif len(completed_tasks) == total_tasks:
            execution_status = "completed"
        elif running_tasks:
            execution_status = "running"
        else:
            execution_status = "pending"

        return {
            "component": "execution_monitor",
            "status": "success",
            "execution_status": execution_status,
            "summary": {
                "total_tasks": total_tasks,
                "completed_tasks": len(completed_tasks),
                "running_tasks": len(running_tasks),
                "pending_tasks": len(pending_tasks),
                "failed_tasks": len(failed_tasks),
                "total_work": total_work,
                "completed_work": completed_work,
                "progress_percent": progress_percent,
            },
            "attention_required": [
                {
                    "task_id": task["task_id"],
                    "status": task["status"],
                    "remaining_work": task["remaining_work"],
                }
                for task in failed_tasks
            ],
            "task_states": task_states,
        }
