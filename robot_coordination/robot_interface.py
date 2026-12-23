
"""Commander Robotics - Robot Scheduling Interface.

Connects structured robot tasks to the scheduling engine.
Simulation only: this module does not control physical robots.
"""

from typing import List, Dict, Optional

from .models import Task, Robot, Zone, Schedule
from .scheduler import AuctionScheduler, SafetyConstraintLayer


def validate_inputs(robots, zones, tasks):
    errors = []

    if not robots:
        errors.append("At least one robot is required.")

    if not tasks:
        errors.append("At least one task is required.")

    robot_ids = [robot.robot_id for robot in robots]
    if len(robot_ids) != len(set(robot_ids)):
        errors.append("Duplicate robot IDs detected.")

    task_ids = [task.task_id for task in tasks]
    if len(task_ids) != len(set(task_ids)):
        errors.append("Duplicate task IDs detected.")

    for robot in robots:
        if not robot.robot_id:
            errors.append("Robot ID cannot be empty.")

        if robot.available_at < 0:
            errors.append("Robot available_at cannot be negative.")

    for zone_id, zone in zones.items():
        if zone_id != zone.zone_id:
            errors.append(
                f"Zone key mismatch: {zone_id} != {zone.zone_id}"
            )

    for task in tasks:
        if not task.task_id:
            errors.append("Task ID cannot be empty.")

        if task.duration <= 0:
            errors.append(
                f"Task {task.task_id}: duration must be positive."
            )

        if task.completed_work < 0:
            errors.append(
                f"Task {task.task_id}: completed_work cannot be negative."
            )

        if task.completed_work > task.duration:
            errors.append(
                f"Task {task.task_id}: completed_work exceeds duration."
            )

        if task.release_time < 0:
            errors.append(
                f"Task {task.task_id}: release_time cannot be negative."
            )

        if task.zone and task.zone not in zones:
            errors.append(
                f"Task {task.task_id}: unknown zone {task.zone}."
            )

    return errors


def schedule_to_dict(schedule):
    return {
        "assignments": [
            {
                "task_id": item.task_id,
                "robot_id": item.robot_id,
                "start": item.start,
                "end": item.end,
                "reason": item.reason,
            }
            for item in schedule.assignments
        ],
        "decision_log": schedule.decision_log,
        "conflict_log": schedule.conflict_log,
        "makespan": schedule.makespan,
    }


def task_states_to_dict(tasks):
    states = []

    for task in tasks:
        progress_percent = (
            round(task.completed_work / task.duration * 100, 2)
            if task.duration > 0
            else 0
        )

        states.append({
            "task_id": task.task_id,
            "status": task.status,
            "duration": task.duration,
            "completed_work": task.completed_work,
            "remaining_work": task.remaining_work,
            "progress_percent": progress_percent,
        })

    return states


def run_robot_schedule(
    robots,
    zones,
    tasks,
    safety=None
):
    errors = validate_inputs(robots, zones, tasks)

    if errors:
        return {
            "status": "failed",
            "validation": {
                "valid": False,
                "errors": errors,
            },
            "schedule": None,
            "task_states": None,
        }

    try:
        scheduler = AuctionScheduler(
            robots=robots,
            zones=zones,
            safety=safety,
        )

        schedule = scheduler.schedule_tasks(tasks)

        assigned_ids = {
            item.task_id for item in schedule.assignments
        }

        # Completed tasks do not need new assignments.
        schedulable_tasks = [
            task for task in tasks
            if task.status != "completed"
        ]

        unassigned_ids = [
            task.task_id
            for task in schedulable_tasks
            if task.task_id not in assigned_ids
        ]

        all_assigned = len(unassigned_ids) == 0

        completed_count = sum(
            1 for task in tasks
            if task.status == "completed"
        )

        return {
            "status": "success" if all_assigned else "partial",

            "validation": {
                "valid": all_assigned,
                "total_tasks": len(tasks),
                "completed_tasks": completed_count,
                "schedulable_tasks": len(schedulable_tasks),
                "assigned_tasks": len(assigned_ids),
                "unassigned_tasks": unassigned_ids,
                "errors": [],
            },

            "schedule": schedule_to_dict(schedule),

            "task_states": task_states_to_dict(tasks),
        }

    except Exception as error:
        return {
            "status": "failed",
            "validation": {
                "valid": False,
                "errors": [str(error)],
            },
            "schedule": None,
            "task_states": None,
        }
