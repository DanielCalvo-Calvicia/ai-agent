"""T-12.12 and T-12.16: the runtime reads the answer of a model, as its own plain data, as its default `Response`."""
import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.application.mappers.outbound.model.default_response_mapper import default_response_of

GOAL = {"summary": "s", "expected_outcome": "o"}


def test_a_text_becomes_the_text_of_a_response_with_its_tokens():
    response = default_response_of(
        ModelAnswerDTO(
            text="hi",
            prompt_tokens=1,
            completion_tokens=2,
            total_tokens=3,
        ),
    )
    assert response.text == "hi" and response.raw is None and response.tokens_usage.total_tokens == 3


def test_an_object_is_read_part_by_part_and_kept_raw():
    response = default_response_of(ModelAnswerDTO(raw={"user_goal": GOAL}))
    assert response.user_goal is not None
    assert response.raw == {"user_goal": GOAL}
    assert response.tokens_usage.total_tokens == 0


def test_an_answer_the_domain_refuses_raises_so_the_caller_can_ask_again():
    with pytest.raises((InvalidValue, ValueError, KeyError, TypeError)):
        default_response_of(ModelAnswerDTO(raw={"intent": {"primary": "not_an_intent"}}))
