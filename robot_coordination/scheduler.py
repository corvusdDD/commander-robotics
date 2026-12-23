
"""协作调度器：任务分配、区域冲突检测、人机约束和故障重调度。

注意：本模块为仿真示例，不构成任何功能安全认证。
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

try:
    from .models import Task, Robot, Zone, Assignment, Schedule
except ImportError:
    from models import Task, Robot, Zone, Assignment, Schedule


class ZoneOccupancyTable:
    """区域占用表：记录每个共享区域的占用区间。"""

    def __init__(self) -> None:
        self._occ: Dict[str, List[Tuple[float, float, str]]] = {}

    def is_free(self, zone: str, start: float, end: float) -> bool:
        for occupied_start, occupied_end, _ in self._occ.get(zone, []):
            if start < occupied_end and occupied_start < end:
                return False
        return True

    def earliest_free(
        self,
        zone: str,
        start: float,
        duration: float
    ) -> float:
        """返回不早于 start 的最早可用开始时刻。"""

        current_time = start

        while True:
            conflict_end = None

            for occupied_start, occupied_end, _ in sorted(
                self._occ.get(zone, [])
            ):
                if (
                    current_time < occupied_end
                    and occupied_start < current_time + duration
                ):
                    conflict_end = occupied_end
                    break

            if conflict_end is None:
                return current_time

            current_time = conflict_end

    def occupy(
        self,
        zone: str,
        start: float,
        end: float,
        task_id: str
    ) -> None:
        self._occ.setdefault(zone, []).append(
            (start, end, task_id)
        )


class SafetyConstraintLayer:
    """调度级人机约束模型，不属于安全认证系统。"""

    def __init__(self, speed_factor: float = 0.5) -> None:
        if not 0 < speed_factor <= 1:
            raise ValueError("speed_factor 必须大于 0 且不超过 1")

        self.speed_factor = speed_factor
        self.human_present: Dict[str, bool] = {}
        self.pause_windows: Dict[str, List[Tuple[float, float]]] = {}

    def set_human_presence(
        self,
        zone: str,
        present: bool
    ) -> None:
        self.human_present[zone] = present

    def add_pause_window(
        self,
        zone: str,
        start: float,
        end: float
    ) -> None:
        if start < 0 or end <= start:
            raise ValueError("暂停窗口时间范围无效")

        self.pause_windows.setdefault(zone, []).append(
            (start, end)
        )

    def effective_duration(
        self,
        zone: Optional[str],
        base: float
    ) -> float:
        if base < 0:
            raise ValueError("任务时长不能为负数")

        if zone and self.human_present.get(zone, False):
            return base / self.speed_factor

        return base

    def next_allowed_start(
        self,
        zone: Optional[str],
        start: float
    ) -> float:
        if not zone:
            return start

        current_time = start

        while True:
            next_time = current_time

            for pause_start, pause_end in sorted(
                self.pause_windows.get(zone, [])
            ):
                if pause_start <= current_time < pause_end:
                    next_time = max(next_time, pause_end)

            if next_time == current_time:
                return current_time

            current_time = next_time


class AuctionScheduler:
    """可解释的贪心任务分配调度器。"""

    def __init__(
        self,
        robots: List[Robot],
        zones: Dict[str, Zone],
        safety: Optional[SafetyConstraintLayer] = None
    ) -> None:
        self.robots = robots
        self.zones = zones
        self.safety = safety or SafetyConstraintLayer()
        self.occupancy = ZoneOccupancyTable()
        self.current_schedule = Schedule()
    def _eligible(self, robot: Robot, task: Task) -> bool:
        return (
            not robot.failed
            and task.required_capabilities.issubset(
                robot.capabilities
            )
        )

    def _cost(
        self,
        robot: Robot,
        task: Task,
        start: float,
        duration: float
    ) -> float:
        load_penalty = robot.available_at * 0.1
        zone_penalty = 0.0

        zone = self.zones.get(task.zone) if task.zone else None

        if (
            task.zone
            and zone is not None
            and zone.shared
            and not self.occupancy.is_free(
                task.zone,
                start,
                start + duration
            )
        ):
            zone_penalty = 100.0

        return load_penalty + zone_penalty

    def assign_task(
        self,
        task: Task,
        schedule: Schedule
    ) -> Optional[Assignment]:

        if task.remaining_work <= 0:
            schedule.conflict_log.append(
                f"[INVALID_TASK] task={task.task_id} 时长必须大于零"
            )
            return None

        candidates = [
            robot
            for robot in self.robots
            if self._eligible(robot, task)
        ]

        if not candidates:
            schedule.conflict_log.append(
                f"[NO_ROBOT] task={task.task_id} "
                f"没有满足能力要求的可用机器人"
            )
            return None

        best = None

        zone = self.zones.get(task.zone) if task.zone else None
        shared_zone = bool(zone and zone.shared)

        duration = self.safety.effective_duration(
                task.zone,
                task.remaining_work
)

        for robot in candidates:
            start = max(
                robot.available_at,
                task.release_time
            )

            start = self.safety.next_allowed_start(
                task.zone,
                start
            )

            if shared_zone:
                start = self.occupancy.earliest_free(
                    task.zone,
                    start,
                    duration
                )

            cost = self._cost(
                robot,
                task,
                start,
                duration
            )

            if best is None or cost < best[0]:
                best = (cost, robot, start)

        cost, robot, start = best
        end = start + duration

        if shared_zone:
            self.occupancy.occupy(
                task.zone,
                start,
                end,
                task.task_id
            )

        previous_available_at = robot.available_at
        robot.available_at = end

        load_penalty = previous_available_at * 0.1

        reason = (
            f"cost={cost:.2f}, "
            f"load={load_penalty:.2f}, "
            f"zone={task.zone or '-'}, "
            f"duration={duration:.1f}s"
        )

        assignment = Assignment(
            task_id=task.task_id,
            robot_id=robot.robot_id,
            start=start,
            end=end,
            reason=reason
        )

        schedule.assignments.append(assignment)

# A failed task becomes pending when a retry is scheduled.
# Scheduling does not mean physical execution has started.
        if task.status == "failed":
         task.status = "pending"

         schedule.decision_log.append(
             f"[RETRY] {task.task_id} scheduled with "
             f"{task.remaining_work:.1f}s remaining work."
    )

        schedule.decision_log.append(
            f"[ASSIGN] {task.task_id} -> {robot.robot_id} "
            f"[{start:.1f}, {end:.1f}] {reason}"
        )

        return assignment

    
    def schedule_tasks(self, tasks: List[Task]) -> Schedule:
        schedule = Schedule()

        completed_tasks = [
            task for task in tasks
            if task.status == "completed"
        ]

        unfinished_tasks = [
            task for task in tasks
            if task.status != "completed"
        ]

        for task in completed_tasks:
            schedule.decision_log.append(
                f"[SKIP_COMPLETED] {task.task_id} "
                "already completed; excluded from scheduling."
            )

        ordered_tasks = sorted(
            unfinished_tasks,
            key=lambda task: (
                -task.priority,
                task.release_time,
                task.task_id
            )
        )

        for task in ordered_tasks:
            self.assign_task(task, schedule)

        self.current_schedule = schedule
        return schedule


    
    def reschedule(
        self,
        tasks: List[Task],
        failed_robot_id: str
    ) -> Schedule:
        """Full rescheduling after a robot failure.

        Simulation behavior:
        - Exclude the failed robot.
        - Skip completed tasks.
        - Replan all remaining tasks from a clean schedule.
        """

        target = next(
            (
                robot
                for robot in self.robots
                if robot.robot_id == failed_robot_id
            ),
            None
        )

        if target is None:
            raise ValueError(
                f"Robot not found: {failed_robot_id}"
            )

        target.failed = True

        # Stage A: rebuild the schedule from scratch.
        self.occupancy = ZoneOccupancyTable()

        for robot in self.robots:
            if not robot.failed:
                robot.available_at = 0.0

        schedule = self.schedule_tasks(tasks)

        schedule.conflict_log.append(
            f"[RESCHEDULE] Robot {failed_robot_id} failed. "
            "Full rescheduling completed."
        )

        schedule.decision_log.append(
            "[RESCHEDULE_MODE] FULL"
        )

        return schedule

    
    
    def reschedule_incremental(
        self,
        tasks: List[Task],
        failed_robot_id: str,
        current_time: float
    ) -> Schedule:
        """Incremental rescheduling after a robot failure.

        Preserve unfinished assignments on healthy robots.
        Reassign unfinished tasks belonging to failed robots.
        Simulation only.
        """

        if current_time < 0:
            raise ValueError("current_time cannot be negative")

        target = next(
            (
                robot for robot in self.robots
                if robot.robot_id == failed_robot_id
            ),
            None
        )

        if target is None:
            raise ValueError(
                f"Robot not found: {failed_robot_id}"
            )

        target.failed = True

        task_by_id = {
            task.task_id: task for task in tasks
        }

        old_assignments = list(
            self.current_schedule.assignments
        )

        new_schedule = Schedule()
        preserved_task_ids = set()

        # Preserve unfinished assignments on healthy robots.
        for assignment in old_assignments:
            task = task_by_id.get(assignment.task_id)

            if task is None:
                continue

            if task.status == "completed":
                continue

            # Tasks assigned to the failed robot need reassignment.
            if assignment.robot_id == failed_robot_id:
                if task.status != "completed":
                    task.mark_failed()
                continue

            # Do not preserve assignments that have already ended.
            if assignment.end <= current_time:
                continue

            # Keep the original assignment unchanged.
            new_schedule.assignments.append(assignment)
            preserved_task_ids.add(task.task_id)

            new_schedule.decision_log.append(
                f"[PRESERVED] {task.task_id} -> "
                f"{assignment.robot_id} "
                f"[{assignment.start:.1f}, "
                f"{assignment.end:.1f}]"
            )

        # Rebuild robot availability from preserved assignments.
        for robot in self.robots:
            if robot.failed:
                continue

            preserved_ends = [
                item.end
                for item in new_schedule.assignments
                if item.robot_id == robot.robot_id
            ]

            robot.available_at = max(
                [current_time] + preserved_ends
            )

        # Rebuild shared-zone occupancy.
        self.occupancy = ZoneOccupancyTable()

        for assignment in new_schedule.assignments:
            task = task_by_id[assignment.task_id]

            zone = (
                self.zones.get(task.zone)
                if task.zone else None
            )

            if zone and zone.shared:
                self.occupancy.occupy(
                    task.zone,
                    assignment.start,
                    assignment.end,
                    task.task_id
                )

        # Reassign all unfinished tasks not preserved.
        remaining_tasks = [
            task for task in tasks
            if (
                task.status != "completed"
                and task.task_id not in preserved_task_ids
            )
        ]

        ordered_tasks = sorted(
            remaining_tasks,
            key=lambda task: (
                -task.priority,
                task.release_time,
                task.task_id
            )
        )

        for task in ordered_tasks:
            self.assign_task(task, new_schedule)

        new_schedule.conflict_log.append(
            f"[RESCHEDULE] Robot {failed_robot_id} failed. "
            "Incremental rescheduling completed."
        )

        new_schedule.decision_log.append(
            "[RESCHEDULE_MODE] INCREMENTAL"
        )

        self.current_schedule = new_schedule

        return new_schedule
