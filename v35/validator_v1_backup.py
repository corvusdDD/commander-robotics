# =====================================
# COMMANDER ROBOTICS
# RESULT VALIDATOR V1.0
# =====================================

REQUIRED_FIELDS = [
    "agent",
    "status",
    "result"
]


def validate_agent_result(agent_result):

    # Check basic structure
    if not isinstance(agent_result, dict):
        return {
            "valid": False,
            "reason": "Result must be a dictionary."
        }

    # Check required fields
    for field in REQUIRED_FIELDS:

        if field not in agent_result:
            return {
                "valid": False,
                "reason": f"Missing field: {field}"
            }

    # Check agent name
    if not isinstance(agent_result["agent"], str):
        return {
            "valid": False,
            "reason": "Invalid agent name."
        }

    # Check status
    if agent_result["status"] != "success":
        return {
            "valid": False,
            "reason": "Agent execution was not successful."
        }

    # Check result content
    result = agent_result["result"]

    if not isinstance(result, str) or not result.strip():
        return {
            "valid": False,
            "reason": "Agent returned empty content."
        }

    # Passed all checks
    return {
        "valid": True,
        "reason": "Result passed validation."
    }


# =====================================
# TEST
# =====================================

if __name__ == "__main__":

    test_result = {
        "agent": "planning",
        "status": "success",
        "result": "Industrial robot task plan completed."
    }

    validation = validate_agent_result(test_result)

    print("================================")
    print("COMMANDER RESULT VALIDATOR")
    print("================================")

    print("\nValidation result:")

    print(validation)

    if validation["valid"]:
        print("\nVALIDATION PASSED")
    else:
        print("\nVALIDATION FAILED")