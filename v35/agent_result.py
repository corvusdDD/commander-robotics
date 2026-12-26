"""
Commander Robotics V4
Unified Agent Result Contract.

This module defines the data contract for AI agent execution results.
It does not validate semantic correctness or industrial safety.
"""


def validate_agent_result_contract(agent_result):
    """Validate the structure of an AgentResult dictionary."""

    if not isinstance(agent_result, dict):
        return {
            "valid": False,
            "reason": "AgentResult must be a dictionary."
        }

    required_fields = (
        "agent",
        "status",
        "result",
        "error"
    )

    for field in required_fields:
        if field not in agent_result:
            return {
                "valid": False,
                "reason": f"Missing field: {field}"
            }

    agent = agent_result["agent"]
    status = agent_result["status"]
    result = agent_result["result"]
    error = agent_result["error"]

    if not isinstance(agent, str) or not agent.strip():
        return {
            "valid": False,
            "reason": "Agent name must be a non-empty string."
        }

    if not isinstance(status, str):
        return {
            "valid": False,
            "reason": "Status must be a string."
        }

    if status not in ("success", "failed"):
        return {
            "valid": False,
            "reason": "Status must be 'success' or 'failed'."
        }

    if not isinstance(result, str):
        return {
            "valid": False,
            "reason": "Result must be a string."
        }

    if status == "success":
        if not result.strip():
            return {
                "valid": False,
                "reason": "Successful AgentResult must contain output."
            }

        if error is not None:
            return {
                "valid": False,
                "reason": "Successful AgentResult cannot contain an error."
            }

    if status == "failed":
        if result.strip():
            return {
                "valid": False,
                "reason": "Failed AgentResult must have an empty result."
            }

        if not isinstance(error, str) or not error.strip():
            return {
                "valid": False,
                "reason": "Failed AgentResult must contain an error message."
            }

    return {
        "valid": True,
        "reason": "AgentResult contract passed."
    }


def create_agent_result(agent, status, result="", error=None):
    """Create and validate a standard AgentResult dictionary."""

    agent_result = {
        "agent": agent,
        "status": status,
        "result": result,
        "error": error
    }

    validation = validate_agent_result_contract(agent_result)

    if not validation["valid"]:
        raise ValueError(validation["reason"])

    return agent_result
