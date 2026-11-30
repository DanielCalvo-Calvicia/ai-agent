"""T-10.12: the environment variables of the process, read each time."""
from engine.infrastructure.outbound.config.environment_settings import EnvironmentSettings


def test_a_variable_is_read_and_a_missing_one_is_none(monkeypatch):
    monkeypatch.setenv("AI_AGENT_TEST_SETTING", "value")
    monkeypatch.delenv("AI_AGENT_TEST_MISSING", raising=False)
    settings = EnvironmentSettings()
    assert settings.get("AI_AGENT_TEST_SETTING") == "value" and settings.get("AI_AGENT_TEST_MISSING") is None


def test_it_is_read_every_time_so_a_change_while_the_service_runs_is_seen(monkeypatch):
    settings = EnvironmentSettings()
    monkeypatch.setenv("AI_AGENT_TEST_SETTING", "one")
    assert settings.get("AI_AGENT_TEST_SETTING") == "one"
    monkeypatch.setenv("AI_AGENT_TEST_SETTING", "two")
    assert settings.get("AI_AGENT_TEST_SETTING") == "two"
