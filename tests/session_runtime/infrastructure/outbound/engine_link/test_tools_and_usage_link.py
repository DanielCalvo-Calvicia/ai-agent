"""T-12.17: the runtime reaches the tools and the usage reporter through its own ports, answered by the engine's doors."""
from composition_root.dependencies.engine.session_runtime_link_dependencies import new_tools_adapter, new_usage_adapter
from engine.domain.base_objects.llm._shared.value_objects.call_details import CallDetails
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.mcp.value_objects.tool_answer import ToolAnswer
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord
from engine.domain.base_objects.mcp.value_objects.tool_outcome import ToolOutcome
from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.ports.outbound.usage_port import UsagePort
from session_runtime.infrastructure.outbound.engine_link.tools_adapter import ToolsLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.usage_adapter import UsageLinkAdapter
from tests.application.fakes import FakeMcpTools, RecordingUsageReporter


def _tools(fake):
    return ToolsLinkAdapter(new_tools_adapter(fake))


def test_the_tools_port_lists_the_tools_a_server_offers_as_the_shared_kernel_holds_them():
    definition = ToolDefinition.of(
        "customer_card",
        "the card",
        {"type": "object", "properties": {"customer": {"type": "string"}}},
        read_only=True,
    )
    port = _tools(FakeMcpTools({"dynamics": [definition]}))
    assert isinstance(port, ToolsPort)
    assert port.list_tools("dynamics") == [definition] and port.list_tools("nobody") == []


def test_the_scope_of_a_call_reaches_the_engine_whole():
    scope = ToolScope.of(
        {"servers": ["dynamics"]},
        {"tools": ["customer_card", "dynamics.order_status"]},
    )
    fake = FakeMcpTools(answers={"customer_card": ToolAnswer.success("the card")})
    answer = _tools(fake).call_tool(
        "customer_card",
        {"customer": "C1"},
        scope,
    )
    name, arguments, received = fake.calls[0]
    assert answer == ToolAnswer.success("the card") and name == "customer_card" and arguments == {"customer": "C1"}
    assert received == scope and received.allows(
        "dynamics",
        "customer_card",
    ) and not received.allows(
        "other",
        "x",
    )


def test_a_call_with_no_scope_has_no_limit_and_an_error_answer_stays_an_error():
    fake = FakeMcpTools(answers={"t": ToolAnswer.failure("error (not_found): nothing")})
    answer = _tools(fake).call_tool("t", {})
    assert answer.is_error is True and answer.text == "error (not_found): nothing" and fake.calls[0][2].unlimited


def test_a_scope_that_allows_no_tool_still_allows_none_after_the_trip():
    scope = ToolScope.of({"servers": []})
    fake = FakeMcpTools(answers={"t": ToolAnswer.success("x")})
    _tools(fake).call_tool("t", {}, scope)
    received = fake.calls[0][2]
    assert received == scope and not received.allows("any", "t") and not received.may_use("any")


def test_the_usage_port_hands_the_records_to_the_reporter_of_the_engine():
    reporter = RecordingUsageReporter()
    port = UsageLinkAdapter(new_usage_adapter(reporter))
    assert isinstance(port, UsagePort)
    record = RequestRecord("req-1", 1, "triage", "m", 1, 1, 2)
    call = ToolCallRecord("customer_card", ToolOutcome.OK, 12)
    details = CallDetails(message="hi")
    port.report_request(record, "trace-1", "session-1", details)
    port.report_tool_call(call, "trace-1", "session-1", details)
    assert reporter.reports == [(record, "trace-1", "session-1", details)]
    assert reporter.tool_reports == [(call, "trace-1", "session-1", details)]


def test_the_usage_port_never_raises_and_does_nothing_without_a_reporter():
    UsageLinkAdapter(new_usage_adapter(RecordingUsageReporter(fail=True))).report_request(
        RequestRecord("r", 1, "s", "m", 1, 1, 2),
        "t",
        "s",
        CallDetails(),
    )
    UsageLinkAdapter(new_usage_adapter(None)).report_tool_call(
        ToolCallRecord("t", ToolOutcome.OK, 1),
        "t",
        "s",
        CallDetails(),
    )
