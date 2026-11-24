"""T-10.6: what each step writes from its answer (the cases of `old/tests/test_expression.py` for the emotion reader and `test_motion_flow.py` for the planner)."""
import math

import pytest

from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.domain.operations.flow.emotion_result import MAX_IMPROVISED, emotion_result
from session_runtime.domain.operations.flow.load_from_response import load_from_response
from session_runtime.domain.operations.flow.motion_plan_result import motion_plan_result
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from session_runtime.domain.base_objects.session_objects.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import DEFAULT_EMOTION, Emotion
from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import DEFAULT_INTENSITY, Intensity
from tests.application.engine.steps.helpers import ANSWER, USAGE, response


def _raw(**fields):
    return Response(
        raw=fields,
        next_step=NextStep.of("proceed"),
    )


def test_the_triage_answer_starts_the_state():
    state = FlowState(message="m")
    load_from_response(
        state,
        response(),
    )
    assert state.intent.primary.value == "information_request" and state.user_goal.summary.value == "the summary" and state.next_step.status.value == "proceed"
    assert state.actions[0].id.value == "a1" and state.constraints is not None and state.safety_and_validation is not None


# ---- the motion planner ---------------------------------------------------------------------------------------------------------------

def test_the_motion_plan_is_kept_as_the_planner_wrote_it():
    state = MotionFlowState(message="m")
    motion_plan_result(
        state,
        _raw(
            is_motion_request=True,
            spoken_reply="Moving my arm.",
            movements=[{"arm": "left", "degrees": 90, "direction": "forward"}],
        ),
    )
    assert state.motion_requested is True and state.spoken_reply == "Moving my arm." and state.movements == [Movement(
        "left",
        90.0,
        "forward",
    )]
    assert state.next_step.status.value == "proceed"


def test_a_message_that_was_not_a_movement_has_nothing_to_move():
    state = MotionFlowState(message="m")
    motion_plan_result(
        state,
        _raw(is_motion_request=False, movements=[], spoken_reply=None),
    )
    assert state.motion_requested is False and state.movements == [] and state.spoken_reply == ""


def test_a_movement_the_planner_wrote_badly_is_kept_so_the_validator_can_refuse_it_in_words():
    state = MotionFlowState(message="m")
    motion_plan_result(
        state,
        _raw(
            is_motion_request=True,
            movements=[
                {"arm": "left", "degrees": "a lot", "direction": "up"},
                {"arm": "right"},
                "junk",
                5,
            ],
        ),
    )
    assert len(state.movements) == 2 and math.isnan(state.movements[0].degrees) and state.movements[0].direction == "up" and math.isnan(state.movements[1].degrees)


def test_a_plan_with_no_raw_answer_is_no_request():
    state = MotionFlowState(message="m")
    motion_plan_result(
        state,
        Response(text="plain"),
    )
    assert state.motion_requested is False and state.movements == [] and state.next_step is None


def test_the_motion_planner_needs_the_state_of_its_flow():
    with pytest.raises(TypeError):
        motion_plan_result(
            FlowState(message="m"),
            _raw(),
        )


# ---- the emotion reader ---------------------------------------------------------------------------------------------------------------

def test_the_emotion_and_its_intensity_are_read():
    state = ExpressionFlowState(message="m", reply="r")
    emotion_result(
        state,
        _raw(emotion="Joy", intensity=4, improvised=[]),
    )
    assert state.emotion is Emotion.JOY and state.intensity == Intensity(4) and state.improvised == []


@pytest.mark.parametrize("emotion", [None, "", "furious", 5, "  "])
def test_an_emotion_that_is_not_one_of_the_eight_is_the_default(emotion):
    state = ExpressionFlowState(message="m", reply="r")
    emotion_result(
        state,
        _raw(emotion=emotion, intensity=2),
    )
    assert state.emotion is DEFAULT_EMOTION


@pytest.mark.parametrize("intensity", [None, "strong", 0, 6, -1, [], "9"])
def test_an_intensity_that_is_not_one_to_five_is_the_default(intensity):
    state = ExpressionFlowState(message="m", reply="r")
    emotion_result(
        state,
        _raw(emotion="joy", intensity=intensity),
    )
    assert state.intensity == DEFAULT_INTENSITY


def test_an_intensity_written_as_a_text_of_a_number_is_read():
    state = ExpressionFlowState(message="m", reply="r")
    emotion_result(
        state,
        _raw(emotion="calm", intensity="2"),
    )
    assert state.intensity == Intensity(2)


def test_only_the_first_three_improvised_movements_are_kept_and_what_is_not_an_object_is_dropped():
    state = ExpressionFlowState(message="m", reply="r")
    items = [
        {"arm": "left", "degrees": 10, "direction": "forward"},
        "junk",
        {"arm": "right", "degrees": 20, "direction": "reverse"},
    ] + [{
        "arm": "left",
        "degrees": degrees_number,
        "direction": "forward",
    } for degrees_number in (
        30,
        40,
        50,
    )]
    emotion_result(
        state,
        _raw(emotion="joy", intensity=3, improvised=items),
    )
    assert MAX_IMPROVISED == 3 and [improvised_move.degrees for improvised_move in state.improvised] == [
        10.0,
        20.0,
        30.0,
    ]


def test_the_emotion_reader_needs_the_state_of_its_flow():
    with pytest.raises(TypeError):
        emotion_result(
            FlowState(message="m"),
            _raw(),
        )
