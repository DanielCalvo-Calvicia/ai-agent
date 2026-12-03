"""T-10.6: the LLM steps over the REAL declarations, prompts and schemas: what the model is told, which model answers, what is written back. The text each step
tells its model is pinned here (it is what changes the golden file of T-10.16)."""
import json

import pytest

from engine.application.dtos.outbound.tools import ToolDefinition
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from engine.domain.base_objects.flow.value_objects.step_ref import StepRef
from engine.domain.base_objects.llm.request.message import Message
from session_runtime.domain.base_objects.session_objects.movement import Movement
from tests.support.fakes import FakeMcpTools, ScriptedLLM
from tests.support.llm import FAST
from tests.support.steps import ANSWER, USAGE, builder, full_state, response, sent, servers, step
from session_runtime.domain.base_objects.default_response.response import Response


def _run(name, llm, state, tools=None):
    steps, chain = builder(llm)
    runnable = steps.build(
        step(name),
        StepRef.from_entry(name),
        servers(tools),
    )
    runnable.run(state)
    return chain


def test_the_triage_is_told_the_message_with_the_turns_as_text_and_its_answer_starts_the_state():
    state = FlowState(
        message="what is the stock of C1?",
        history=[Message.of("user", "hi")],
    )
    chain = _run(
        "triage_specialist",
        ScriptedLLM(response()),
        state,
    )
    assert sent(chain) == "Conversation so far:\nuser: hi\n\nCurrent user message:\nwhat is the stock of C1?"
    assert state.user_goal.summary.value == "the summary" and state.intent is not None and state.next_step is not None
    assert chain.llm.requests[0].model.id == FAST and chain.metrics.request_log[0].phase_name == "triage_specialist"


def test_the_project_manager_writes_its_plan_and_always_its_next_step():
    plan = response(
        actions=[{"id": "p1", "description": "plan", "action_type": "analysis"}],
        next_step={"status": "proceed", "ready_to_execute": True},
    )
    state = full_state()
    chain = _run(
        "project_manager",
        ScriptedLLM(plan),
        state,
        FakeMcpTools({"dynamics_microservice": [ToolDefinition.of(
            "customer_card",
            "d",
            {"type": "object"},
        )]}),
    )
    told = sent(chain)
    assert set(told) == {
        "user_goal",
        "task_category",
        "available_mcp_servers",
    } and told["available_mcp_servers"][0]["tools"][0]["name"] == "customer_card"
    assert [planned_action.id.value for planned_action in state.actions] == ["p1"] and state.next_step.status.value == "proceed"
    schema = chain.llm.requests[0].response_format.schema.value
    assert schema["$defs"]["action"]["properties"]["mcp_context"]["properties"]["server_id"]["enum"] == [
        "",
        "dynamics_microservice",
    ]


def test_the_safety_gate_is_told_the_plan_and_writes_its_verdict():
    verdict = response(
        safety_and_validation={"requires_confirmation": True, "sensitive": True},
        next_step={"status": "awaiting_confirmation", "ready_to_execute": False},
    )
    state = full_state()
    chain = _run(
        "safety_quality_gatekeeper",
        ScriptedLLM(verdict),
        state,
    )
    assert set(sent(chain)) == {
        "actions",
        "next_step",
    } and state.safety_and_validation.requires_confirmation.value is True and state.needs_confirmation()


def test_the_tool_selector_is_told_the_read_only_tools_only():
    read, write = ToolDefinition.of(
        "customer_card",
        "d",
        {"type": "object"},
        read_only=True,
    ), ToolDefinition.of(
        "change",
        "d",
        {"type": "object"},
    )
    state = full_state()
    chain = _run(
        "tool_selector",
        ScriptedLLM(response()),
        state,
        FakeMcpTools({"dynamics_microservice": [read, write]}),
    )
    assert [tool["name"] for tool in sent(chain)["available_mcp_servers"][0]["tools"]] == ["customer_card"] and sent(chain)["user_message"] == "what the user said"


@pytest.mark.parametrize("name", ["draft_writer", "answer_writer"])
def test_the_writer_is_told_the_words_of_the_user_the_goal_the_category_and_the_plan_and_writes_the_reply(name):
    state = full_state()
    chain = _run(
        name,
        ScriptedLLM(response(user_goal={
            "summary": "s",
            "expected_outcome": "the outcome",
            "agent_response": "The stock is 4.",
        })),
        state,
    )
    told = sent(chain)
    assert list(told) == [
        "user_message",
        "user_goal",
        "task_category",
        "actions",
        "constraints",
    ] and told["user_message"] == "what the user said"
    assert told["constraints"]["language"] == "en" and told["actions"][0]["id"] == "a1"
    assert state.final_text() == "The stock is 4." and state.user_goal.expected_outcome.value == "the outcome"


def test_the_editor_is_told_the_goal_and_writes_the_goal_and_the_next_step():
    state = full_state()
    chain = _run(
        "editor_in_chief",
        ScriptedLLM(response(
            user_goal={
                "summary": "s",
                "expected_outcome": "the outcome",
                "agent_response": "Edited.",
            },
            next_step={"status": "complete"},
        )),
        state,
    )
    assert list(sent(chain)) == [
        "user_message",
        "user_goal",
        "constraints",
        "next_step",
    ] and state.final_text() == "Edited." and state.next_step.status.value == "complete"


def test_a_part_the_writer_is_not_told_yet_is_null():
    state = FlowState(message="hello")
    state.load_from(response(
        user_goal={"summary": "s", "expected_outcome": "o"},
        task_category=ANSWER["task_category"],
    ))
    chain = _run(
        "draft_writer",
        ScriptedLLM(response(user_goal={"summary": "s", "expected_outcome": "r"})),
        state,
    )
    assert sent(chain)["actions"] is None and sent(chain)["constraints"] is None


def test_the_motion_planner_is_told_the_message_with_the_turns_and_writes_the_plan():
    state = MotionFlowState(message="move my left arm 90 degrees")
    raw = {
        "is_motion_request": True,
        "spoken_reply": "Moving.",
        "movements": [{"arm": "left", "degrees": 90, "direction": "forward"}],
        "next_step": {"status": "proceed"},
    }
    chain = _run(
        "motion_planner",
        ScriptedLLM(Response.from_model_json(raw, USAGE)),
        state,
    )
    assert sent(chain) == "move my left arm 90 degrees" and state.movements == [Movement(
        "left",
        90.0,
        "forward",
    )] and state.spoken_reply == "Moving."


def test_the_emotion_reader_is_told_the_exchange_and_writes_the_emotion():
    state = ExpressionFlowState(message="I passed!", reply="Well done!")
    raw = {"emotion": "joy", "intensity": 5, "improvised": []}
    chain = _run(
        "emotion_reader",
        ScriptedLLM(Response.from_model_json(raw, USAGE)),
        state,
    )
    assert sent(chain) == "What the user said:\nI passed!\n\nWhat the robot answers:\nWell done!" and state.emotion.value == "joy" and state.intensity.value == 5


def test_a_failed_call_stops_the_step_and_writes_nothing():
    from session_runtime.domain.operations.failure.agent_failure import AgentFailure
    from tests.support.llm import HttpError
    state = full_state()
    goal_before = state.user_goal.to_dict()
    with pytest.raises(AgentFailure):
        _run(
            "draft_writer",
            ScriptedLLM(HttpError(401)),
            state,
        )
    assert state.user_goal.to_dict() == goal_before
    assert state.final_text() == "" and state.user_goal.expected_outcome.value == "the outcome"


def test_the_servers_are_worked_out_at_every_run_so_a_server_that_goes_down_is_not_named():
    tools = FakeMcpTools({"dynamics_microservice": [ToolDefinition.of(
        "customer_card",
        "d",
        {"type": "object"},
    )]})
    steps, chain = builder(ScriptedLLM(
        response(),
        response(),
    ))
    runnable = steps.build(
        step("project_manager"),
        StepRef.from_entry("project_manager"),
        servers(tools),
    )
    runnable.run(full_state())
    tools.tools["dynamics_microservice"] = []
    runnable.run(full_state())

    def enum(request_number):
        schema = chain.llm.requests[request_number].response_format.schema.value
        return schema["$defs"]["action"]["properties"]["mcp_context"]["properties"]["server_id"]["enum"]

    assert sent(
        chain,
        1,
    )["available_mcp_servers"] == [] and enum(0) == [
        "",
        "dynamics_microservice",
    ]
