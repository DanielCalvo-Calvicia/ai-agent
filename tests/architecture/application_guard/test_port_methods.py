"""T-10.3: the shape of the ports (the contract the adapters implement): the methods, and that no port can be built without them."""
import importlib
import inspect

import pytest

PORTS = {
    "session_runtime.application.ports.inbound.session_port": (
        "SessionInboundPort",
        {"start_session", "end_session", "message_received", "is_available"},
    ),
    "engine.application.ports.inbound.tool_activity_port": (
        "ToolActivityPort",
        {"report_call", "report_final_failure", "remaining_wait_seconds", "spend_wait_seconds"},
    ),
    "engine.application.ports.outbound.llm_port": ("LLMOutboundPort", {"ask", "is_available"}),
    "engine.application.ports.outbound.mcp_tools_port": (
        "McpToolsPort",
        {"list_tools", "call_tool"},
    ),
    "engine.application.ports.outbound.usage_reporter_port": (
        "UsageReporterPort",
        {"report", "report_tool_call", "report_message_end", "close"},
    ),
    "engine.application.ports.outbound.config_source_port": (
        "ConfigSourcePort",
        {
            "load_profiles",
            "load_flows",
            "load_step_defs",
            "load_model_sets",
            "load_mcp_servers",
            "load_state_fields",
            "fingerprint",
            "read_definition",
            "list_definitions",
            "write_definition",
            "remove_definition",
            "load_prompt",
        },
    ),
    "engine.application.ports.outbound.resource_port": ("ResourcePort", {"read_text", "read_json"}),
    "engine.application.ports.outbound.settings_port": ("SettingsPort", {"get"}),
    "engine.application.ports.outbound.clock_port": (
        "ClockPort",
        {"now", "monotonic", "time_ns", "sleep"},
    ),
    "engine.application.ports.outbound.ids_port": (
        "IdsPort",
        {"new_session_id", "new_pause_id", "new_trace_id", "new_request_id"},
    ),
    "engine.application.ports.outbound.random_port": ("RandomPort", {"generator"}),
}


@pytest.mark.parametrize(
    "module, expected",
    list(PORTS.items()),
)
def test_a_port_has_exactly_its_abstract_methods(module, expected):
    name, methods = expected
    port = getattr(
        importlib.import_module(module),
        name,
    )
    assert set(port.__abstractmethods__) == methods
    with pytest.raises(TypeError):
        port()


def test_the_llm_port_takes_the_tools_of_the_call_and_the_tools_port_returns_a_typed_answer():
    from engine.application.ports.outbound.llm_port import LLMOutboundPort
    from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
    assert list(inspect.signature(LLMOutboundPort.ask).parameters) == ["self", "request", "tools"]
    assert inspect.signature(LLMOutboundPort.ask).parameters["tools"].default is None
    assert inspect.signature(McpToolsPort.call_tool).return_annotation.__name__ == "ToolAnswer"


def test_a_subclass_that_forgets_a_method_cannot_be_built():
    from engine.application.ports.outbound.settings_port import SettingsPort

    class Half(SettingsPort):
        pass

    with pytest.raises(TypeError):
        Half()
