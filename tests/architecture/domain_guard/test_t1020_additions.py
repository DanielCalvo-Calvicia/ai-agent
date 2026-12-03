"""T-10.20: what the application asked of the domain (R1 to R6 of docs/tasks/T-10_application-layer/application-layout.md section 7)."""
import math

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from engine.domain.base_objects.llm.request.message import Message
from engine.domain.base_objects.llm.request.message.value_objects.role import Role
from engine.domain.base_objects.llm.request.request import STEP_MAX_TOKENS, STEP_TEMPERATURE, Request
from session_runtime.domain.base_objects.default_response import Response
from session_runtime.domain.base_objects.default_response.action import Action
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from engine.domain.base_objects.mcp.value_objects.tool_answer import ToolAnswer
from session_runtime.domain.base_objects.session_objects.movement import Movement

USAGE = {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3}


class TestR1ItemsToAsk:
    def test_nothing_to_ask_gives_an_empty_list(self):
        assert FlowState(message="m").items_to_ask() == []

    def test_the_questions_of_next_step_come_first_then_what_each_action_needs(self):
        state = FlowState(
            message="m",
            next_step=NextStep.of("awaiting_user_input", requested_user_input=["q1", "q2"]),
            actions=[
                Action.of("a", "d", required_inputs=["x"]),
                Action.of("b", "d"),
                Action.of("c", "d", required_inputs=["y", "z"]),
            ],
        )
        assert state.items_to_ask() == ["q1", "q2", "x", "y", "z"]

    def test_the_blocking_reason_is_the_fallback_then_the_recommended_action(self):
        blocked = FlowState(
            message="m",
            next_step=NextStep.of(
                "awaiting_user_input",
                blocking_reason="why",
                recommended_action="do",
            ),
        )
        assert blocked.items_to_ask() == ["why"]
        advised = FlowState(
            message="m",
            next_step=NextStep.of("awaiting_user_input", recommended_action="do"),
        )
        assert advised.items_to_ask() == ["do"]

    def test_the_fallback_is_not_used_when_something_was_asked(self):
        state = FlowState(
            message="m",
            next_step=NextStep.of(
                "awaiting_user_input",
                blocking_reason="why",
                requested_user_input=["q"],
            ),
        )
        assert state.items_to_ask() == ["q"]


class TestR2TakeInputs:
    def test_the_values_go_into_the_fields(self):
        state = FlowState(message="m")
        goal = Response.from_model_json(
            {"user_goal": {"summary": "s", "expected_outcome": "o", "agent_response": "r"}},
            USAGE,
        ).user_goal
        state.take_inputs({"user_goal": goal})
        assert state.user_goal is goal

    def test_a_name_that_is_not_a_field_is_refused_and_nothing_is_set(self):
        state = FlowState(message="m")
        with pytest.raises(InvalidValue, match="not_a_field"):
            state.take_inputs({"not_a_field": 1, "message": "changed"})
        assert state.message == "m"

    def test_the_expression_state_takes_its_own_fields_but_does_not_guess_the_speech_length(self):
        state = ExpressionFlowState(message="m")
        state.take_inputs({"reply": "hello there"})
        assert state.reply == "hello there" and state.speech_seconds == 0.0       # the speech rate is a setting: the application sets the length


class TestR3MovementFromAModelItem:
    def test_a_good_item(self):
        assert Movement.from_model_item({
            "arm": "left",
            "degrees": 90,
            "direction": "forward",
        }) == Movement(
            "left",
            90.0,
            "forward",
        )

    @pytest.mark.parametrize("degrees", [None, "ninety", [], {}, True])
    def test_degrees_that_are_not_a_number_become_nan(self, degrees):
        assert math.isnan(Movement.from_model_item({
            "arm": "left",
            "degrees": degrees,
            "direction": "forward",
        }).degrees)

    def test_a_missing_degrees_is_nan_and_a_numeric_text_is_a_number(self):
        assert math.isnan(Movement.from_model_item({"arm": "left"}).degrees)
        assert Movement.from_model_item({"arm": "left", "degrees": "45"}).degrees == 45.0

    def test_a_missing_arm_or_direction_is_an_empty_text_and_anything_is_turned_into_text(self):
        movement = Movement.from_model_item({"degrees": 1})
        assert movement.arm == "" and movement.direction == ""
        assert Movement.from_model_item({
            "arm": 5,
            "degrees": 1,
            "direction": None,
        }).direction == "None"


class TestR4ToolAnswer:
    def test_a_success_and_a_failure(self):
        assert ToolAnswer.success("ok") == ToolAnswer(
            "ok",
            False,
        ) and ToolAnswer.failure("bad").is_error is True

    def test_an_error_answer_may_be_empty(self):
        assert ToolAnswer.failure("").text == ""

    @pytest.mark.parametrize("text, flag", [(None, False), (1, False), ("x", 1), ("x", None)])
    def test_the_types_are_checked(self, text, flag):
        with pytest.raises(InvalidValue):
            ToolAnswer(text, flag)


class TestR5RequestForAStep:
    def _intent(self):
        return Intent.of("information_request", [], 0.9)

    def test_the_sampling_is_the_one_of_the_old_runner(self):
        model = SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE)
        request = Request.for_step(
            self._intent(),
            model,
            Message(Role.SYSTEM, "rules"),
            Message(Role.USER, "hi"),
        )
        assert (STEP_TEMPERATURE, STEP_MAX_TOKENS) == (1.0, 10000)
        assert request.temperature.value == 1.0 and request.max_tokens.value == 10000
        assert request.top_p is None and request.seed is None and request.reasoning is None and request.tools == () and request.response_format is None


class TestR6ResponseToDictIsTheSectionsOnly:
    FULL = {
        "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
        "user_goal": {"summary": "s", "expected_outcome": "o", "agent_response": "r"},
        "task_category": {"domain": "data", "type": "analysis", "complexity": "low"},
        "actions": [{"id": "a1", "description": "d", "action_type": "analysis"}],
        "missing_information": [{"field": "f", "why_needed": "w", "blocking": True}],
        "constraints": {
            "tone": "neutral",
            "length": "short",
            "language": "en",
            "format": "plain_text",
        },
        "safety_and_validation": {"requires_confirmation": False, "sensitive": False},
        "next_step": {"ready_to_execute": True, "status": "proceed", "recommended_action": "go"},
        "mcp_routing": {"required_servers": ["dynamics_microservice"]},
    }

    def test_every_section_is_there_and_the_usage_the_text_and_the_raw_answer_are_not(self):
        response = Response.from_model_json(self.FULL, USAGE)
        response_dict = response.to_dict()
        assert set(response_dict) == set(self.FULL)
        assert response.tokens_usage is not None and response.raw is not None
        assert not {"tokens_usage", "raw", "text"} & set(response_dict)

    def test_it_can_be_sent_back_as_inputs(self):
        response_dict = Response.from_model_json(self.FULL, USAGE).to_dict()
        assert Response.from_sections(response_dict).to_dict() == response_dict
