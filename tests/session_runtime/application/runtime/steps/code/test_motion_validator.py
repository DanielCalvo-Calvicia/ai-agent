"""T-10.7: the motion validator step (the cases of `TestValidator` of `old/tests/test_motion_flow.py`; the rule is tested with `operations/movement`)."""
import dataclasses
import math

import pytest

from session_runtime.application.runtime.steps.code.motion_validator import MotionValidator
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from session_runtime.domain.base_objects.session_objects.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import MovementLimits
from session_runtime.domain.operations.movement import refusal_texts
from tests.application.engine.steps.code.helpers import Parts


def _run(requested, movements, limits=None):
    parts = Parts()
    if limits is None:
        context = parts.context
    else:
        context = dataclasses.replace(
            parts.context,
            limits=limits,
        )
    state = MotionFlowState(
        message="m",
        motion_requested=requested,
        movements=list(movements),
    )
    MotionValidator(context).run(state)
    return state


def test_a_message_that_asked_for_no_movement_passes_with_nothing_to_move():
    state = _run(
        False,
        [Movement("left", 90.0, "forward")],
    )
    assert state.movements == [] and state.motion_rejection is None


def test_a_good_sequence_is_kept_as_it_is():
    sequence = [Movement("left", 90.0, "forward"), Movement("right", 45.0, "reverse")]
    state = _run(True, sequence)
    assert state.movements == sequence and state.motion_rejection is None


def test_a_request_with_no_movement_is_refused_in_words():
    assert _run(True, []).motion_rejection == refusal_texts.NO_MOVEMENT_UNDERSTOOD


@pytest.mark.parametrize(
    "movement, text",
    [
        (Movement("head", 90.0, "forward"), refusal_texts.UNKNOWN_ARM),
        (Movement("left", 90.0, "up"), refusal_texts.UNKNOWN_DIRECTION),
        (Movement("left", math.nan, "forward"), refusal_texts.NOT_A_NUMBER),
        (Movement("left", 0.0, "forward"), refusal_texts.ZERO_DEGREES),
        (Movement("left", -30.0, "reverse"), refusal_texts.CONTRADICTORY),
    ],
)
def test_one_bad_movement_refuses_the_whole_sequence(movement, text):
    state = _run(
        True,
        [Movement("right", 10.0, "forward"), movement],
    )
    assert state.movements == [] and state.motion_rejection == text


def test_the_limits_are_the_ones_of_the_context():
    state = _run(
        True,
        [Movement("left", 100.0, "forward")],
        MovementLimits(max_degrees_per_movement=90),
    )
    assert state.movements == [] and "90" in state.motion_rejection


def test_the_validator_needs_the_state_of_its_flow():
    with pytest.raises(TypeError):
        MotionValidator(Parts().context).run(FlowState(message="m"))
