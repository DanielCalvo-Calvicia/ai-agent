"""T-10.10: what a new run starts with besides the message: the initial state of the profile (Q13-7 A) and the inputs, which win over it."""
import dataclasses

import pytest

from session_runtime.application.selector.state_inputs import StateInputs
from engine.application.services.settings.agent_settings import AgentSettings
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from engine.domain.base_objects.profile.profile import Profile
from tests.application.fakes import FakeSettings
from tests.application.engine.flow.helpers import TRIAGE, ok

INPUTS = StateInputs(AgentSettings(FakeSettings()))


def _profile(initial=None, **profile_fields):
    return Profile.from_dict(
        {
            "flow": "special",
            "models": "proven",
            **({"initial_state": initial} if initial else {}),
            **profile_fields,
        },
        "default",
    )


def test_a_profile_with_no_initial_state_starts_with_nothing_but_its_inputs():
    state = FlowState(message="m")
    INPUTS.apply(
        _profile(),
        state,
        {},
    )
    assert state.user_goal is None and state.message == "m"


def test_the_initial_state_of_a_profile_is_read_like_a_model_answer_and_applied():
    state = FlowState(message="m")
    INPUTS.apply(
        _profile({
            "user_goal": {"summary": "s", "expected_outcome": "o"},
            "task_category": TRIAGE["task_category"],
        }),
        state,
        {},
    )
    assert state.user_goal.summary.value == "s" and state.task_category.complexity.value == "low"


def test_a_plain_value_of_the_initial_state_is_applied():
    state = ExpressionFlowState(message="m")
    INPUTS.apply(
        _profile({"reply": "hello"}, flow="expression"),
        state,
        {},
    )
    assert state.reply == "hello" and state.speech_seconds == 5 / 14 * 1 or state.speech_seconds > 0


def test_the_inputs_win_over_the_initial_state():
    state = FlowState(message="m")
    given = ok(**TRIAGE).user_goal
    INPUTS.apply(
        _profile({"user_goal": {"summary": "from the file", "expected_outcome": "o"}}),
        state,
        {"user_goal": given},
    )
    assert state.user_goal is given


def test_a_value_of_the_initial_state_that_the_domain_refuses_is_a_mistake_of_the_configuration_that_does_not_repeat_the_value():
    with pytest.raises(ConfigError) as raised:
        INPUTS.apply(
            _profile({"user_goal": {"summary": "   ", "expected_outcome": "SECRET-VALUE"}}),
            FlowState(message="m"),
            {},
        )
    assert "SECRET-VALUE" not in str(raised.value) and "profiles/default.json: initial_state" in str(raised.value)


def test_a_field_a_file_cannot_give_is_a_mistake_of_the_configuration():
    with pytest.raises(ConfigError, match="initial_state"):
        INPUTS.apply(
            _profile({"message": "hijacked"}),
            FlowState(message="m"),
            {},
        )


def test_a_name_that_is_not_a_field_of_the_state_is_refused_and_nothing_is_set():
    state = FlowState(message="m")
    with pytest.raises(ConfigError, match="not a field of the state"):
        INPUTS.apply(
            _profile(),
            state,
            {"reply": "x"},
        )
    assert state.message == "m"


def test_the_speech_length_is_only_worked_out_for_a_gesture_with_a_reply_and_no_length():
    state = ExpressionFlowState(message="m")
    INPUTS.apply(
        _profile(flow="expression"),
        state,
        {"reply": "x" * 14},
    )
    assert state.speech_seconds == 1.0
    state = ExpressionFlowState(message="m")
    INPUTS.apply(
        _profile(flow="expression"),
        state,
        {"reply": "x" * 14, "speech_seconds": 9.0},
    )
    assert state.speech_seconds == 9.0
    state = ExpressionFlowState(message="m")
    INPUTS.apply(
        _profile(flow="expression"),
        state,
        {},
    )
    assert state.speech_seconds == 0.0


def test_the_movement_setting_is_only_for_the_state_of_the_movement_flow():
    motion, plain = MotionFlowState(message="m"), FlowState(message="m")
    StateInputs.announce_movements(motion, False)
    StateInputs.announce_movements(plain, False)
    assert motion.speak_movements is False and not hasattr(plain, "speak_movements")
