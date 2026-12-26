from coordinator import TaskCoordinator


def create_test_coordinator(agent):
    coordinator = TaskCoordinator(
        agents={"research": agent}
    )

    # Replace external or unrelated dependencies with deterministic stubs.
    coordinator.retrieve_memory = lambda task: ""
    coordinator.retrieve_decision_context = lambda task: ""
    coordinator.build_agent_input = (
        lambda task, memory_context, decision_context: task
    )
    coordinator.get_gpu_info = lambda: {
        "connected": False,
        "message": "GPU test stub"
    }

    return coordinator


def test_successful_agent_returns_standard_result():
    coordinator = create_test_coordinator(
        lambda task: "Research completed."
    )

    result = coordinator.execute(
        "Research industrial robots.",
        agent_override="research"
    )

    assert result["agent"] == "research"
    assert result["status"] == "success"
    assert result["result"] == "Research completed."
    assert result["error"] is None
    assert result["validation"]["valid"] is True
    assert "gpu" in result


def test_invalid_agent_output_returns_standard_failure():
    coordinator = create_test_coordinator(
        lambda task: {"answer": "Invalid output type"}
    )

    result = coordinator.execute(
        "Research industrial robots.",
        agent_override="research"
    )

    assert result["agent"] == "research"
    assert result["status"] == "failed"
    assert result["result"] == ""
    assert isinstance(result["error"], str)
    assert result["error"].strip()
    assert result["validation"]["valid"] is False
    assert "gpu" in result



def test_whitespace_agent_output_returns_standard_failure():
    coordinator = create_test_coordinator(
        lambda task: "   "
    )

    result = coordinator.execute(
        "Research industrial robots.",
        agent_override="research"
    )

    assert result["agent"] == "research"
    assert result["status"] == "failed"
    assert result["result"] == ""
    assert isinstance(result["error"], str)
    assert result["error"].strip()
    assert result["validation"]["valid"] is False
    assert "gpu" in result

def test_agent_exception_returns_standard_failure():
    def failing_agent(task):
        raise RuntimeError("Test agent failure.")

    coordinator = create_test_coordinator(failing_agent)

    result = coordinator.execute(
        "Research industrial robots.",
        agent_override="research"
    )

    assert result["agent"] == "research"
    assert result["status"] == "failed"
    assert result["result"] == ""
    assert "Test agent failure." in result["error"]
    assert result["validation"]["valid"] is False
    assert "gpu" in result


def test_invalid_agent_override_returns_standard_failure():
    coordinator = create_test_coordinator(
        lambda task: "This agent should not execute."
    )

    result = coordinator.execute(
        "Research industrial robots.",
        agent_override="invalid_agent"
    )

    assert result["agent"] == "none"
    assert result["status"] == "failed"
    assert result["result"] == ""
    assert isinstance(result["error"], str)
    assert result["error"].strip()
    assert result["validation"]["valid"] is False
    assert "gpu" in result


def test_agent_exception_with_empty_message_returns_standard_failure():
    def failing_agent(task):
        raise RuntimeError()

    coordinator = create_test_coordinator(failing_agent)

    result = coordinator.execute(
        "Research industrial robots.",
        agent_override="research"
    )

    assert result["agent"] == "research"
    assert result["status"] == "failed"
    assert result["result"] == ""
    assert isinstance(result["error"], str)
    assert result["error"].strip()
    assert result["validation"]["valid"] is False
    assert "gpu" in result
