"""T-10.7: the whole executor: order, dependencies, failures, the worker, the tools and the budget (the cases of the old executor tests)."""
import json

from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition
from session_runtime.application.runtime.messages.messages import FAILED_DEPENDENCIES, NO_RESULT, UNKNOWN_DEPENDENCIES, UNRESOLVABLE
from session_runtime.application.runtime.steps.code.action_executor import ActionExecutor
from session_runtime.application.runtime.tools.tool_wait_limit import TOOL_WAIT_SECONDS
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.default_response.action.action import BLOCKED_BY_CONFIRMATION
from session_runtime.domain.base_objects.default_response.safety_and_validation import SafetyAndValidation
from tests.application.fakes import FakeMcpTools, FakeSettings, ScriptedLLM
from tests.application.engine.llm.helpers import HttpError
from tests.application.engine.steps.code.helpers import SERVER, Parts, action, answer_for, nothing_answer, tool_action

CONTRACT = "returned: 1\ncoverage: all"
TOOL = ToolDefinition.of("customer_orders", "orders", {"type": "object"}, read_only=True)


def _state(*actions, confirm=False):
    state = FlowState(message="m")
    state.actions = list(actions)
    state.safety_and_validation = SafetyAndValidation.of(False, confirm)
    return state


def _run(parts, *actions, confirm=False):
    state = _state(*actions, confirm=confirm)
    ActionExecutor(parts.context).run(state)
    return state


def _identifier_of(planned_action):
    return planned_action.id.value


def test_a_state_with_no_actions_does_nothing():
    parts = Parts()
    state = FlowState(message="m")
    ActionExecutor(parts.context).run(state)
    assert state.actions is None and parts.llm.requests == []


def test_the_worker_does_an_action_that_is_not_a_tool_call_and_the_result_is_written_on_the_action():
    parts = Parts(ScriptedLLM(answer_for(output="analysed")))
    (executed_action,) = _run(
        parts,
        action("a1"),
    ).actions
    assert executed_action.output.value == "analysed" and executed_action.error is None and parts.metrics.request_log[0].phase_name == "cognitive_worker"


def test_what_the_planner_expected_is_replaced_by_the_real_result():
    parts = Parts(ScriptedLLM(answer_for(output="real")))
    planned = action("a1")
    planned.output = None
    planned.mark_failed("expected to fail")
    (executed_action,) = _run(parts, planned).actions
    assert executed_action.output.value == "real" and executed_action.error is None


def test_an_action_that_needs_another_runs_after_it_and_is_told_its_result():
    parts = Parts(ScriptedLLM(
        answer_for(output="first result", id="a1"),
        answer_for(output="second result", id="a2"),
    ))
    state = _run(
        parts,
        action("a2", dependencies=["a1"]),
        action("a1"),
    )                       # planned in the wrong order
    assert [executed_action.output.value for executed_action in sorted(
        state.actions,
        key=_identifier_of,
    )] == [
        "first result",
        "second result",
    ]
    second_told = json.loads(parts.llm.requests[1].message.content.value)
    assert second_told["dependency_outputs"] == {"a1": "first result"} and second_told["action"]["id"] == "a2"


def test_a_subaction_runs_before_its_parent_and_the_parent_is_told_its_result():
    parts = Parts(ScriptedLLM(
        answer_for(output="sub result", id="s1"),
        answer_for(output="parent result", id="p"),
    ))
    parent = action(
        "p",
        subactions=[action("s1")],
    )
    state = _run(parts, parent)
    assert json.loads(parts.llm.requests[1].message.content.value)["subaction_outputs"] == {"s1": "sub result"} and state.actions[0].output.value == "parent result"


def test_an_action_that_fails_fails_the_ones_that_need_it_without_asking_a_model():
    parts = Parts(ScriptedLLM(answer_for(error="no data", id="a1")))
    state = _run(
        parts,
        action("a1"),
        action("a2", dependencies=["a1"]),
    )
    first, second = state.actions
    assert first.error.value == "no data" and second.error.value == FAILED_DEPENDENCIES.format(ids="a1") and len(parts.llm.requests) == 1


def test_an_action_that_depends_on_an_id_nobody_planned_fails_for_it():
    parts = Parts()
    (executed_action,) = _run(
        parts,
        action("a1", dependencies=["ghost", "other"]),
    ).actions
    assert executed_action.error.value == UNKNOWN_DEPENDENCIES.format(ids="ghost, other") and parts.llm.requests == []


def test_a_circular_plan_fails_every_action_that_waits_in_the_circle():
    parts = Parts()
    state = _run(
        parts,
        action("a", dependencies=["b"]),
        action("b", dependencies=["a"]),
    )
    assert [executed_action.error.value for executed_action in state.actions] == [
        UNRESOLVABLE,
        UNRESOLVABLE,
    ] and parts.llm.requests == []


def test_a_circle_does_not_stop_the_actions_that_are_free():
    parts = Parts(ScriptedLLM(answer_for(output="fine", id="free")))
    state = _run(
        parts,
        action("free"),
        action("a", dependencies=["b"]),
        action("b", dependencies=["a"]),
    )
    assert state.actions[0].output.value == "fine" and state.actions[1].error.value == UNRESOLVABLE


def test_a_model_that_gives_no_output_and_no_error_leaves_a_reason_for_the_writer():
    parts = Parts(ScriptedLLM(nothing_answer()))
    assert _run(
        parts,
        action("a1"),
    ).actions[0].error.value == NO_RESULT


def test_a_tool_answer_that_is_only_blanks_is_no_result_not_a_crash():
    tools = FakeMcpTools(
        {SERVER: [TOOL]},
        {"customer_orders": ToolAnswer.success("  \n ")},
    )
    assert _run(
        Parts(tools=tools),
        tool_action("t1"),
    ).actions[0].error.value == NO_RESULT


def test_a_call_that_fails_for_good_says_what_happened_on_the_action_and_the_run_goes_on():
    parts = Parts(ScriptedLLM(
        HttpError(401),
        answer_for(output="the second still ran", id="a2"),
    ))
    state = _run(
        parts,
        action("a1"),
        action("a2"),
    )
    assert "did not accept my credentials" in state.actions[0].error.value and state.actions[1].output.value == "the second still ran"


def test_a_tool_action_is_called_by_code_and_its_answer_is_kept_untouched():
    tools = FakeMcpTools(
        {SERVER: [TOOL]},
        {"customer_orders": ToolAnswer.success(CONTRACT)},
    )
    parts = Parts(tools=tools)
    state = _run(
        parts,
        tool_action("t1"),
    )
    assert state.actions[0].output.value == CONTRACT and parts.llm.requests == [] and len(tools.calls) == 1


def test_a_plan_that_needs_a_confirmation_runs_no_tool_and_every_tool_action_says_so():
    tools = FakeMcpTools(
        {SERVER: [TOOL]},
        {"customer_orders": ToolAnswer.success(CONTRACT)},
    )
    state = _run(
        Parts(tools=tools),
        tool_action("t1"),
        confirm=True,
    )
    assert state.actions[0].error.value == BLOCKED_BY_CONFIRMATION and tools.calls == []


def test_the_tool_calls_of_a_message_share_one_budget_of_waiting_of_sixty_seconds():
    seen = []

    class _Tools(FakeMcpTools):
        def call_tool(self, name, arguments, scope=None):
            seen.append(parts.activity.remaining_wait_seconds())
            return super().call_tool(name, arguments, scope)

    tools = _Tools(
        {SERVER: [TOOL]},
        {"customer_orders": ToolAnswer.success(CONTRACT)},
    )
    parts = Parts(tools=tools)
    _run(
        parts,
        tool_action("t1"),
    )
    assert seen == [TOOL_WAIT_SECONDS] and parts.activity.remaining_wait_seconds() is None


def test_the_cap_of_tool_actions_applies_to_the_whole_message():
    tools = FakeMcpTools(
        {SERVER: [TOOL]},
        {"customer_orders": ToolAnswer.success(CONTRACT)},
    )
    parts = Parts(
        tools=tools,
        settings=FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": "1"}),
    )
    state = _run(
        parts,
        tool_action("t1"),
        tool_action("t2"),
    )
    assert state.actions[0].output.value == CONTRACT and "limit of 1 tool calls" in state.actions[1].error.value and len(tools.calls) == 1


def test_two_runs_of_the_same_executor_count_their_tool_calls_apart():
    tools = FakeMcpTools(
        {SERVER: [TOOL]},
        {"customer_orders": ToolAnswer.success(CONTRACT)},
    )
    parts = Parts(
        tools=tools,
        settings=FakeSettings({"AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE": "1"}),
    )
    executor = ActionExecutor(parts.context)
    for _ in range(2):
        state = _state(tool_action("t1"))
        executor.run(state)
        assert state.actions[0].output.value == CONTRACT


def test_the_independent_actions_may_run_at_the_same_time_and_every_result_is_kept():
    parts = Parts(
        ScriptedLLM(*[answer_for(
            output="r",
            id=str(action_number),
        ) for action_number in range(4)]),
        settings=FakeSettings({
            "AI_AGENT_PARALLEL_ACTIONS": "4",
            "AI_AGENT_RETRY_WAIT_SECONDS": "0",
        }),
    )
    state = _run(
        parts,
        *[action(str(action_number)) for action_number in range(4)],
    )
    assert all(executed_action.output is not None and executed_action.output.value == "r" for executed_action in state.actions) and len(parts.metrics.request_log) == 4
