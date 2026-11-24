"""T-10.7: an action that calls a tool: the confirmation, the cap per message, the direct call, the operator and the cleaning
(the cases of `old/tests/test_mcp_call_cap.py`, `test_direct_call.py` and `test_mcp_dynamics_flow.py` about one action)."""
import pytest

from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition
from session_runtime.application.runtime.messages.messages import MCP_CAP_REACHED
from session_runtime.application.runtime.steps.code.action_asker import ActionAsker
from session_runtime.application.runtime.steps.code.mcp_action import McpAction
from session_runtime.application.runtime.steps.code.operator_attempts import OperatorAttempts
from session_runtime.application.runtime.steps.code.tool_result_cleaner import ToolResultCleaner
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.default_response.action.action import BLOCKED_BY_CONFIRMATION
from session_runtime.domain.base_objects.default_response.safety_and_validation import SafetyAndValidation
from tests.application.fakes import FakeMcpTools, FakeSettings, ScriptedLLM
from tests.application.engine.steps.code.helpers import SERVER, STEPS, Parts, action, answer_for, tool_action

CONTRACT = "returned: 1\ncoverage: all"
TOOL = ToolDefinition.of("customer_orders", "orders", {"type": "object"}, read_only=True)


def _mcp(parts, cap=None):
    asker = ActionAsker(
        parts.caller,
        ModelInputText(),
    )
    attempts = OperatorAttempts(
        asker,
        STEPS["mcp_operator"],
        parts.activity,
        parts.metrics,
        parts.context.settings,
    )
    from session_runtime.application.runtime.steps.helpers.named_functions import operator_extra
    mcp = McpAction(
        parts.tools,
        parts.servers,
        parts.context.settings,
        cap,
        attempts,
        ToolResultCleaner(asker, STEPS["data_engineer"]),
        parts.activity,
        parts.metrics,
        operator_extra,
    )
    mcp.begin()
    return mcp


def _state(confirm=False):
    state = FlowState(message="m")
    state.safety_and_validation = SafetyAndValidation.of(False, confirm)
    return state


def _tools(answer=None):
    return FakeMcpTools(
        {SERVER: [TOOL]},
        {"customer_orders": answer or ToolAnswer.success(CONTRACT)},
    )


def test_a_plan_that_needs_a_confirmation_that_was_not_given_runs_no_tool():
    tools = _tools()
    parts = Parts(tools=tools)
    assert _mcp(parts).run(
        tool_action(),
        _state(confirm=True),
        {},
        {},
    ) == (
        "",
        BLOCKED_BY_CONFIRMATION,
    ) and tools.calls == []


def test_an_independent_action_with_a_complete_plan_is_called_by_code_and_no_model_is_asked():
    tools = _tools()
    parts = Parts(tools=tools)
    assert _mcp(parts).run(
        tool_action(),
        _state(),
        {},
        {},
    ) == (
        CONTRACT,
        "",
    ) and parts.llm.requests == [] and tools.calls[0][1] == {"customer": "C1"}


def test_the_tool_calls_of_a_direct_call_are_recorded_from_the_report_of_the_adapter():
    from engine.application.dtos.outbound.tools import ToolCallRecord

    class _Tools(FakeMcpTools):
        activity = None

        def call_tool(self, name, arguments, scope=None):
            self.activity.report_call(ToolCallRecord.of(name, "ok", 7))
            return super().call_tool(name, arguments, scope)

    tools = _Tools(
        {SERVER: [TOOL]},
        {"customer_orders": ToolAnswer.success(CONTRACT)},
    )
    parts = Parts(tools=tools)
    tools.activity = parts.activity
    _mcp(parts).run(
        tool_action(),
        _state(),
        {},
        {},
    )
    assert [tool_call.tool for tool_call in parts.metrics.tool_calls] == ["customer_orders"]


def test_a_tool_that_answers_with_an_error_is_an_error_and_the_operator_is_not_asked_instead():
    tools = _tools(ToolAnswer.failure("error (input): bad customer"))
    parts = Parts(tools=tools)
    assert _mcp(parts).run(
        tool_action(),
        _state(),
        {},
        {},
    ) == (
        "",
        "error (input): bad customer",
    ) and parts.llm.requests == []


def test_a_raw_answer_of_a_direct_call_is_cleaned_by_the_data_engineer():
    parts = Parts(
        llm=ScriptedLLM(answer_for(output="cleaned")),
        tools=_tools(ToolAnswer.success("raw noisy text")),
    )
    assert _mcp(parts).run(
        tool_action(),
        _state(),
        {},
        {},
    ) == (
        "cleaned",
        "",
    ) and parts.metrics.request_log[0].phase_name == "data_engineer"


def test_an_empty_answer_of_a_tool_is_no_result_and_no_clean_up():
    parts = Parts(tools=_tools(ToolAnswer.success("")))
    assert _mcp(parts).run(
        tool_action(),
        _state(),
        {},
        {},
    ) == ("", "") and parts.llm.requests == []


def test_a_port_that_cannot_call_a_tool_sends_the_action_to_the_operator():
    tools = FakeMcpTools(
        {SERVER: [TOOL]},
        {},
    )                         # call_tool raises NotImplementedError
    parts = Parts(
        llm=ScriptedLLM(answer_for(output=CONTRACT)),
        tools=tools,
    )
    assert _mcp(parts).run(
        tool_action(),
        _state(),
        {},
        {},
    ) == (
        CONTRACT,
        "",
    ) and parts.metrics.request_log[0].phase_name == "mcp_operator"
    assert parts.llm.requests[0].tools[0].name.value == "customer_orders" and parts.llm.tools_given == [tools]


def test_an_action_that_needs_the_result_of_another_goes_to_the_operator_with_it():
    parts = Parts(
        llm=ScriptedLLM(answer_for(output=CONTRACT)),
        tools=_tools(),
    )
    _mcp(parts).run(
        tool_action(dependencies=["a0"]),
        _state(),
        {"a0": "the earlier result"},
        {},
    )
    assert "the earlier result" in parts.llm.requests[0].message.content.value and parts.llm.requests[0].message.content.value.count("available_mcp_servers") == 1


def test_an_incomplete_plan_goes_to_the_operator():
    parts = Parts(
        llm=ScriptedLLM(answer_for(output=CONTRACT)),
        tools=_tools(),
    )
    assert _mcp(parts).run(
        action("a1", action_type="mcp_tool_call"),
        _state(),
        {},
        {},
    ) == (
        CONTRACT,
        "",
    )


def test_without_a_tools_port_everything_goes_to_the_operator():
    parts = Parts(llm=ScriptedLLM(answer_for(output=CONTRACT)))
    assert _mcp(parts).run(
        tool_action(),
        _state(),
        {},
        {},
    ) == (CONTRACT, "")


def test_the_operator_giving_nothing_is_an_error_with_what_it_said():
    parts = Parts(
        llm=ScriptedLLM(
            answer_for(error="tool refused"),
            answer_for(error="tool refused"),
            answer_for(error="tool refused"),
        ),
        tools=FakeMcpTools({SERVER: [TOOL]}, {}),
    )
    assert _mcp(parts).run(
        tool_action(),
        _state(),
        {},
        {},
    ) == ("", "tool refused")


def test_at_most_the_cap_of_tool_actions_run_in_a_message_and_the_rest_say_why():
    tools = _tools()
    parts = Parts(
        tools=tools,
        settings=FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": "2"}),
    )
    mcp = _mcp(parts)
    results = [mcp.run(
        tool_action(str(number)),
        _state(),
        {},
        {},
    ) for number in range(4)]
    assert [each_result[0] for each_result in results] == [
        CONTRACT,
        CONTRACT,
        "",
        "",
    ] and results[2][1] == MCP_CAP_REACHED.format(cap=2) and len(tools.calls) == 2


def test_a_cap_of_zero_means_no_limit():
    tools = _tools()
    mcp = _mcp(Parts(
        tools=tools,
        settings=FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": "0"}),
    ))
    for number in range(8):
        mcp.run(
            tool_action(str(number)),
            _state(),
            {},
            {},
        )
    assert len(tools.calls) == 8


def test_the_number_the_profile_sets_wins_over_the_variable():
    tools = _tools()
    mcp = _mcp(
        Parts(
            tools=tools,
            settings=FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": "9"}),
        ),
        cap=1,
    )
    mcp.run(
        tool_action("a"),
        _state(),
        {},
        {},
    )
    assert mcp.run(
        tool_action("b"),
        _state(),
        {},
        {},
    )[1] == MCP_CAP_REACHED.format(cap=1)


def test_a_new_run_starts_the_count_again():
    tools = _tools()
    mcp = _mcp(Parts(
        tools=tools,
        settings=FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": "1"}),
    ))
    mcp.run(
        tool_action("a"),
        _state(),
        {},
        {},
    )
    mcp.begin()
    assert mcp.run(
        tool_action("b"),
        _state(),
        {},
        {},
    )[0] == CONTRACT
