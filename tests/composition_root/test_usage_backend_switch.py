"""The switch `AI_AGENT_LANGFUSE_BACKEND`: the simple reporter by default, the one of the telemetry library when it says `telemetry`."""
import pytest

from composition_root.dependencies.engine.usage_dependencies import new_usage_reporter
from engine.infrastructure.outbound.usage.langfuse import LangfuseUsageReporter
from tests.support.fakes import FakeSettings

KEYS = {
    "LANGFUSE_PUBLIC_KEY": "pk-test",
    "LANGFUSE_SECRET_KEY": "sk-test",
    "LANGFUSE_HOST": "https://langfuse.example",
}


def _settings(**changes):
    values = dict(KEYS)
    values.update(changes)
    return FakeSettings(values)


def test_with_no_backend_set_the_simple_reporter_is_used():
    reporter = new_usage_reporter(_settings())
    assert isinstance(reporter, LangfuseUsageReporter)


def test_an_unknown_backend_name_is_the_simple_reporter():
    reporter = new_usage_reporter(_settings(AI_AGENT_LANGFUSE_BACKEND="other"))
    assert isinstance(reporter, LangfuseUsageReporter)


def test_the_telemetry_backend_builds_the_reporter_of_the_library():
    pytest.importorskip("telemetry")
    from engine.infrastructure.outbound.usage.telemetry_langfuse import TelemetryUsageReporter

    reporter = new_usage_reporter(_settings(AI_AGENT_LANGFUSE_BACKEND=" Telemetry "))
    assert isinstance(reporter, TelemetryUsageReporter)
    reporter.close()


def test_the_telemetry_backend_without_keys_gives_no_reporter():
    settings = FakeSettings({"AI_AGENT_LANGFUSE_BACKEND": "telemetry"})
    assert new_usage_reporter(settings) is None


def test_the_telemetry_backend_with_a_host_the_library_refuses_gives_no_reporter():
    pytest.importorskip("telemetry")
    reporter = new_usage_reporter(
        _settings(AI_AGENT_LANGFUSE_BACKEND="telemetry", LANGFUSE_HOST="http://plain.example"),
    )
    assert reporter is None
