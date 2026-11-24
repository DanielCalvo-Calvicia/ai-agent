"""T-10.4: a tool call decided in the plan is made by code (ADR-019; the cases of `old/tests/test_direct_call.py` and `test_read_only_tools.py` about the call)."""
import pytest

from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition
from session_runtime.application.runtime.tools.direct_tool_call import DirectToolCall
from engine.domain.base_objects.mcp.helpers.read_only_check import NOT_OFFERED, NOT_READ_ONLY
from session_runtime.domain.base_objects.session_objects.tool_call.value_objects.direct_call import DirectCall
from tests.application.fakes import FakeMcpTools


def _tools():
    return FakeMcpTools(
        {"dynamics": [
            ToolDefinition.of("customer_orders", "d", {"type": "object"}, read_only=True),
            ToolDefinition.of("change_customer", "d", {"type": "object"}, read_only=False),
        ]},
        {
            "customer_orders": ToolAnswer.success("status: ok\ncount: 2"),
            "change_customer": ToolAnswer.success("changed"),
            "broken": ToolAnswer.failure("error (retry_later): try again"),
        },
    )


def test_the_answer_of_the_tool_is_returned_untouched():
    tools = _tools()
    assert DirectToolCall(tools).call(DirectCall.of(
        "customer_orders",
        {"customer": "C1"},
    )) == (
        "status: ok\ncount: 2",
        "",
    )
    assert tools.calls[0][0] == "customer_orders" and tools.calls[0][1] == {"customer": "C1"}


def test_the_text_of_an_error_is_the_error_and_the_output_is_empty():
    assert DirectToolCall(_tools()).call(DirectCall.of(
        "broken",
        {"a": 1},
    )) == (
        "",
        "error (retry_later): try again",
    )


def test_a_port_that_cannot_call_a_tool_lets_the_caller_fall_back_to_the_model():
    with pytest.raises(NotImplementedError):
        DirectToolCall(_tools()).call(DirectCall.of("nothing", {"a": 1}))


def test_read_only_only_runs_a_tool_its_server_marks_read_only():
    assert DirectToolCall(_tools()).call(
        DirectCall.of("customer_orders", {"a": 1}),
        ["dynamics"],
        read_only_only=True,
    )[0].startswith("status")


def test_read_only_only_refuses_a_tool_that_is_not_read_only_and_calls_no_server():
    tools = _tools()
    assert DirectToolCall(tools).call(
        DirectCall.of("change_customer", {"a": 1}),
        ["dynamics"],
        read_only_only=True,
    ) == (
        "",
        NOT_READ_ONLY.format(tool="change_customer"),
    ) and tools.calls == []


def test_read_only_only_refuses_a_tool_no_server_lists_as_not_offered_not_as_not_read_only():
    tools = _tools()
    assert DirectToolCall(tools).call(
        DirectCall.of("broken", {"a": 1}),
        ["dynamics"],
        read_only_only=True,
    ) == (
        "",
        NOT_OFFERED.format(tool="broken"),
    )
    assert tools.calls == []


def test_read_only_only_without_the_servers_refuses_everything():
    tools = _tools()
    assert DirectToolCall(tools).call(
        DirectCall.of("customer_orders", {"a": 1}),
        read_only_only=True,
    )[1] == NOT_OFFERED.format(tool="customer_orders")
    assert tools.calls == []


def test_without_read_only_only_a_tool_that_changes_data_is_called():
    assert DirectToolCall(_tools()).call(DirectCall.of(
        "change_customer",
        {"a": 1},
    )) == (
        "changed",
        "",
    )
