
"""Commander Robotics 多机器人协作调度演示。"""

from .models import Schedule
from .scheduler import AuctionScheduler
from .scenarios import scenario_basic, scenario_human_presence


def run_scenario(name, scenario_factory):
    print("\n" + "=" * 60)
    print(f"SCENARIO: {name}")
    print("=" * 60)

    robots, zones, tasks, safety = scenario_factory()

    scheduler = AuctionScheduler(
        robots=robots,
        zones=zones,
        safety=safety
    )

    schedule = scheduler.schedule_tasks(tasks)

    print("\n--- TASK ASSIGNMENTS ---")

    for assignment in schedule.assignments:
        print(
            f"Task {assignment.task_id} | "
            f"Robot {assignment.robot_id} | "
            f"Start: {assignment.start:.1f}s | "
            f"End: {assignment.end:.1f}s"
        )
        print(f"  Reason: {assignment.reason}")

    print("\n--- DECISION LOG ---")

    for item in schedule.decision_log:
        print(item)

    print("\n--- CONFLICT LOG ---")

    if schedule.conflict_log:
        for item in schedule.conflict_log:
            print(item)
    else:
        print("No scheduling conflicts recorded.")

    print("\n--- SUMMARY ---")
    print(f"Total tasks: {len(tasks)}")
    print(f"Assigned tasks: {len(schedule.assignments)}")
    print(f"Unassigned tasks: {len(tasks) - len(schedule.assignments)}")

    return robots, zones, tasks, safety, schedule


def main():
    run_scenario("BASIC", scenario_basic)
    run_scenario("HUMAN PRESENCE", scenario_human_presence)

    print("\n" + "=" * 60)
    print("COMMANDER ROBOTICS SIMULATION FINISHED")
    print("=" * 60)
    print("Note: This is a software simulation, not a physical robot test.")


if __name__ == "__main__":
    main()
