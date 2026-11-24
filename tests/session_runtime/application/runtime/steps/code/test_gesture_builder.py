"""T-10.7: the gesture builder step (the cases of `old/tests/test_expression.py` about the step; the rule is tested with `operations/gesture`)."""
import dataclasses

import pytest

from session_runtime.application.runtime.steps.code.gesture_builder import GestureBuilder
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import Emotion
from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import Intensity
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import MovementLimits
from tests.application.fakes import FakeSettings
from tests.application.engine.steps.code.helpers import Parts


def _state(emotion=Emotion.JOY, intensity=3, seconds=4.0, improvised=()):
    return ExpressionFlowState(
        message="m",
        reply="r",
        speech_seconds=seconds,
        emotion=emotion,
        intensity=Intensity(intensity),
        improvised=list(improvised),
    )


def _run(state, parts=None, **changes):
    parts = parts or Parts()
    if changes:
        context = dataclasses.replace(
            parts.context,
            **changes,
        )
    else:
        context = parts.context
    GestureBuilder(context).run(state)
    return state


def test_a_gesture_is_made_and_every_arm_ends_where_it_started():
    state = _run(_state())
    assert state.movements and all(isinstance(movement, Movement) for movement in state.movements)
    net = {}
    for movement in state.movements:
        if movement.direction == "forward":
            signed_degrees = abs(movement.degrees)
        else:
            signed_degrees = -abs(movement.degrees)
        net[movement.arm] = net.get(movement.arm, 0.0) + signed_degrees
    assert all(abs(total) < 1.0 for total in net.values())


def test_the_same_seed_gives_the_same_gesture():
    first = _run(
        _state(),
        Parts(settings=FakeSettings({"AI_AGENT_EXPRESSION_SEED": "7"})),
    ).movements
    second = _run(
        _state(),
        Parts(settings=FakeSettings({"AI_AGENT_EXPRESSION_SEED": "7"})),
    ).movements
    assert first == second


def test_the_seed_of_the_setting_is_given_to_the_random_port():
    parts = Parts(settings=FakeSettings({"AI_AGENT_EXPRESSION_SEED": "42"}))
    _run(
        _state(),
        parts,
    )
    assert parts.random.seeds == [42]


def test_without_a_seed_the_port_is_asked_for_a_free_generator():
    parts = Parts()
    _run(
        _state(),
        parts,
    )
    assert parts.random.seeds == [None]


def test_a_longer_speech_makes_a_longer_gesture():
    short = sum(abs(movement.degrees) for movement in _run(
        _state(seconds=1.0),
        Parts(settings=FakeSettings({"AI_AGENT_EXPRESSION_SEED": "1"})),
    ).movements)
    long = sum(abs(movement.degrees) for movement in _run(
        _state(seconds=30.0),
        Parts(settings=FakeSettings({"AI_AGENT_EXPRESSION_SEED": "1"})),
    ).movements)
    assert long >= short


def _gesture_with_a_head_movement(*arguments):
    gesture_class = type(
        "Gesture",
        (),
        {"movements": (Movement("head", 90.0, "forward"),)},
    )
    return gesture_class()


def test_a_gesture_the_validator_refuses_is_dropped_and_never_sent(monkeypatch):
    from session_runtime.application.runtime.steps.code import gesture_builder
    monkeypatch.setattr(
        gesture_builder,
        "build_gesture",
        _gesture_with_a_head_movement,
    )
    assert _run(_state()).movements == []


def test_the_improvised_movements_of_the_reader_may_be_part_of_the_gesture():
    improvised = [Movement("left", 20.0, "forward", 0.2)]
    state = _run(_state(improvised=improvised))
    assert state.movements


def test_the_builder_needs_the_random_port():
    with pytest.raises(ConfigError, match="random port"):
        GestureBuilder(dataclasses.replace(
            Parts().context,
            random=None,
        ))


def test_the_builder_needs_the_state_of_its_flow():
    with pytest.raises(TypeError):
        GestureBuilder(Parts().context).run(FlowState(message="m"))
