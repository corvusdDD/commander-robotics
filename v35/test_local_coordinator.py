
import json

from local_engine import LocalAIEngine
from coordinator import TaskCoordinator


def main():

    print("================================")
    print("COMMANDER LOCAL COORDINATOR TEST")
    print("================================")

    engine = LocalAIEngine()

    def local_research_agent(task):

        result = engine.generate(task)

        return json.dumps(
            result,
            ensure_ascii=False
        )

    agents = {
        "research": local_research_agent,
        "general": local_research_agent
    }

    commander = TaskCoordinator(agents)

    task = """
    Analyze this industrial data:
    Area: Zone 3
    Temperature: 85 Celsius
    Normal range: 20 to 60 Celsius.

    Return a concise factual analysis.
    Do not claim any physical action has been executed.
    """

    print("\nSubmitting task to Coordinator...")

    result = commander.execute(task)

    print("\nCOORDINATOR RESULT:")
    print(result)

    if (
        result.get("status") == "success"
        and result.get("validation", {}).get("valid")
    ):
        print("\nLOCAL COORDINATOR TEST PASSED")
    else:
        print("\nLOCAL COORDINATOR TEST FAILED")


if __name__ == "__main__":
    main()
