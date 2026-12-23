
# =====================================
# COMMANDER ROBOTICS
# RESULT VALIDATOR V2.0
# =====================================

REQUIRED_FIELDS = [
    "agent",
    "status",
    "result"
]


def validate_agent_result(agent_result):

    # Layer 1: Structure validation
    if not isinstance(agent_result, dict):
        return {
            "valid": False,
            "reason": "Result must be a dictionary."
        }

    for field in REQUIRED_FIELDS:
        if field not in agent_result:
            return {
                "valid": False,
                "reason": f"Missing field: {field}"
            }

    # Layer 2: Agent validation
    if (
        not isinstance(agent_result["agent"], str)
        or not agent_result["agent"].strip()
    ):
        return {
            "valid": False,
            "reason": "Invalid agent name."
        }

    if agent_result["status"] != "success":
        return {
            "valid": False,
            "reason": "Agent execution was not successful."
        }

    # Layer 3: Content validation
    result = agent_result["result"]

    if not isinstance(result, str) or not result.strip():
        return {
            "valid": False,
            "reason": "Agent returned empty content."
        }

    return {
        "valid": True,
        "reason": "Result passed validation."
    }


# =====================================
# INDUSTRIAL INCIDENT DATA VALIDATOR
# =====================================

def validate_incident_data(data, expected=None):

    errors = []

    if not isinstance(data, dict):
        return {
            "valid": False,
            "errors": ["Input must be a dictionary."]
        }

    required_fields = [
        "area",
        "temperature_c",
        "normal_min_c",
        "normal_max_c"
    ]

    for field in required_fields:
        if field not in data:
            errors.append(f"Missing field: {field}")

    if errors:
        return {
            "valid": False,
            "errors": errors
        }

    # Validate temperature values
    numeric_fields = [
        "temperature_c",
        "normal_min_c",
        "normal_max_c"
    ]

    for field in numeric_fields:
        value = data[field]

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
        ):
            errors.append(f"{field} must be numeric.")

    # Validate temperature range
    if not errors:
        if data["normal_min_c"] >= data["normal_max_c"]:
            errors.append("Invalid normal temperature range.")

    # Validate area against trusted input
    if expected is not None:

        expected_area = expected.get("area")

        if data["area"] != expected_area:
            errors.append("Area does not match trusted input.")

        for field in numeric_fields:
            if field in expected and data[field] != expected[field]:
                errors.append(
                    f"{field} does not match trusted input."
                )

    # Human approval must be explicitly required
    if data.get("requires_human_approval") is not True:
        errors.append("Human approval must be required.")

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


# =====================================
# TEST
# =====================================

if __name__ == "__main__":

    print("================================")
    print("COMMANDER VALIDATOR V2.0")
    print("================================")

    # Test 1: Legacy compatibility
    test_result = {
        "agent": "planning",
        "status": "success",
        "result": "Industrial robot task plan completed."
    }

    validation = validate_agent_result(test_result)

    print("\nTEST 1: Legacy Validator")
    print(validation)

    # Test 2: Valid incident data
    incident = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60,
        "requires_human_approval": True
    }

    expected = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    incident_validation = validate_incident_data(
        incident,
        expected
    )

    print("\nTEST 2: Incident Data Validation")
    print(incident_validation)

    # Test 3: Reject incorrect area
    incorrect_incident = incident.copy()
    incorrect_incident["area"] = "Factory Floor"

    safety_test = validate_incident_data(
        incorrect_incident,
        expected
    )

    print("\nTEST 3: Incorrect Area Rejection")
    print(safety_test)

    print("\n================================")
    print("VALIDATOR V2.0 TEST COMPLETED")
    print("================================")
