"""T-10.7: the fast flow's tool caller (the cases of `old/tests/test_fast_flow.py`, `test_read_only_tools.py` and `test_fast_module_is_generic.py`)."""
import pathlib

from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition
from session_runtime.application.runtime.messages.messages import INCOMPLETE_CALL, TOOL_NO_RESULT, NO_TOOLS, ONE_CALL_ONLY
from session_runtime.application.runtime.steps.code.tool_caller import ToolCaller
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.mcp.helpers.read_only_check import NOT_OFFERED, NOT_READ_ONLY
from tests.application.fakes import FakeMcpTools
from tests.application.engine.steps.code.helpers import SERVER, Parts, action, tool_action

READ = ToolDefinition.of("customer_orders", "orders", {"type": "object"}, read_only=True)
WRITE = ToolDefinition.of("change_customer", "changes", {"type": "object"}, read_only=False)


def _run(tools, *actions):
    parts = Parts(tools=tools)
    state = FlowState(message="m")
    state.actions = list(actions)
    ToolCaller(parts.context).run(state)
    return state, parts


def _tools(**answers):
    return FakeMcpTools(
        {SERVER: [READ, WRITE]},
        {
            "customer_orders": ToolAnswer.success("orders: 2"),
            "change_customer": ToolAnswer.success("changed"),
            **answers,
        },
    )


def test_a_read_only_tool_is_called_and_its_answer_is_the_output_of_the_action_untouched():
    state, parts = _run(
        _tools(),
        tool_action("a1"),
    )
    assert state.actions[0].output.value == "orders: 2" and state.actions[0].error is None and parts.llm.requests == []


def test_a_tool_that_changes_data_is_refused_and_no_server_is_called():
    tools = _tools()
    state, _ = _run(
        tools,
        tool_action("a1", tool="change_customer"),
    )
    assert state.actions[0].error.value == NOT_READ_ONLY.format(tool="change_customer") and tools.calls == []


def test_a_tool_no_server_offers_is_refused_as_not_offered():
    tools = _tools()
    state, _ = _run(
        tools,
        tool_action("a1", tool="ghost_tool"),
    )
    assert state.actions[0].error.value == NOT_OFFERED.format(tool="ghost_tool") and tools.calls == []


def test_only_one_tool_call_is_made_and_the_others_say_so():
    tools = _tools()
    state, _ = _run(
        tools,
        tool_action("a1"),
        tool_action("a2", parameters={"customer": "C2"}),
    )
    assert state.actions[0].output is not None and state.actions[1].error.value == ONE_CALL_ONLY and len(tools.calls) == 1


def test_what_is_not_a_tool_call_is_left_for_the_writer_as_it_is():
    small_talk = action("g1", "say hello", action_type="generation")
    small_talk.mark_failed("kept")
    state, _ = _run(
        _tools(),
        small_talk,
        tool_action("a1"),
    )
    assert state.actions[0].error.value == "kept" and state.actions[0].output is None and state.actions[1].output is not None


def test_an_incomplete_call_is_not_made():
    state, _ = _run(
        _tools(),
        action("a1", action_type="mcp_tool_call"),
    )
    assert state.actions[0].error.value == INCOMPLETE_CALL


def test_without_a_tools_port_there_is_nothing_to_call():
    parts = Parts(tools=None)
    state = FlowState(message="m")
    state.actions = [tool_action("a1")]
    ToolCaller(parts.context).run(state)
    assert state.actions[0].error.value == NO_TOOLS


def test_a_port_that_cannot_call_a_tool_says_so():
    state, _ = _run(
        FakeMcpTools({SERVER: [READ]}, {}),
        tool_action("a1"),
    )
    assert state.actions[0].error.value == NO_TOOLS


def test_an_error_answer_of_the_tool_is_the_error_of_the_action():
    state, _ = _run(
        _tools(customer_orders=ToolAnswer.failure("error (input): no such customer")),
        tool_action("a1"),
    )
    assert state.actions[0].error.value == "error (input): no such customer"


def test_an_empty_answer_is_no_result():
    state, _ = _run(
        _tools(customer_orders=ToolAnswer.success("")),
        tool_action("a1"),
    )
    assert state.actions[0].error.value == TOOL_NO_RESULT


def test_a_state_with_no_actions_does_nothing():
    parts = Parts(tools=_tools())
    state = FlowState(message="m")
    ToolCaller(parts.context).run(state)
    assert state.actions is None


def test_what_the_selector_expected_is_replaced():
    planned = tool_action("a1")
    planned.mark_failed("expected")
    state, _ = _run(
        _tools(),
        planned,
    )
    assert state.actions[0].error is None and state.actions[0].output.value == "orders: 2"


def test_the_file_names_no_server_and_no_tool():
    text = (pathlib.Path(__file__).resolve().parents[6] / "session_runtime" / "application" / "runtime" / "steps" / "code" / "tool_caller.py").read_text(encoding="utf-8").lower()
    for name in (
        "dynamics",
        "customer_card",
        "customer_orders",
        "order_status",
        "aws",
        "seur",
        "business central",
    ):
        assert name not in text
