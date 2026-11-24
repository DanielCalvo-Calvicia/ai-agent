"""T-10.7: one call for one action: what the model is told (written by `ModelInputText`) and what comes back."""
import json

from session_runtime.application.runtime.steps.code.action_asker import ActionAsker
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from tests.application.fakes import ScriptedLLM
from tests.application.engine.steps.code.helpers import STEPS, Parts, action, answer_for, nothing_answer, tool_action


def _ask(llm, planned_action=None, extra=None, step="cognitive_worker", tools=(), port=None):
    parts = Parts(llm)
    out = ActionAsker(
        parts.caller,
        ModelInputText(),
    ).ask(
        planned_action or action("a1"),
        STEPS[step],
        extra or {},
        tools,
        port,
    )
    return out, parts


def test_the_output_and_the_error_of_the_first_action_of_the_answer_come_back():
    assert _ask(ScriptedLLM(answer_for(output="done")))[0] == ("done", "")
    assert _ask(ScriptedLLM(answer_for(error="it failed")))[0] == ("", "it failed")


def test_an_answer_with_no_actions_is_nothing():
    assert _ask(ScriptedLLM(nothing_answer()))[0] == ("", "")


def test_the_model_is_told_the_action_and_what_the_step_adds_as_json_not_as_a_repr():
    (
        _,
        parts,
    ) = _ask(
        ScriptedLLM(answer_for(output="x")),
        tool_action("a1"),
        {"user_goal": "the goal", "dependency_outputs": {"b": "result b"}},
    )
    told = json.loads(parts.llm.requests[0].message.content.value)
    assert list(told) == [
        "action",
        "user_goal",
        "dependency_outputs",
    ] and told["action"]["id"] == "a1" and told["action"]["mcp_context"]["tool_name"] == "customer_orders"
    assert told["dependency_outputs"] == {"b": "result b"} and "Action(" not in parts.llm.requests[0].message.content.value


def test_the_call_carries_the_action_id_the_tools_and_the_port_of_the_call():
    from engine.application.dtos.outbound.tools import ToolDefinition
    tool, port = ToolDefinition.of("t", "d", {"type": "object"}), object()
    (
        _,
        parts,
    ) = _ask(
        ScriptedLLM(answer_for(output="x")),
        action("a7"),
        step="mcp_operator",
        tools=[tool],
        port=port,
    )
    assert parts.llm.requests[0].tools == (tool,) and parts.llm.tools_given == [port] and parts.metrics.request_log[0].action_id == "a7"
    assert parts.metrics.request_log[0].phase_name == "mcp_operator"
