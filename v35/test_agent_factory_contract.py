import json
from types import SimpleNamespace

import pytest

import agents
import hybrid_agents


@pytest.fixture(autouse=True)
def reset_deepseek_client():
    agents._client = None
    yield
    agents._client = None


def test_create_agents_does_not_require_api_key(monkeypatch):

    monkeypatch.setattr(
        agents,
        "load_dotenv",
        lambda *args, **kwargs: None
    )

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    def unexpected_openai_call(**kwargs):
        raise AssertionError(
            "OpenAI client must not initialize during agent creation."
        )

    monkeypatch.setattr(
        agents,
        "OpenAI",
        unexpected_openai_call
    )

    registered = agents.create_agents()

    assert set(registered) == {
        "research",
        "coding",
        "report",
        "general"
    }

    assert agents._client is None

    with pytest.raises(ValueError, match="DEEPSEEK_API_KEY"):
        registered["research"]("test task")


def test_deepseek_client_initializes_only_when_agent_runs(monkeypatch):

    monkeypatch.setattr(
        agents,
        "load_dotenv",
        lambda *args, **kwargs: None
    )

    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-api-key")

    calls = []

    fake_response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Mock DeepSeek response"
                )
            )
        ]
    )

    class FakeCompletions:

        def create(self, **kwargs):
            calls.append(kwargs)
            return fake_response

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=FakeCompletions()
        )
    )

    def fake_openai(**kwargs):
        calls.append({"client_config": kwargs})
        return fake_client

    monkeypatch.setattr(
        agents,
        "OpenAI",
        fake_openai
    )

    registered = agents.create_agents()

    assert agents._client is None
    assert calls == []

    result = registered["research"]("test task")

    assert result == "Mock DeepSeek response"
    assert agents._client is fake_client
    assert len(calls) == 2
    assert calls[0]["client_config"]["api_key"] == "test-api-key"
    assert calls[1]["model"] == agents.MODEL


def test_hybrid_factory_does_not_initialize_deepseek(monkeypatch):

    monkeypatch.setattr(
        agents,
        "load_dotenv",
        lambda *args, **kwargs: None
    )

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)

    def unexpected_openai_call(**kwargs):
        raise AssertionError(
            "Hybrid factory must not initialize DeepSeek."
        )

    monkeypatch.setattr(
        agents,
        "OpenAI",
        unexpected_openai_call
    )

    class FakeLocalEngine:

        def generate(self, task):
            return {"answer": "local result"}

    monkeypatch.setattr(
        hybrid_agents,
        "LocalAIEngine",
        FakeLocalEngine
    )

    registered = hybrid_agents.create_hybrid_agents()

    assert set(registered) == {
        "research",
        "coding",
        "report",
        "general"
    }

    assert agents._client is None


def test_hybrid_general_returns_valid_json(monkeypatch):

    class FakeLocalEngine:

        def generate(self, task):
            return {
                "answer": "测试成功",
                "status": "success",
                "count": 3
            }

    monkeypatch.setattr(
        hybrid_agents,
        "LocalAIEngine",
        FakeLocalEngine
    )

    registered = hybrid_agents.create_hybrid_agents()

    result = registered["general"]("test task")

    assert isinstance(result, str)

    parsed = json.loads(result)

    assert parsed == {
        "answer": "测试成功",
        "status": "success",
        "count": 3
    }


def test_hybrid_general_rejects_non_dictionary_output(monkeypatch):

    class FakeLocalEngine:

        def generate(self, task):
            return "not a dictionary"

    monkeypatch.setattr(
        hybrid_agents,
        "LocalAIEngine",
        FakeLocalEngine
    )

    registered = hybrid_agents.create_hybrid_agents()

    with pytest.raises(
        TypeError,
        match="must return a dictionary"
    ):
        registered["general"]("test task")
