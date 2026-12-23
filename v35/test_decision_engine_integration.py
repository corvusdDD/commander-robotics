
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent

sys.path.insert(0, str(CURRENT_DIR))
sys.path.insert(0, str(PROJECT_ROOT))

from coordinator import TaskCoordinator


received_inputs = {}


def make_mock_agent(agent_name):

    def mock_agent(agent_input):

        received_inputs[agent_name] = agent_input

        has_decision_context = (
            "INTELLIGENT DECISION ENGINE ASSESSMENT"
            in agent_input
        )

        return (
            f"{agent_name} test completed. "
            f"Decision context received: {has_decision_context}"
        )

    return mock_agent


def run_test():

    print("=" * 60)
    print("COMMANDER DECISION ENGINE MULTI-AGENT TEST")
    print("=" * 60)

    agents = {
        "research": make_mock_agent("research"),
        "coding": make_mock_agent("coding"),
        "report": make_mock_agent("report"),
        "general": make_mock_agent("general")
    }

    coordinator = TaskCoordinator(agents=agents)

    test_cases = [
        (
            "research",
            "Research industrial robotics"
        ),
        (
            "coding",
            "Write Python code to implement task scheduling"
        ),
        (
            "report",
            "Generate an industrial report"
        ),
        (
            "general",
            "Explain artificial intelligence"
        )
    ]

    passed = 0

    for expected_agent, task in test_cases:

        print()
        print("-" * 50)
        print("Testing:", expected_agent)

        result = coordinator.execute(task)

        actual_agent = result.get("agent")
        status = result.get("status")

        agent_input = received_inputs.get(expected_agent, "")

        context_received = (
            "INTELLIGENT DECISION ENGINE ASSESSMENT"
            in agent_input
        )

        success = (
            actual_agent == expected_agent
            and status == "success"
            and context_received
        )

        print("Expected Agent:", expected_agent)
        print("Actual Agent:", actual_agent)
        print("Execution Status:", status)
        print("Decision Context Received:", context_received)

        if success:
            print("RESULT: PASS")
            passed += 1
        else:
            print("RESULT: FAIL")
            print("Validation:", result.get("validation"))

    print()
    print("=" * 60)
    print("MULTI-AGENT INTEGRATION SUMMARY")
    print("=" * 60)
    print("Passed:", passed, "/", len(test_cases))

    if passed == len(test_cases):
        print("ALL MULTI-AGENT TESTS PASSED")
    else:
        print("SOME TESTS FAILED")


if __name__ == "__main__":
    run_test()
