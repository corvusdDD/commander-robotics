"""Commander Robotics - Execution Event Log V2.1.

Persistent execution event logging with V1.0 API compatibility.
Supports atomic batch event recording.
Simulation only. No physical robot control.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional
from math import isfinite

from robot_coordination.execution_event_store import (
    ExecutionEventStore
)


VALID_EVENT_TYPES = {
    "execution_created",
    "task_started",
    "progress_updated",
    "task_completed",
    "task_failed",
    "robot_failed",
    "task_reassigned",
    "task_recovered",
}


@dataclass
class ExecutionEvent:
    event_id: int
    execution_id: str
    event_type: str
    timestamp: str
    simulation_time: Optional[float]
    task_id: Optional[str]
    robot_id: Optional[str]
    details: dict


class ExecutionEventLog:
    """Persist and query execution events using SQLite."""

    def __init__(
        self,
        execution_id: str,
        database_path=None
    ):
        if not execution_id:
            raise ValueError("execution_id cannot be empty")

        self.execution_id = execution_id

        self.store = ExecutionEventStore(
            database_path=database_path
        )

    @property
    def events(self) -> List[ExecutionEvent]:
        """Provide the event list interface retained from V1.0."""

        return [
            ExecutionEvent(**event)
            for event in self.get_events()
        ]

    def record_event(
        self,
        event_type: str,
        simulation_time: Optional[float] = None,
        task_id: Optional[str] = None,
        robot_id: Optional[str] = None,
        details: Optional[dict] = None,
    ) -> dict:
        """Record one event while preserving the original API."""

        results = self.record_events([
            {
                "event_type": event_type,
                "simulation_time": simulation_time,
                "task_id": task_id,
                "robot_id": robot_id,
                "details": details,
            }
        ])

        return results[0]

    def record_events(
        self,
        events: List[dict]
    ) -> List[dict]:
        """Record multiple events in one atomic store transaction."""

        if not events:
            return []

        prepared_events = []

        for event_data in events:
            event_type = event_data.get("event_type")

            if event_type not in VALID_EVENT_TYPES:
                raise ValueError(
                    f"Invalid event type: {event_type}"
                )

            simulation_time = event_data.get(
                "simulation_time"
            )

            if simulation_time is not None:
                if (
                    isinstance(simulation_time, bool)
                    or not isinstance(simulation_time, (int, float))
                    or not isfinite(simulation_time)
                ):
                    raise ValueError(
                        "simulation_time must be a finite number"
                    )

                if simulation_time < 0:
                    raise ValueError(
                        "simulation_time cannot be negative"
                    )

            prepared_events.append({
                "event_id": 0,
                "execution_id": self.execution_id,
                "event_type": event_type,
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "simulation_time": simulation_time,
                "task_id": event_data.get("task_id"),
                "robot_id": event_data.get("robot_id"),
                "details": event_data.get("details") or {},
            })

        return self.store.append_events(
            prepared_events
        )

    def get_events(
        self,
        event_type: Optional[str] = None,
        task_id: Optional[str] = None,
    ) -> List[dict]:

        return self.store.get_events(
            execution_id=self.execution_id,
            event_type=event_type,
            task_id=task_id
        )

    def get_event_count(self) -> int:
        return self.store.get_event_count(
            self.execution_id
        )

    def clear(self) -> None:
        self.store.clear_execution(
            self.execution_id
        )
