"""T-10.8: the six flows of the repository run end to end with a scripted model, over the REAL flow, step, prompt and schema files
(the cases of `old/tests/test_flow_objects.py`, `test_agent_behavior.py`, `test_fast_flow.py`, `test_mcp_dynamics_flow.py` and `test_motion_flow.py`)."""
import json

import pytest

from session_runtime.application.runtime.messages.messages import DECLINED_TEXT, STOPPED_TEXT
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from engine.domain.base_objects.llm.request.message import Message
from session_runtime.domain.base_objects.session_objects.movement import Movement
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from engine.domain.operations.failure.failure_kind import FailureKind
from tests.support.fakes import FakeMcpTools
from tests.support.flow import (ASK, CONFIRM, CONTRACT, EDITED, SAFE, SERVER, TOOL_PLAN, TRIAGE, Run, goal, ok, orders_tools, profile, own_steps_profile,
                                                 text, verdict)
from tests.support.llm import HttpError

SPECIAL_WITH_TOOLS = dict(tools={"servers": [SERVER]})


# ---- conversation and identification ------------------------------------------------------------------------------------------------------

def test_the_conversation_flow_writes_and_edits_and_the_reply_is_the_final_text():
    run = Run(
        profile("conversation"),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    state = run.runner.new_state("hello", [])
    state.load_from(ok(**TRIAGE))
    flow_result = run.runner.run("hello", [], state=state)
    assert flow_result.reply == "The final answer." and flow_result.flow == "conversation" and flow_result.paused is None and flow_result.state is state
    assert run.steps_called() == ["draft_writer", "editor_in_chief"]


def test_the_writer_and_the_editor_write_the_agent_response_and_never_overwrite_the_outcome_the_triage_wrote():
    run = Run(
        profile("conversation"),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    state = run.runner.new_state("hello", [])
    state.load_from(ok(**TRIAGE))
    assert state.user_goal.agent_response.value == ""                    # the triage leaves the reply empty
    flow_result = run.runner.run("hello", [], state=state)
    assert state.user_goal.expected_outcome.value == "the triage outcome"
    assert state.user_goal.agent_response.value == "The final answer."
    assert flow_result.reply == state.user_goal.agent_response.value


def test_an_editor_that_leaves_the_agent_response_blank_says_nothing_and_never_the_outcome():
    run = Run(
        profile("conversation"),
        ok(**goal("draft")),
        ok(
            **goal(""),
            next_step={"status": "complete"},
        ),
    )
    state = run.runner.new_state("hello", [])
    state.load_from(ok(**TRIAGE))
    flow_result = run.runner.run("hello", [], state=state)
    assert flow_result.reply == "" and state.user_goal.expected_outcome.value == "the triage outcome"


def test_the_identification_flow_only_classifies_and_hands_the_state_over():
    run = Run(
        profile("identification"),
        ok(**TRIAGE),
    )
    flow_result = run.runner.run(
        "what is the stock?",
        [Message.of("user", "earlier")],
    )
    assert flow_result.reply == "" and flow_result.flow == "identification" and run.steps_called() == ["triage_specialist"]
    assert flow_result.state.user_goal.summary.value == "s" and flow_result.state.history == [Message.of(
        "user",
        "earlier",
    )]


# ---- the special flow -------------------------------------------------------------------------------------------------------------------

def test_the_special_flow_plans_checks_executes_the_tool_in_code_writes_and_edits():
    tools = orders_tools()
    run = Run(
        profile(**SPECIAL_WITH_TOOLS),
        ok(**TRIAGE),
        ok(**TOOL_PLAN),
        ok(**SAFE),
        ok(**goal("The order is 1.")),
        ok(**EDITED),
        tools=tools,
    )
    flow_result = run.runner.run("what are the orders of C1?")
    assert flow_result.reply == "The final answer." and flow_result.flow == "special"
    assert run.steps_called() == [
        "triage_specialist",
        "project_manager",
        "safety_quality_gatekeeper",
        "draft_writer",
        "editor_in_chief",
    ]
    assert len(tools.calls) == 1 and tools.calls[0][0] == "customer_orders" and tools.calls[0][1] == {"customer": "C1"}
    assert flow_result.state.actions[0].output.value == CONTRACT


def test_the_writer_is_told_the_result_of_the_tool_untouched():
    run = Run(
        profile(**SPECIAL_WITH_TOOLS),
        ok(**TRIAGE),
        ok(**TOOL_PLAN),
        ok(**SAFE),
        ok(**goal("x")),
        ok(**EDITED),
        tools=orders_tools(),
    )
    run.runner.run("m")
    writer_told = json.loads(run.llm.requests[3].message.content.value)
    assert writer_told["actions"][0]["output"] == CONTRACT


def test_a_plan_with_a_worker_action_calls_the_worker_once():
    plan = dict(
        actions=[{"id": "w1", "description": "think", "action_type": "analysis"}],
        next_step={"status": "proceed", "ready_to_execute": True},
    )
    run = Run(
        profile(),
        ok(**TRIAGE),
        ok(**plan),
        ok(**SAFE),
        ok(actions=[{
            "id": "w1",
            "description": "think",
            "action_type": "analysis",
            "output": "thought",
        }]),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    assert run.runner.run("m").reply == "The final answer." and "cognitive_worker" in run.steps_called()


def test_the_models_servers_and_tools_of_the_profile_decide_what_the_planner_may_do():
    run = Run(
        profile(tools={"servers": []}),
        ok(**TRIAGE),
        ok(**TOOL_PLAN),
        ok(**SAFE),
        ok(**goal("x")),
        ok(**EDITED),
        tools=orders_tools(),
    )
    run.runner.run("m")
    planner_request = run.llm.requests[1]
    assert json.loads(planner_request.message.content.value)["available_mcp_servers"] == []
    schema = planner_request.response_format.schema.value
    assert "enum" not in schema["$defs"]["action"]["properties"]["mcp_context"]["properties"]["server_id"]


def test_a_tool_the_profile_does_not_allow_is_not_told_to_the_planner():
    run = Run(
        profile(
            tools={"servers": [SERVER], "tools": []},
            overrides={"project_manager": {"tools": {"servers": []}}},
        ),
        ok(**TRIAGE),
        ok(**TOOL_PLAN),
        ok(**SAFE),
        ok(**goal("x")),
        ok(**EDITED),
        tools=orders_tools(),
    )
    run.runner.run("m")
    assert json.loads(run.llm.requests[1].message.content.value)["available_mcp_servers"] == []


def test_the_number_of_tool_calls_the_profile_allows_is_the_cap_of_the_message():
    plan = dict(
        actions=[{
            "id": f"a{customer_number}",
            "description": "o",
            "action_type": "mcp_tool_call",
            "mcp_context": {
                "server_id": SERVER,
                "tool_name": "customer_orders",
                "parameters": {"customer": f"C{customer_number}"},
            },
        } for customer_number in (
                                  1,
                                  2,
                              )],
        next_step={"status": "proceed", "ready_to_execute": True},
    )
    tools = orders_tools()
    run = Run(
        profile(settings={"max_mcp_calls_per_message": 1}, **SPECIAL_WITH_TOOLS),
        ok(**TRIAGE),
        ok(**plan),
        ok(**SAFE),
        ok(**goal("x")),
        ok(**EDITED),
        tools=tools,
    )
    flow_result = run.runner.run("m")
    assert len(tools.calls) == 1 and "limit of 1 tool calls" in flow_result.state.actions[1].error.value


def test_the_prompt_the_profile_appends_reaches_the_step_it_names():
    from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
    run = Run(
        profile("conversation"),
        ok(**goal("draft")),
        ok(**EDITED),
        overrides={"default": {"draft_writer": PromptOverride(append="THE PROFILE RULES")}},
    )
    state = run.runner.new_state("m", [])
    state.load_from(ok(**TRIAGE))
    run.runner.run("m", state=state)
    assert run.llm.requests[0].system_prompt.content.value.endswith("THE PROFILE RULES") and "THE PROFILE RULES" not in run.llm.requests[1].system_prompt.content.value


def test_a_profile_that_lists_its_own_steps_runs_them():
    run = Run(
        own_steps_profile(["draft_writer", "editor_in_chief"]),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    state = run.runner.new_state("m", [])
    state.load_from(ok(**TRIAGE))
    flow_result = run.runner.run("m", state=state)
    assert flow_result.reply == "The final answer." and flow_result.flow == "default" and run.steps_called() == [
        "draft_writer",
        "editor_in_chief",
    ]


def test_every_call_is_recorded_with_the_step_and_the_model_of_the_profile():
    run = Run(
        profile("conversation", models=["gemini-3.6-flash", "gemini-3.1-flash-lite"]),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    state = run.runner.new_state("m", [])
    state.load_from(ok(**TRIAGE))
    run.runner.run("m", state=state)
    phase_and_model = []
    for request_record in run.metrics.request_log:
        phase_and_model.append((request_record.phase_name, request_record.model))
    assert phase_and_model == [
        ("draft_writer", "gemini-3.6-flash"),
        ("editor_in_chief", "gemini-3.6-flash"),
    ]


def test_a_step_out_of_capacity_is_answered_by_the_next_model_and_the_flow_goes_on():
    run = Run(
        profile("conversation"),
        *[HttpError(503)] * 3,
        ok(**goal("draft")),
        ok(**EDITED),
    )
    state = run.runner.new_state("m", [])
    state.load_from(ok(**TRIAGE))
    assert run.runner.run(
        "m",
        state=state,
    ).reply == "The final answer." and run.metrics.request_log[0].model == "gemini-3.5-flash-lite"


def test_a_step_that_cannot_be_answered_by_anyone_stops_the_flow_with_the_failure_of_that_step():
    run = Run(
        profile("conversation"),
        HttpError(401),
    )
    state = run.runner.new_state("m", [])
    state.load_from(ok(**TRIAGE))
    with pytest.raises(AgentFailure) as raised:
        run.runner.run("m", state=state)
    assert raised.value.kind is FailureKind.AUTH and raised.value.step == "draft_writer"


def test_a_step_that_keeps_saying_retry_is_a_reported_error_after_the_attempts():
    retry = dict(**TRIAGE, **{})
    retry["next_step"] = {"status": "retry"}
    run = Run(
        profile(),
        ok(**retry),
        ok(**retry),
        ok(**retry),
    )
    with pytest.raises(AgentFailure) as raised:
        run.runner.run("m")
    assert raised.value.kind is FailureKind.REPORTED_ERROR and raised.value.step == "triage_specialist" and len(run.llm.requests) == 3


def test_a_step_that_says_retry_once_and_then_proceeds_costs_one_more_call():
    retry = dict(**TRIAGE)
    retry["next_step"] = {"status": "retry"}
    run = Run(
        profile("identification"),
        ok(**retry),
        ok(**TRIAGE),
    )
    flow_result = run.runner.run("m")
    assert flow_result.flow == "identification" and run.steps_called() == [
        "triage_specialist",
        "triage_specialist",
    ]


# ---- asking the user and resuming --------------------------------------------------------------------------------------------------------

def _ask_run(*after_question, **run_options):
    return Run(
        profile(),
        ok(**TRIAGE, **{}) if False else ok(**{**TRIAGE, **ASK}),
        text("Which customer do you mean?"),
        *after_question,
        **run_options,
    )


def test_a_step_that_needs_information_stops_the_flow_with_a_question_and_a_run_to_resume():
    run = _ask_run()
    flow_result = run.runner.run("what are the orders?")
    run_waiting = flow_result.paused
    assert flow_result.reply == "Which customer do you mean?" and run_waiting is not None and run_waiting.kind is PauseKind.INPUT and run_waiting.step_index == 0
    assert run_waiting.requested_items == ["the customer code"] and run_waiting.flow == "special" and run.steps_called() == [
        "triage_specialist",
        "user_clarification",
    ]
    assert flow_result.flow == "special" and flow_result.state is run_waiting.state


def test_the_answer_is_checked_and_the_step_that_asked_runs_again_with_it_and_the_flow_goes_on():
    run = _ask_run(
        verdict("answered", "customer C1"),
        ok(**TRIAGE),
        ok(**{
            "actions": [{"id": "w", "description": "d", "action_type": "analysis"}],
            "next_step": {"status": "proceed"},
        }),
        ok(**SAFE),
        ok(actions=[{"id": "w", "description": "d", "action_type": "analysis", "output": "done"}]),
        ok(**goal("draft")),
        ok(**EDITED),
    )
    first = run.runner.run("what are the orders?")
    second = run.runner.run(
        "C1",
        [Message.of("user", "what are the orders?")],
        paused=first.paused,
    )
    assert second.reply == "The final answer." and second.paused is None and second.flow == "special"
    assert first.state.answers == [("Which customer do you mean?", "customer C1")]
    triage_again = run.llm.requests[3].message.content.value
    assert "Asked: Which customer do you mean? Answer: customer C1" in triage_again and "Conversation so far:\nuser: what are the orders?" in triage_again


def test_a_stop_ends_the_run_and_a_new_message_is_free_to_start_again():
    run = _ask_run(verdict("stop"))
    first = run.runner.run("m")
    flow_result = run.runner.run("never mind", paused=first.paused)
    assert flow_result.reply == STOPPED_TEXT and flow_result.ended_early is True and flow_result.paused is None and run.steps_called()[-1] == "answer_checker"


def test_a_reply_that_is_not_an_answer_keeps_the_same_run_waiting():
    run = _ask_run(verdict("not_answered", message="I still need the customer code."))
    first = run.runner.run("m")
    flow_result = run.runner.run("hmm", paused=first.paused)
    assert flow_result.reply == "I still need the customer code." and flow_result.paused is first.paused and len(run.llm.requests) == 3


def test_a_plan_that_needs_confirmation_stops_after_the_gate_and_no_tool_has_run():
    tools = orders_tools()
    run = Run(
        profile(**SPECIAL_WITH_TOOLS),
        ok(**TRIAGE),
        ok(**TOOL_PLAN),
        ok(**CONFIRM),
        text("This will read the orders of C1. Shall I go on?"),
        tools=tools,
    )
    flow_result = run.runner.run("m")
    assert flow_result.paused.kind is PauseKind.CONFIRMATION and flow_result.paused.step_index == 2 and flow_result.reply.startswith("This will read") and tools.calls == []


def test_a_yes_confirms_and_the_flow_goes_on_after_the_gate_and_the_tool_runs():
    tools = orders_tools()
    run = Run(
        profile(**SPECIAL_WITH_TOOLS),
        ok(**TRIAGE),
        ok(**TOOL_PLAN),
        ok(**CONFIRM),
        text("Shall I go on?"),
        verdict("confirmed"),
        ok(**goal("The order is 1.")),
        ok(**EDITED),
        tools=tools,
    )
    first = run.runner.run("m")
    second = run.runner.run("yes", paused=first.paused)
    assert second.reply == "The final answer." and len(tools.calls) == 1 and "safety_quality_gatekeeper" not in run.steps_called()[run.steps_called().index("answer_checker"):]
    assert second.state.requires_confirmation() is False


def test_a_no_to_a_confirmation_ends_the_run_and_no_tool_runs():
    tools = orders_tools()
    run = Run(
        profile(**SPECIAL_WITH_TOOLS),
        ok(**TRIAGE),
        ok(**TOOL_PLAN),
        ok(**CONFIRM),
        text("Shall I go on?"),
        verdict("declined"),
        tools=tools,
    )
    first = run.runner.run("m")
    flow_result = run.runner.run("no", paused=first.paused)
    assert flow_result.reply == DECLINED_TEXT and flow_result.ended_early is True and tools.calls == []


def test_a_no_to_a_question_for_information_is_not_an_answer():
    run = _ask_run(verdict("declined"))
    first = run.runner.run("m")
    assert run.runner.run("no", paused=first.paused).paused is first.paused


# ---- the movement and expression flows ----------------------------------------------------------------------------------------------------

def _motion(raw):
    from session_runtime.domain.base_objects.default_response.response import Response
    from tests.support.flow import USAGE
    return Response.from_model_json(raw, USAGE)


def test_the_movement_flow_plans_validates_and_gives_the_movements_and_what_to_say():
    plan = {
        "is_motion_request": True,
        "spoken_reply": "Turning my left arm.",
        "movements": [{"arm": "left", "degrees": 90, "direction": "forward"}],
        "next_step": {"status": "proceed"},
    }
    run = Run(
        profile("movement"),
        _motion(plan),
    )
    flow_result = run.runner.run("move your left arm 90 degrees")
    assert flow_result.movements == (Movement(
        "left",
        90.0,
        "forward",
    ),) and flow_result.reply == "Turning my left arm." and flow_result.flow == "movement"
    assert isinstance(
        flow_result.state,
        MotionFlowState,
    ) and run.steps_called() == ["motion_planner"]


def test_a_movement_that_goes_ahead_is_not_announced_when_the_client_says_so():
    plan = {
        "is_motion_request": True,
        "spoken_reply": "Turning.",
        "movements": [{"arm": "left", "degrees": 90, "direction": "forward"}],
        "next_step": {"status": "proceed"},
    }
    run = Run(
        profile("movement"),
        _motion(plan),
    )
    state = run.runner.new_state("move", [])
    state.speak_movements = False
    flow_result = run.runner.run("move", state=state)
    assert flow_result.reply == "" and len(flow_result.movements) == 1


def test_a_movement_that_cannot_be_done_is_refused_in_words_and_nothing_moves():
    plan = {
        "is_motion_request": True,
        "spoken_reply": "Turning.",
        "movements": [{"arm": "left", "degrees": 99999, "direction": "forward"}],
        "next_step": {"status": "proceed"},
    }
    flow_result = Run(
        profile("movement"),
        _motion(plan),
    ).runner.run("move a lot")
    assert flow_result.movements == () and "cannot turn an arm more than 360 degrees" in flow_result.reply


def test_a_message_that_was_not_a_movement_says_the_line_of_the_planner_and_moves_nothing():
    plan = {
        "is_motion_request": False,
        "spoken_reply": "I can help with that in a normal way.",
        "movements": [],
        "next_step": {"status": "proceed"},
    }
    flow_result = Run(
        profile("movement"),
        _motion(plan),
    ).runner.run("hello")
    assert flow_result.movements == () and flow_result.reply == "I can help with that in a normal way."


def test_the_expression_flow_reads_the_emotion_and_builds_a_gesture_for_the_reply():
    run = Run(
        profile("expression"),
        _motion({"emotion": "joy", "intensity": 4, "improvised": []}),
    )
    state = run.runner.new_state("I passed the exam!", [])
    assert isinstance(state, ExpressionFlowState)
    state.reply, state.speech_seconds = "Congratulations, well done!", 3.0
    flow_result = run.runner.run("I passed the exam!", state=state)
    assert flow_result.gesture is True and flow_result.reply == "" and flow_result.movements and flow_result.flow == "expression" and state.emotion.value == "joy"
    assert run.steps_called() == ["emotion_reader"]


def test_the_same_seed_gives_the_same_gesture_through_the_whole_flow():
    def gesture():
        run = Run(
            profile("expression"),
            _motion({"emotion": "calm", "intensity": 2, "improvised": []}),
        )
        state = run.runner.new_state("m", [])
        state.reply, state.speech_seconds = "ok", 2.0
        return run.runner.run("m", state=state).movements
    assert gesture() == gesture()


# ---- the fast flow ---------------------------------------------------------------------------------------------------------------------

def test_the_fast_flow_selects_a_read_only_tool_calls_it_in_code_and_writes_the_answer():
    selection = dict(
        actions=TOOL_PLAN["actions"],
        next_step={"status": "proceed", "ready_to_execute": True},
    )
    tools = orders_tools()
    run = Run(
        profile("fast", **SPECIAL_WITH_TOOLS),
        ok(**selection),
        ok(**goal("The order is 1.")),
        tools=tools,
    )
    state = run.runner.new_state("the orders of C1", [])
    state.load_from(ok(**TRIAGE))
    flow_result = run.runner.run("the orders of C1", state=state)
    assert flow_result.reply == "The order is 1." and flow_result.flow == "fast" and run.steps_called() == [
        "tool_selector",
        "answer_writer",
    ] and len(tools.calls) == 1
    assert json.loads(run.llm.requests[0].message.content.value)["available_mcp_servers"][0]["tools"][0]["name"] == "customer_orders"


def test_the_fast_flow_never_runs_a_tool_that_changes_data():
    from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition
    write = ToolDefinition.of("change_customer", "changes", {"type": "object"})
    tools = FakeMcpTools(
        {SERVER: [write]},
        {"change_customer": ToolAnswer.success("changed")},
    )
    selection = dict(
        actions=[{
            "id": "a1",
            "description": "d",
            "action_type": "mcp_tool_call",
            "mcp_context": {
                "server_id": SERVER,
                "tool_name": "change_customer",
                "parameters": {"c": 1},
            },
        }],
        next_step={"status": "proceed"},
    )
    run = Run(
        profile("fast", **SPECIAL_WITH_TOOLS),
        ok(**selection),
        ok(**goal("I cannot do that.")),
        tools=tools,
    )
    state = run.runner.new_state("m", [])
    state.load_from(ok(**TRIAGE))
    run.runner.run("m", state=state)
    assert tools.calls == [] and "not marked read-only" in state.actions[0].error.value
