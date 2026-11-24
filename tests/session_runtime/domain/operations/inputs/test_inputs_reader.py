"""T-10.11: what a client sends in `inputs` (the cases of `old/application/runtime/profile/inputs.py` and `test_profile_api.py`)."""
import pytest

from session_runtime.domain.operations.inputs.inputs_reader import InputsReader
from engine.domain.base_objects.profile.errors.inputs_error import INVALID_INPUT, MISSING_INPUT, InputsError
from tests.application.engine.flow.helpers import TRIAGE, ok
from tests.application.engine.session.helpers import CONFIG

SECTIONS = ok(**TRIAGE).to_dict()


def _read(profile, inputs):
    return InputsReader().read(CONFIG.profiles[profile], inputs)


def test_a_profile_with_no_inputs_takes_none_and_none_is_fine():
    assert _read("special", None) == {} and _read("special", {}) == {}


def test_the_structured_parts_are_read_like_a_model_answer_into_domain_objects():
    values = _read(
        "chat",
        {"user_goal": SECTIONS["user_goal"], "task_category": SECTIONS["task_category"]},
    )
    assert values["user_goal"].summary.value == "s" and values["task_category"].domain.value == "data" and set(values) == {
        "user_goal",
        "task_category",
    }


def test_a_required_input_that_is_missing_is_refused_by_name_before_any_model_is_called():
    with pytest.raises(InputsError) as raised:
        _read("chat", {"user_goal": SECTIONS["user_goal"]})
    assert raised.value.code == MISSING_INPUT and "task_category" in str(raised.value)


def test_an_input_the_profile_does_not_take_is_refused_by_name():
    with pytest.raises(InputsError) as raised:
        _read(
            "chat",
            {
                **{section_name: SECTIONS[section_name] for section_name in (
                    "user_goal",
                    "task_category",
                )},
                "actions": [],
            },
        )
    assert raised.value.code == INVALID_INPUT and "actions" in str(raised.value)


def test_an_input_that_is_not_valid_is_refused_without_repeating_what_the_client_sent():
    bad = {
        "user_goal": {"summary": "   ", "expected_outcome": "SECRET-TEXT-OF-THE-CLIENT"},
        "task_category": SECTIONS["task_category"],
    }
    with pytest.raises(InputsError) as raised:
        _read("chat", bad)
    assert raised.value.code == INVALID_INPUT and "SECRET-TEXT-OF-THE-CLIENT" not in str(raised.value) and "InvalidValue" in str(raised.value)


def test_a_part_that_is_not_an_object_is_refused():
    with pytest.raises(InputsError) as raised:
        _read("chat", {"user_goal": "just text", "task_category": SECTIONS["task_category"]})
    assert raised.value.code == INVALID_INPUT


def test_a_plain_input_must_have_the_right_type():
    assert _read(
        "gesture",
        {"reply": "hello", "speech_seconds": 2.5},
    ) == {
        "reply": "hello",
        "speech_seconds": 2.5,
    }
    assert _read(
        "gesture",
        {"reply": "hello", "speech_seconds": 3},
    ) == {
        "reply": "hello",
        "speech_seconds": 3,
    }
    for bad in (
        {"reply": 5},
        {"reply": "x", "speech_seconds": "long"},
        {"reply": "x", "speech_seconds": True},
        {"reply": True},
    ):
        with pytest.raises(InputsError) as raised:
            _read("gesture", bad)
        assert raised.value.code == INVALID_INPUT


def test_the_internal_parts_of_a_response_are_dropped_not_refused():
    values = _read(
        "chat",
        {
            **{section_name: SECTIONS[section_name] for section_name in (
                "user_goal",
                "task_category",
            )},
            "tokens_usage": {"total_tokens": 1},
            "raw": {"x": 1},
            "text": "hi",
        },
    )
    assert set(values) == {"user_goal", "task_category"}


def test_the_values_the_message_carries_are_never_in_the_error():
    with pytest.raises(InputsError) as raised:
        _read("gesture", {"reply": 12345678})
    assert "12345678" not in str(raised.value) and "SECRET" not in str(raised.value)
