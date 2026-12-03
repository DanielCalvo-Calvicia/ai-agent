"""T-09.6: the rules that were inside the old FlowState and the old hooks and conditions: the ones that belong to the state are methods of `FlowState` (the files of `flow/helpers/` were folded into it),
the ones that need other objects are the functions of `flow/helpers/` (`new_state`, `result_builders`). The cases of
`test_strip_markup.py` that are about the final text of a flow are ported; the rest checks what the old class did, method by method."""
import pytest

from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.helpers.new_state import STATE_OF_STEP, new_state, state_class_for
from session_runtime.domain.base_objects.session_objects.flow_run.helpers.result_builders import (RESULT_BUILDERS, gesture_of_the_state, movements_of_the_state, nothing_to_say,
                                                              reply_of_the_state, result_builder)
from engine.domain.base_objects.flow.value_objects.pause_condition_name import PauseConditionName
from session_runtime.domain.operations.flow.pause_conditions import pause_condition_holds
from engine.domain.base_objects.llm.request.message import Message
from session_runtime.domain.base_objects.default_response import Response
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from session_runtime.domain.base_objects.default_response.safety_and_validation import SafetyAndValidation
from session_runtime.domain.base_objects.default_response.user_goal import UserGoal
from session_runtime.domain.base_objects.session_objects.movement import Movement

USAGE = {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3}
ANSWER = {
    "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
    "user_goal": {"summary": "s", "expected_outcome": "o"},
    "task_category": {"domain": "data", "type": "analysis", "complexity": "low"},
    "actions": [{"id": "a1", "description": "d", "action_type": "analysis"}],
    "next_step": {"ready_to_execute": True, "status": "proceed", "recommended_action": "go"},
}


def _state_with(status=None, **kwargs):
    state = FlowState(message="hello", **kwargs)
    if status:
        state.next_step = NextStep.of(status)
    return state


class TestLoadingAResponse:
    def test_a_response_gives_its_parts_to_the_state_and_the_state_gives_them_back(self):
        response = Response.from_model_json(ANSWER, USAGE)
        state = FlowState(message="hello")
        state.load_from(response)
        assert state.user_goal == response.user_goal and state.next_step == response.next_step and state.actions == response.actions
        assert state.as_response().to_dict() == response.to_dict()

    def test_only_the_nine_parts_of_the_response_travel_not_its_usage_or_text(self):
        state = FlowState(message="hello")
        state.load_from(Response.from_model_json("plain text", USAGE))
        assert state.as_response() == Response()

    def test_a_response_with_less_leaves_the_parts_it_has_not_empty_not_as_they_were(self):
        state = _state_with(
            "retry",
            user_goal=UserGoal.of("old", "old"),
        )
        state.load_from(Response.from_model_json(
            {"next_step": {"status": "proceed", "recommended_action": "go"}},
            USAGE,
        ))
        assert state.user_goal is None and state.next_step.status.value == "proceed"

    def test_taking_over_another_state_copies_every_field_of_the_shared_state(self):
        earlier = FlowState(
            message="earlier",
            history=[Message.of("user", "hi")],
            answers=[("q", "a")],
        )
        earlier.load_from(Response.from_model_json(ANSWER, USAGE))
        state = FlowState(message="new")
        state.take_over(earlier)
        assert state.message == "earlier" and state.history == earlier.history and state.answers == earlier.answers
        assert state.as_response().to_dict() == earlier.as_response().to_dict()


class TestConfirming:
    def test_after_a_yes_nothing_needs_confirmation_and_the_flow_goes_on(self):
        state = _state_with("awaiting_confirmation")
        state.safety_and_validation = SafetyAndValidation.of(True, True)
        state.confirm()
        assert state.safety_and_validation.requires_confirmation.value is False and state.safety_and_validation.sensitive.value is True
        assert state.next_step.status.value == "proceed" and state.next_step.ready_to_execute.value is True
        assert state.next_step.recommended_action is None and state.next_step.blocking_reason is None and state.next_step.requested_user_input is None

    def test_a_state_with_no_safety_verdict_gets_one_that_is_not_sensitive(self):
        state = FlowState(message="hello")
        state.confirm()
        assert state.safety_and_validation.to_dict() == {
            "sensitive": False,
            "requires_confirmation": False,
        }

    def test_after_confirming_the_state_no_longer_asks(self):
        state = _state_with("awaiting_confirmation")
        state.confirm()
        assert not state.needs_user_input() and not state.needs_confirmation()


class TestPauseRules:
    @pytest.mark.parametrize(
        "status, user_input, confirmation, retry",
        [
            ("proceed", False, False, False),
            ("complete", False, False, False),
            ("awaiting_user_input", True, False, False),
            ("awaiting_confirmation", True, True, False),
            ("retry", False, False, True),
            ("error", False, False, True),
        ],
    )
    def test_what_each_status_means_for_the_flow(self, status, user_input, confirmation, retry):
        state = _state_with(status)
        assert (
            state.needs_user_input(),
            state.needs_confirmation(),
            state.next_step_says_retry(),
        ) == (
            user_input,
            confirmation,
            retry,
        )

    def test_a_state_with_no_next_step_asks_for_nothing(self):
        state = FlowState(message="hello")
        assert not state.needs_user_input() and not state.needs_confirmation() and not state.next_step_says_retry() and not state.requires_confirmation()

    def test_the_safety_verdict_says_whether_the_user_must_agree(self):
        state = FlowState(
            message="hello",
            safety_and_validation=SafetyAndValidation.of(False, True),
        )
        assert state.requires_confirmation()
        state.safety_and_validation = SafetyAndValidation.of(True, False)
        assert not state.requires_confirmation()


class TestConditions:
    def test_the_only_condition_is_needs_user_input_and_it_is_that_rule(self):
        assert list(PauseConditionName) == [PauseConditionName.NEEDS_USER_INPUT]
        state = _state_with("awaiting_confirmation")
        assert pause_condition_holds(
            PauseConditionName.NEEDS_USER_INPUT,
            state,
        ) is state.needs_user_input()

    def test_a_flow_pauses_when_the_condition_holds(self):
        assert pause_condition_holds(
            PauseConditionName.NEEDS_USER_INPUT,
            _state_with("awaiting_user_input"),
        )
        assert not pause_condition_holds(
            PauseConditionName.NEEDS_USER_INPUT,
            _state_with("proceed"),
        )


class TestThePromptText:
    def test_with_no_history_and_no_answers_it_is_the_message(self):
        assert FlowState(message="How are my orders?").message_with_history() == "How are my orders?"

    def test_the_earlier_turns_go_before_the_message(self):
        state = FlowState(
            message="and the second one?",
            history=[Message.of("user", "my orders"), Message.of("assistant", "you have three")],
        )
        assert state.message_with_history() == (
            "Conversation so far:\nuser: my orders\nassistant: you have three\n\nCurrent user message:\nand the second one?")

    def test_the_answers_the_user_gave_go_after_it(self):
        state = FlowState(message="move my arm", answers=[("Which arm?", "the left one")])
        assert state.message_with_history() == "move my arm\n\nInformation the user gave when asked:\n- Asked: Which arm? Answer: the left one"

    def test_with_both_the_history_comes_first_and_the_answers_last(self):
        state = FlowState(
            message="m",
            history=[Message.of("user", "h")],
            answers=[("q", "a")],
        )
        text = state.message_with_history()
        assert text.index("Conversation so far") < text.index("Current user message") < text.index("Information the user gave")

    def test_the_turns_and_the_answers_as_the_steps_are_told_them(self):
        state = FlowState(
            message="m",
            history=[Message.of("user", "h"), Message.of("assistant", "r")],
        )
        state.add_answer("Which arm?", "left")
        assert state.history_as_dicts() == [
            {"role": "user", "content": "h"},
            {"role": "assistant", "content": "r"},
        ]
        assert state.answers_as_dicts() == [{
            "question": "Which arm?",
            "answer": "left",
        }] and state.answers == [(
            "Which arm?",
            "left",
        )]


# Stray model markup (a closing parameter tag seen once on Claude) must never reach the reply, which is spoken aloud. The tags are built from pieces so
# that this file holds no literal markup. Ported from old/tests/test_strip_markup.py.
END_PARAMETER = "<" + "/parameter>"


class TestTheFinalText:
    def test_it_is_the_agent_response_the_last_step_wrote(self):
        assert FlowState(
            message="hi",
            user_goal=UserGoal.of("s", "o", "You have 17 orders."),
        ).final_text() == "You have 17 orders."

    def test_it_never_falls_back_to_the_expected_outcome(self):
        state = FlowState(
            message="hi",
            user_goal=UserGoal.of("s", "The user hears the order count."),
        )
        assert state.final_text() == ""

    def test_it_ignores_the_expected_outcome_when_the_agent_response_is_there(self):
        state = FlowState(
            message="hi",
            user_goal=UserGoal.of("s", "The user hears the order count.", "You have 17 orders."),
        )
        assert state.final_text() == "You have 17 orders."

    def test_the_final_text_of_a_flow_has_no_stray_markup(self):
        state = FlowState(
            message="hi",
            user_goal=UserGoal.of("s", "o", "Seventeen orders." + END_PARAMETER),
        )
        assert state.final_text() == "Seventeen orders."

    def test_the_final_text_is_empty_without_a_goal(self):
        assert FlowState(message="hi").final_text() == ""


def _motion(**changes):
    state = MotionFlowState(message="move my arm")
    for name, field_value in changes.items():
        setattr(state, name, field_value)
    return state


class TestTheResultOfAFlow:
    def test_the_final_text_is_the_default_result(self):
        state_result = reply_of_the_state(FlowState(
            message="hi",
            user_goal=UserGoal.of("s", "o", "Done."),
        ))
        assert state_result == FlowResult(reply="Done.") and result_builder("editor_in_chief") is reply_of_the_state and result_builder(None) is reply_of_the_state

    def test_identification_only_classifies_and_says_nothing(self):
        assert nothing_to_say(FlowState(
            message="hi",
            user_goal=UserGoal.of("s", "o"),
        )).reply == "" and result_builder("triage_specialist") is nothing_to_say

    def test_a_refusal_is_always_said(self):
        for speak in (True, False):
            state = _motion(
                movements=[Movement("left", 90)],
                motion_rejection="That is too many movements.",
                spoken_reply="Moving.",
                speak_movements=speak,
            )
            assert movements_of_the_state(state).reply == "That is too many movements."

    def test_a_movement_that_goes_ahead_is_announced_only_when_the_client_wants_it(self):
        moves = [Movement("left", 90)]
        assert movements_of_the_state(_motion(
            movements=moves,
            spoken_reply="Moving.",
            speak_movements=True,
        )) == FlowResult(
            reply="Moving.",
            movements=tuple(moves),
        )
        assert movements_of_the_state(_motion(
            movements=moves,
            spoken_reply="Moving.",
            speak_movements=False,
        )) == FlowResult(
            reply="",
            movements=tuple(moves),
        )

    def test_when_nothing_moves_and_nothing_was_refused_the_line_of_the_planner_is_said(self):
        assert movements_of_the_state(_motion(
            spoken_reply="That was not a movement.",
            speak_movements=False,
        )).reply == "That was not a movement."

    def test_the_gesture_comes_with_no_reply_and_is_marked(self):
        state = ExpressionFlowState(message="hi", reply="hello")
        state.movements = [Movement("left", 30)]
        assert gesture_of_the_state(state) == FlowResult(
            reply="",
            movements=(Movement("left", 30),),
            gesture=True,
        )

    def test_the_builder_of_each_result_step(self):
        assert RESULT_BUILDERS == {
            "triage_specialist": nothing_to_say,
            "motion_validator": movements_of_the_state,
            "gesture_builder": gesture_of_the_state,
        }

    def test_a_state_of_the_wrong_kind_is_a_wiring_mistake(self):
        with pytest.raises(TypeError, match="needs a MotionFlowState, got FlowState"):
            movements_of_the_state(FlowState(message="hi"))
        with pytest.raises(TypeError, match="needs an ExpressionFlowState, got FlowState"):
            gesture_of_the_state(FlowState(message="hi"))
        with pytest.raises(TypeError, match="needs a MotionFlowState, got ExpressionFlowState"):
            MotionFlowState.cast(ExpressionFlowState(message="hi"))
        assert MotionFlowState.cast(_motion()) is not None and ExpressionFlowState.cast(ExpressionFlowState(message="hi")) is not None


class TestTheStateAFlowStartsWith:
    def test_a_flow_with_the_motion_planner_starts_a_motion_state_and_one_with_the_emotion_reader_an_expression_state(self):
        assert STATE_OF_STEP == {
            "motion_planner": MotionFlowState,
            "emotion_reader": ExpressionFlowState,
        }
        assert state_class_for(["motion_planner", "motion_validator"]) is MotionFlowState
        assert state_class_for(["emotion_reader", "gesture_builder"]) is ExpressionFlowState

    def test_any_other_flow_starts_the_shared_state(self):
        assert state_class_for([
            "draft_writer",
            "editor_in_chief",
        ]) is FlowState and state_class_for([]) is FlowState

    def test_the_new_state_has_the_message_and_the_earlier_turns(self):
        history = [Message.of("user", "hi")]
        state = new_state(["motion_planner"], "move my arm", history)
        assert isinstance(
            state,
            MotionFlowState,
        ) and state.message == "move my arm" and state.history == history
