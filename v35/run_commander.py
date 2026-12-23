from agents import create_agents
from coordinator import TaskCoordinator
from memory import initialize_database, save_mission


def main():

    print("================================")
    print("COMMANDER ROBOTICS V3.0")
    print("AI PHYSICAL OPERATIONS PLATFORM")
    print("================================")

    initialize_database()

    agents = create_agents()

    commander = TaskCoordinator(agents)

    task = input("\nEnter your mission: ").strip()

    if not task:
        print("Mission cannot be empty.")
        return

    print("\nCommander is assigning agents...")

    result = commander.execute(task)

    print("\nExecution result:")
    print(result)

    validation = result.get("validation", {})
    success = validation.get("valid", False)

    status = "success" if success else "failed"

    mission_id = save_mission(
        task,
        status,
        str(result)
    )

    print("\nMission ID:", mission_id)
    print("Mission status:", status)

    print("\n================================")
    print("COMMANDER MISSION COMPLETED")
    print("================================")


if __name__ == "__main__":
    main()
