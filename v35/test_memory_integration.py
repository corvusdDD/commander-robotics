
from coordinator import TaskCoordinator


# ==========================================
# MOCK AGENT
# ==========================================

captured_input = ""


def mock_agent(agent_input):

    global captured_input

    captured_input = agent_input

    print("\n[Mock Agent] Received task successfully.")

    return "Memory integration test completed."


# ==========================================
# TEST TASK
# ==========================================

# This task matches a historical mission
# previously stored in Commander Memory.

test_task = (
    "Research how AI can improve quality inspection "
    "in an automotive parts factory. "
    "Then propose a practical Python implementation "
    "and produce a final report."
)


# ==========================================
# INITIALIZE COORDINATOR
# ==========================================

coordinator = TaskCoordinator(
    agents={
        "report": mock_agent
    }
)


# ==========================================
# EXECUTE TEST
# ==========================================

print("===================================")
print("COMMANDER MEMORY INTEGRATION TEST")
print("===================================")

result = coordinator.execute(test_task)


# ==========================================
# VERIFY MEMORY INJECTION
# ==========================================

print("\n========== TEST RESULTS ==========")

memory_received = (
    "HISTORICAL MEMORY:" in captured_input
)

historical_mission_found = (
    "Historical Mission ID:" in captured_input
)

print("Agent received historical memory:", memory_received)

print("Historical mission details found:", historical_mission_found)

print("Coordinator execution status:", result["status"])

if memory_received and historical_mission_found:

    print("\nPASS: Memory injection successful.")

else:

    print("\nFAIL: Memory injection needs investigation.")

print("\n===================================")
