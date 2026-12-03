"""T-10.6: what each model is told (the text of the five input functions, pinned: the golden diff of T-10.16 is explained by these)."""
import json

from session_runtime.application.runtime.steps.helpers.named_functions import exchange_text
from session_runtime.application.runtime.steps.helpers.named_functions import message_with_history
from session_runtime.application.runtime.steps.helpers.named_functions import planner_input
from session_runtime.application.runtime.steps.helpers.named_functions import safety_input
from session_runtime.application.runtime.steps.helpers.named_functions import selector_input
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from engine.application.dtos.outbound.tools import ToolDefinition
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.llm.request.message import Message
from tests.support.fakes import FakeMcpTools
from tests.support.steps import full_state, servers

TEXT = ModelInputText()
READ = ToolDefinition.of("customer_card", "The card", {"type": "object"}, read_only=True)
WRITE = ToolDefinition.of("change_customer", "Changes it", {"type": "object"}, read_only=False)


def _told(function, state, tools=None):
    return json.loads(TEXT.of(function(
        state,
        servers(tools),
    )))


def test_the_triage_and_the_planner_of_movement_are_told_the_message_with_the_turns_and_answers_as_text():
    state = FlowState(
        message="open my left arm",
        history=[Message.of("user", "hi"), Message.of("assistant", "hello")],
        answers=[("Which arm?", "the left one")],
    )
    assert message_with_history(
        state,
        servers(),
    ) == state.message_with_history()
    assert message_with_history(
        FlowState(message="plain"),
        servers(),
    ) == "plain"
    assert "Conversation so far:\nuser: hi\nassistant: hello" in message_with_history(
        state,
        servers(),
    ) and "Asked: Which arm? Answer: the left one" in message_with_history(
        state,
        servers(),
    )


def test_the_project_manager_is_told_the_goal_the_category_and_the_servers():
    told = _told(
        planner_input,
        full_state(),
        FakeMcpTools({"dynamics_microservice": [READ, WRITE]}),
    )
    assert list(told) == ["user_goal", "task_category", "available_mcp_servers"]
    assert told["user_goal"] == {
        "summary": "the summary",
        "expected_outcome": "the outcome",
        "agent_response": "",
    }
    assert told["available_mcp_servers"] == [{
        "name": "dynamics_microservice",
        "tools": [
            {"name": "customer_card", "description": "The card", "parameters": {"type": "object"}},
            {
                "name": "change_customer",
                "description": "Changes it",
                "parameters": {"type": "object"},
            },
        ],
    }]


def test_the_project_manager_is_told_the_turns_and_the_answers_only_when_there_are_some():
    state = full_state(
        history=[Message.of("user", "hi")],
        answers=[("Which?", "this")],
    )
    told = _told(planner_input, state)
    assert told["conversation_history"] == [{
        "role": "user",
        "content": "hi",
    }] and told["user_answers"] == [{
        "question": "Which?",
        "answer": "this",
    }]
    assert "conversation_history" not in _told(
        planner_input,
        full_state(),
    ) and "user_answers" not in _told(
        planner_input,
        full_state(),
    )


def test_without_a_tools_port_the_servers_are_shown_with_no_tools():
    assert _told(
        planner_input,
        full_state(),
    )["available_mcp_servers"] == [{
        "name": "dynamics_microservice",
        "tools": [],
    }]


def test_the_tool_selector_is_told_the_words_of_the_user_and_only_the_read_only_tools():
    told = _told(
        selector_input,
        full_state(),
        FakeMcpTools({"dynamics_microservice": [READ, WRITE]}),
    )
    assert told["user_message"] == "what the user said" and list(told)[:3] == [
        "user_message",
        "user_goal",
        "task_category",
    ]
    assert [tool["name"] for tool in told["available_mcp_servers"][0]["tools"]] == ["customer_card"]


def test_the_tool_selector_is_told_no_server_that_has_only_tools_that_change_data():
    assert _told(
        selector_input,
        full_state(),
        FakeMcpTools({"dynamics_microservice": [WRITE]}),
    )["available_mcp_servers"] == []


def test_the_safety_gate_is_told_the_plan_and_the_next_step_and_the_answers_when_there_are_some():
    told = _told(
        safety_input,
        full_state(),
    )
    assert list(told) == [
        "actions",
        "next_step",
    ] and told["actions"][0]["id"] == "a1" and told["next_step"]["status"] == "proceed"
    assert _told(
        safety_input,
        full_state(answers=[("q", "a")]),
    )["user_answers"] == [{
        "question": "q",
        "answer": "a",
    }]


def test_a_plan_that_is_not_there_yet_is_null_not_a_crash():
    told = _told(
        safety_input,
        FlowState(message="m"),
    )
    assert told == {"actions": None, "next_step": None}


def test_the_emotion_reader_is_told_the_exchange_as_text():
    state = ExpressionFlowState(message="I passed the exam", reply="Congratulations!")
    assert exchange_text(
        state,
        servers(),
    ) == "What the user said:\nI passed the exam\n\nWhat the robot answers:\nCongratulations!"


def test_the_emotion_reader_needs_the_state_of_its_flow():
    import pytest
    with pytest.raises(TypeError):
        exchange_text(
            FlowState(message="m"),
            servers(),
        )
