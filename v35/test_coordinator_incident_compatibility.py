import pytest

import coordinator as coordinator_module
from coordinator import TaskCoordinator


def create_coordinator():
    return TaskCoordinator(agents={})


def test_incident_pipeline_success_preserves_legacy_result(monkeypatch):
    expected_data = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    pipeline_result = {
        "agent": "incident",
        "status": "success",
        "result": "Incident report",
        "data": expected_data,
        "validation": {"valid": True},
        "incident": {
            "status": "ABNORMAL_HIGH",
            "requires_human_review": True
        },
        "report": {
            "incident_status": "ABNORMAL_HIGH"
        }
    }

    def fake_pipeline(data):
        assert data == expected_data
        return pipeline_result.copy()

    monkeypatch.setattr(
        coordinator_module,
        "run_incident_pipeline",
        fake_pipeline
    )

    commander = create_coordinator()
    commander.get_gpu_info = lambda: {"connected": False}

    result = commander.execute(
        "Analyze industrial temperature incident.",
        incident_data=expected_data
    )

    assert result["agent"] == "incident"
    assert result["status"] == "success"
    assert result["result"] == "Incident report"
    assert result["incident"]["status"] == "ABNORMAL_HIGH"
    assert result["report"]["incident_status"] == "ABNORMAL_HIGH"
    assert result["validation"]["valid"] is True
    assert result["gpu"] == {"connected": False}

    # Incident results intentionally retain their legacy contract.
    assert "error" not in result


def test_incident_without_trusted_data_is_rejected():
    commander = create_coordinator()
    commander.get_gpu_info = lambda: {"connected": False}

    result = commander.execute(
        "Analyze industrial temperature incident."
    )

    assert result["agent"] == "incident"
    assert result["status"] == "failed"
    assert result["result"] == ""
    assert result["validation"]["valid"] is False
    assert "Trusted incident data is required." in (
        result["validation"]["errors"]
    )


def test_incident_pipeline_exception_returns_legacy_failure(monkeypatch):
    expected_data = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    def failing_pipeline(data):
        raise RuntimeError("Simulated incident pipeline failure.")

    monkeypatch.setattr(
        coordinator_module,
        "run_incident_pipeline",
        failing_pipeline
    )

    commander = create_coordinator()
    commander.get_gpu_info = lambda: {"connected": False}

    result = commander.execute(
        "Analyze industrial temperature incident.",
        incident_data=expected_data
    )

    assert result["agent"] == "incident"
    assert result["status"] == "failed"
    assert result["result"] == ""
    assert result["validation"]["valid"] is False
    assert result["validation"]["errors"] == [
        "Simulated incident pipeline failure."
    ]


def test_incident_pipeline_failure_result_is_preserved(monkeypatch):
    expected_data = {
        "area": "Zone 3",
        "temperature_c": 85,
        "normal_min_c": 20,
        "normal_max_c": 60
    }

    pipeline_result = {
        "agent": "incident",
        "status": "failed",
        "result": "AI data failed validation.",
        "data": {"temperature_c": 90},
        "validation": {
            "valid": False,
            "errors": ["Temperature mismatch."]
        }
    }

    def fake_pipeline(data):
        return pipeline_result.copy()

    monkeypatch.setattr(
        coordinator_module,
        "run_incident_pipeline",
        fake_pipeline
    )

    commander = create_coordinator()
    commander.get_gpu_info = lambda: {"connected": False}

    result = commander.execute(
        "Analyze industrial temperature incident.",
        incident_data=expected_data
    )

    assert result["agent"] == "incident"
    assert result["status"] == "failed"
    assert result["result"] == "AI data failed validation."
    assert result["validation"]["valid"] is False
    assert result["validation"]["errors"] == [
        "Temperature mismatch."
    ]
    assert "error" not in result
