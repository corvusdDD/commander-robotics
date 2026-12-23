
"""Commander Robotics - Scheduling Data Models.

Simulation data models. These models do not provide
physical robot safety certification or control.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Set, Optional, Tuple


TASK_STATUSES = {
    "pending",
    "in_progress",
    "completed",
    "failed",
}


@dataclass
class Task:
    task_id: str
    duration: float
    required_capabilities: Set[str]
    zone: Optional[str] = None
    priority: int = 0
    release_time: float = 0.0
    status: str = "pending"

    # Amount of work already completed.
    completed_work: float = 0.0

    def __post_init__(self):
        if self.status not in TASK_STATUSES:
            raise ValueError(
                f"Invalid task status: {self.status}"
            )

        if self.completed_work < 0:
            raise ValueError(
                "completed_work cannot be negative"
            )

        if self.completed_work > self.duration:
            raise ValueError(
                "completed_work cannot exceed duration"
            )

        if self.status == "completed":
            self.completed_work = self.duration

    @property
    def remaining_work(self) -> float:
        """Return the amount of unfinished work."""
        return max(
            0.0,
            self.duration - self.completed_work
        )

    def record_progress(self, work: float) -> None:
        """Record simulated execution progress.

        This method records progress explicitly.
        It does not infer execution from scheduled time.
        """

        if work <= 0:
            raise ValueError(
                "Progress must be greater than zero"
            )

        if self.status in {"completed", "failed"}:
            raise ValueError(
                f"Cannot update progress for {self.status} task"
            )

        self.completed_work = min(
            self.duration,
            self.completed_work + work
        )

        if self.remaining_work == 0:
            self.status = "completed"
        else:
            self.status = "in_progress"

    def mark_failed(self) -> None:
        """Mark the task as failed without losing its progress."""
        if self.status == "completed":
            raise ValueError(
                "A completed task cannot be marked failed"
            )

        self.status = "failed"


@dataclass
class Robot:
    robot_id: str
    capabilities: Set[str]
    location: str
    available_at: float = 0.0
    failed: bool = False


@dataclass
class Zone:
    zone_id: str
    shared: bool = True


@dataclass
class Assignment:
    task_id: str
    robot_id: str
    start: float
    end: float
    reason: str


@dataclass
class Schedule:
    assignments: List[Assignment] = field(default_factory=list)
    conflict_log: List[str] = field(default_factory=list)
    decision_log: List[str] = field(default_factory=list)

    @property
    def makespan(self) -> float:
        return max(
            (assignment.end for assignment in self.assignments),
            default=0.0
        )

    def to_gantt(self) -> List[Tuple[str, str, float, float]]:
        return [
            (
                assignment.robot_id,
                assignment.task_id,
                assignment.start,
                assignment.end
            )
            for assignment in self.assignments
        ]
