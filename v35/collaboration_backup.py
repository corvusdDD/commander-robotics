from agents import create_agents
from validator import validate_agent_result
from memory import initialize_database, save_mission


def run_collaboration(task):

    agents = create_agents()

    workflow = [
        ("research", "Research Agent"),
        ("coding", "Coding Agent"),
        ("report", "Report Agent")
    ]

    previous_results = []

    for agent_key, agent_name in workflow:

        print("\n================================")
        print("Running:", agent_name)
        print("================================")

        context = "\n\n".join(previous_results)

        agent_task = f"""
Original mission:
{task}

Previous agent results:
{context}

Your role:
{agent_key}

Complete your part of the mission.
Use previous results when available.
Be specific and practical.
"""

        try:
            result = agents[agent_key](agent_task)

            agent_result = {
                "agent": agent_key,
                "status": "success",
                "result": result
            }

            validation = validate_agent_result(agent_result)

            print("Validation:", validation)

            if not validation["valid"]:
                return {
                    "success": False,
                    "failed_agent": agent_key,
                    "reason": validation["reason"]
                }

            previous_results.append(
                f"{agent_name} result:\n{result}"
            )

            print("\nAgent completed successfully.")

        except Exception as error:

            return {
                "success": False,
                "failed_agent": agent_key,
                "reason": str(error)
            }

    final_result = "\n\n".join(previous_results)

    mission_id = save_mission(
        task,
        "success",
        final_result
    )

    return {
        "success": True,
        "mission_id": mission_id,
        "agents_used": [
            item[0] for item in workflow
        ],
        "final_result": final_result
    }


if __name__ == "__main__":

    initialize_database()

    print("================================")
    print("COMMANDER ROBOTICS V3.1")
    print("MULTI-AGENT COLLABORATION")
    print("================================")

    task = input("\nEnter your mission: ").strip()

    if not task:
        print("Mission cannot be empty.")

    else:

        result = run_collaboration(task)

        print("\n================================")
        print("COLLABORATION SUMMARY")
        print("================================")

        print("Success:", result["success"])

        if result["success"]:
            print("Mission ID:", result["mission_id"])
            print("Agents:", result["agents_used"])
            print("\nFinal result:")
            print(result["final_result"])

        else:
            print("Failed Agent:", result["failed_agent"])
