import memory_retrieval

from coordinator import TaskCoordinator


def test_memory_context_injection_uses_isolated_history(monkeypatch):
    test_task = (
        "Research how AI can improve quality inspection "
        "in an automotive parts factory."
    )

    historical_result = repr({
        "result": (
            "Proposed AI quality inspection improvements. "
            "Estimated benefits are illustrative. "
            "Not deployed in a real factory."
        ),
        "validation": {
            "valid": True
        }
    })

    historical_missions = [
        (
            101,
            "Research AI quality inspection for automotive parts factory",
            "success",
            historical_result,
            "2026-12-20T10:00:00"
        )
    ]

    retrieval_calls = []

    def fake_get_recent_missions(limit=10):
        retrieval_calls.append(limit)
        return historical_missions[:limit]

    monkeypatch.setattr(
        memory_retrieval,
        "get_recent_missions",
        fake_get_recent_missions
    )

    captured = {}

    def mock_agent(agent_input):
        captured["agent_input"] = agent_input
        return "Memory integration test completed."

    coordinator = TaskCoordinator(
        agents={
            "research": mock_agent
        }
    )

    result = coordinator.execute(test_task)

    assert result["status"] == "success"

    assert "agent_input" in captured

    agent_input = captured["agent_input"]

    assert "HISTORICAL MEMORY:" in agent_input
    assert "Historical Mission ID:\n101" in agent_input
    assert "Research AI quality inspection" in agent_input

    assert "COMMANDER INTELLIGENT DECISION ENGINE" in agent_input
    assert "Mission ID: 101" in agent_input
    assert "cautious_reference_only" in agent_input

    assert len(retrieval_calls) >= 2
    assert all(isinstance(limit, int) for limit in retrieval_calls)
