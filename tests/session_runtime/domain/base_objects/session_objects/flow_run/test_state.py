"""T-09.6: the state a flow carries (base_objects/flow/entities): FlowState, MotionFlowState, ExpressionFlowState, PausedRun, FlowResult. The state classes are
plain working data with the rules that belong to the state; and `config/state_fields.json`, the closed catalog of what a step may read and write, must be equal to their fields (it was a test of the old code too)."""
import dataclasses
import json
import os

import pytest

from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from session_runtime.domain.base_objects.session_objects.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import Emotion
from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import Intensity
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW

CLASSES = {
    "FlowState": FlowState,
    "MotionFlowState": MotionFlowState,
    "ExpressionFlowState": ExpressionFlowState,
}


class TestFlowState:
    def test_it_starts_with_the_message_and_nothing_else(self):
        state = FlowState(message="hello")
        assert state.message == "hello" and state.history == [] and state.answers == []
        assert all(getattr(state, name) is None for name in (
            "intent",
            "user_goal",
            "mcp_routing",
            "task_category",
            "actions",
            "missing_information",
            "constraints",
            "safety_and_validation",
            "next_step",
        ))

    def test_its_rules_are_its_methods_and_the_two_subclasses_add_only_a_cast(self):
        """The things the old FlowState did besides holding data are its methods (they were helper files for a while); a rule that needs other objects too
        is a function of flow/helpers, not here."""
        def own(cls):
            fields_of = {field.name for field in dataclasses.fields(cls)}
            return {name for name in vars(cls) if not name.startswith("_") and name not in fields_of}

        assert own(FlowState) == {
            "load_from",
            "as_response",
            "take_over",
            "needs_user_input",
            "needs_confirmation",
            "next_step_says_retry",
            "requires_confirmation",
            "confirm",
            "items_to_ask",
            "take_inputs",
            "history_as_dicts",
            "answers_as_dicts",
            "add_answer",
            "message_with_history",
            "final_text",
        }
        assert own(MotionFlowState) == {"cast"} and own(ExpressionFlowState) == {"cast"}

    def test_two_states_do_not_share_their_lists(self):
        first, second = FlowState(message="a"), FlowState(message="b")
        first.history.append(None)
        first.answers.append(("q", "a"))
        assert second.history == [] and second.answers == []

    def test_it_is_working_data_the_steps_change(self):
        state = FlowState(message="a")
        state.message = "b"
        assert state.message == "b"


class TestMotionFlowState:
    def test_it_is_a_flow_state_with_the_movement_sequence(self):
        state = MotionFlowState(message="move the left arm")
        assert isinstance(
            state,
            FlowState,
        ) and state.motion_requested is False and state.movements == [] and state.motion_rejection is None
        assert state.spoken_reply == "" and state.speak_movements is True

    def test_its_movements_are_its_own(self):
        first, second = MotionFlowState(message="a"), MotionFlowState(message="b")
        first.movements.append(Movement("left", 90))
        assert second.movements == []


class TestExpressionFlowState:
    def test_it_is_a_flow_state_with_the_exchange_the_emotion_and_the_gesture(self):
        state = ExpressionFlowState(message="hi", reply="hello")
        assert isinstance(
            state,
            FlowState,
        ) and state.reply == "hello" and state.speech_seconds == 0.0
        assert state.emotion is Emotion.CALM and state.intensity == Intensity(3) and state.improvised == [] and state.movements == []

    def test_its_lists_are_its_own(self):
        first, second = ExpressionFlowState(message="a"), ExpressionFlowState(message="b")
        first.improvised.append(Movement("left", 10))
        first.movements.append(Movement("right", 10))
        assert second.improvised == [] and second.movements == []


class TestPausedRunAndFlowResult:
    def test_a_paused_run_keeps_what_is_needed_to_continue(self):
        state = FlowState(message="a")
        run = PausedRun(state, 1, PauseKind.INPUT, "Which city?", ["city"], "special")
        assert run.state is state and run.step_index == 1 and run.kind is PauseKind.INPUT and run.question == "Which city?"
        assert run.requested_items == ["city"] and run.flow == "special"

    def test_its_requested_items_are_its_own(self):
        first, second = PausedRun(
            FlowState(message="a"),
            0,
            PauseKind.INPUT,
            "q",
        ), PausedRun(
            FlowState(message="b"),
            0,
            PauseKind.INPUT,
            "q",
        )
        first.requested_items.append("x")
        assert second.requested_items == [] and second.flow == ""

    def test_a_result_is_a_reply_and_nothing_else_by_default(self):
        flow_result = FlowResult(reply="hello")
        assert flow_result.reply == "hello" and flow_result.paused is None and flow_result.movements == () and flow_result.flow == "" and flow_result.state is None
        assert flow_result.ended_early is False and flow_result.gesture is False

    def test_a_result_can_carry_the_movements_the_run_that_waits_and_the_flow(self):
        run = PausedRun(
            FlowState(message="a"),
            0,
            PauseKind.CONFIRMATION,
            "Sure?",
        )
        flow_result = FlowResult(
            reply="Sure?",
            paused=run,
            movements=(Movement("left", 45),),
            flow="movement",
            gesture=True,
        )
        assert flow_result.paused is run and flow_result.movements == (Movement(
            "left",
            45,
        ),) and flow_result.flow == "movement" and flow_result.gesture is True


def _catalog():
    with open(
        os.path.join(
            str(RESOURCES_VIEW),
            "config",
            "state_fields.json",
        ),
        encoding="utf-8",
    ) as handle:
        return json.load(handle)["fields"]


class TestTheCatalogOfStateFields:
    """`config/state_fields.json` is the closed list of fields a step may read and write. It must equal the fields of the state classes."""

    def test_it_lists_every_field_of_the_three_classes_and_no_other(self):
        in_classes = set()
        for state_class in CLASSES.values():
            for field in dataclasses.fields(state_class):
                in_classes.add(field.name)
        assert set(_catalog()) == in_classes

    @pytest.mark.parametrize(
        "name",
        sorted(_catalog()),
    )
    def test_each_field_says_which_classes_have_it(self, name):
        having = set()
        for class_name, state_class in CLASSES.items():
            field_names = set()
            for field in dataclasses.fields(state_class):
                field_names.add(field.name)
            if name in field_names:
                having.add(class_name)
        assert set(_catalog()[name]["states"]) == having

    def test_the_fields_that_exist_from_the_start_are_the_three_of_the_shared_state(self):
        assert {name for name, entry in _catalog().items() if entry.get("always")} == {
            "message",
            "history",
            "answers",
        }
