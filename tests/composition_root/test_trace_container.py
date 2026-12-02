"""T-13.3 (ADR-023): with the traces switch off nothing is built (no store, no lock); with it on the container gives the redacting trace and the reader, and the secrets of the
environment never reach the store."""
import pytest

from composition_root.containers.session_runtime.trace_container import trace_container
from composition_root.dependencies.session_runtime import trace_dependencies
from composition_root.dependencies.session_runtime.trace_dependencies import secret_values_of
from composition_root.startup.internal_switches import InternalSwitches
from engine.application.services.settings.agent_settings import AgentSettings
from tests.composition_root.helpers import adapters, app_of
from tests.support.fakes import FakeSettings

TOKEN = "an-admin-token-for-the-tests"
TRACES = "AI_AGENT_INTERNAL_TRACES"


def _switches(values, token=TOKEN):
    return InternalSwitches.from_settings(
        AgentSettings(FakeSettings(values)),
        token,
    )


def test_with_the_traces_off_nothing_is_built():
    platform = adapters().platform
    assert trace_container(
        platform,
        _switches({}),
        TOKEN,
        {},
    ) is None
    assert trace_container(
        platform,
        _switches({TRACES: "1"}, token=""),
        "",
        {},
    ) is None      # on, but with no token: not enabled


def test_with_the_traces_off_no_store_is_ever_created(monkeypatch):
    def refuse(*arguments, **keywords):
        raise AssertionError("a trace store was created with the traces switch off")

    monkeypatch.setattr(trace_dependencies, "MemoryTraceStore", refuse)
    app_of(adapters())
    with pytest.raises(AssertionError):
        app_of(adapters(settings={
            TRACES: "1",
            "AI_AGENT_ADMIN_TOKEN": TOKEN,
        }))


def test_with_the_traces_on_the_container_writes_redacted_events_and_the_reader_reads_them():
    platform = adapters(settings={"AI_AGENT_TRACE_MAX_MESSAGES": "2"}).platform
    container = trace_container(
        platform,
        _switches({TRACES: "1"}),
        TOKEN,
        {
            "GOOGLE_API_KEY": "a-provider-key-value",
            "DYNAMICS_MCP_URL": "https://mcp.internal.test/mcp",
            "HTTP_ADDR": ":7998",
        },
    )
    assert container is not None
    message = container.trace.begin("m-1", "s-1", "special")
    message.emit(
        "tool_call_ended",
        "project_manager/1/tool/1",
        {
            "arguments": f"call https://mcp.internal.test/mcp with {TOKEN} and a-provider-key-value",
            "total_tokens": 7,
        },
    )
    answer = container.reader.read_events("m-1", 0)
    text = repr(answer.events[0].data)
    assert "mcp.internal.test" not in text and TOKEN not in text and "a-provider-key-value" not in text
    assert answer.events[0].data["total_tokens"] == 7
    container.trace.begin("m-2", "s-1", "special")
    container.trace.begin("m-3", "s-1", "special")
    assert [summary.trace_id for summary in container.reader.list_traces(None).traces] == [
        "m-3",
        "m-2",
    ]     # the bound of the settings: two messages


def test_the_secret_values_are_the_token_and_the_variables_named_like_a_key_or_an_address():
    values = secret_values_of(
        {
            "OPENAI_API_KEY": "sk-openai-0000",
            "LANGFUSE_SECRET_KEY": "sk-lf-1111",
            "DYNAMICS_MCP_URL": "https://mcp.internal.test/mcp",
            "AI_AGENT_ADMIN_TOKEN": "env-admin-token",
            "HTTP_ADDR": ":7998",
            "APP_ENV": "development",
            "SHORT_KEY": "abc",
        },
        "another-token",
    )
    assert set(values) == {
        "sk-openai-0000",
        "sk-lf-1111",
        "https://mcp.internal.test/mcp",
        "env-admin-token",
        "another-token",
    }
    assert secret_values_of({}, "") == () and secret_values_of({}, "abc") == ()
