"""T-10.6: how what a step knows becomes what a model reads (Q13-4 A): text as it is, anything else as the JSON of its plain data."""
import json
import math
from dataclasses import dataclass

import pytest

from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels
from session_runtime.domain.base_objects.session_objects.movement import Movement
from tests.support.steps import full_state

TEXT = ModelInputText()


def test_a_text_is_sent_as_it_is():
    assert TEXT.of("Conversation so far:\nuser: hi\n\nCurrent user message:\nhello") == "Conversation so far:\nuser: hi\n\nCurrent user message:\nhello"
    assert TEXT.of("") == ""


def test_a_dictionary_is_json_with_the_keys_in_the_order_the_step_gave_and_the_accents_kept():
    assert TEXT.of({"b": 1, "a": "caf\u00e9"}) == '{"b": 1, "a": "caf\u00e9"}'


def test_an_object_is_written_by_its_to_dict_never_by_its_repr():
    state = full_state()
    text = TEXT.of({
        "user_goal": state.user_goal,
        "task_category": state.task_category,
        "next_step": state.next_step,
    })
    decoded = json.loads(text)
    assert decoded["user_goal"] == {
        "summary": "the summary",
        "expected_outcome": "the outcome",
        "agent_response": "",
    }
    assert decoded["task_category"] == {"domain": "data", "type": "analysis", "complexity": "low"}
    assert decoded["next_step"]["status"] == "proceed"
    for old_repr in ("UserGoal(", "Summary(", "value=", "<", "Domains"):
        assert old_repr not in text


def test_a_list_of_objects_and_none_and_numbers_and_booleans():
    state = full_state()
    decoded = json.loads(TEXT.of({
        "actions": state.actions,
        "missing": None,
        "n": 3,
        "x": 1.5,
        "flag": True,
    }))
    assert decoded["actions"][0]["id"] == "a1" and decoded["missing"] is None and decoded["n"] == 3 and decoded["x"] == 1.5 and decoded["flag"] is True


def test_an_enum_is_its_value_and_a_tuple_or_a_set_is_a_list():
    assert json.loads(TEXT.of({
        "model": GoogleModels.GEMINI_3_1_FLASH_LITE,
        "t": (1, 2),
        "s": {3},
    })) == {
        "model": "gemini-3.1-flash-lite",
        "t": [1, 2],
        "s": [3],
    }


def test_a_dataclass_with_no_to_dict_is_its_fields():
    assert json.loads(TEXT.of([Movement(
        "left",
        90.0,
        "forward",
    )])) == [{
        "arm": "left",
        "degrees": 90.0,
        "direction": "forward",
        "pause_seconds": 0.0,
    }]


def test_a_value_that_cannot_be_written_is_an_error_not_a_guess():
    class Strange:
        pass

    with pytest.raises(TypeError, match="Strange"):
        TEXT.of({"x": Strange()})


def test_a_key_that_is_not_text_becomes_text():
    assert json.loads(TEXT.of({1: "a"})) == {"1": "a"}


def test_the_same_data_gives_the_same_text_every_time():
    state = full_state()
    assert TEXT.of({"user_goal": state.user_goal}) == TEXT.of({"user_goal": state.user_goal})


def test_a_nan_degrees_is_written_so_the_text_still_reads():
    assert "NaN" in TEXT.of([Movement("left", math.nan, "forward")])
