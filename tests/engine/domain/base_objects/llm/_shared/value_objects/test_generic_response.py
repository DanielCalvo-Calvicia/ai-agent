"""T-12.12: what one call to a model gave back, with no meaning given to it."""
import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.generic_response import GenericResponse
from engine.domain.base_objects.llm._shared.value_objects.response_metadata import ResponseMetadata
from engine.domain.base_objects.llm._shared.value_objects.tokens_usage import TokensUsage


def test_a_response_keeps_its_text_its_tokens_and_the_data_of_the_call():
    metadata = ResponseMetadata(
        model="m",
        provider="GOOGLE",
        duration_ms=12,
        finish_reason="stop",
    )
    response = GenericResponse(
        text="hello",
        tokens_usage=TokensUsage(1, 2, 3),
        metadata=metadata,
    )
    assert response.text == "hello" and response.raw is None
    assert response.metadata.finish_reason == "stop" and response.tokens_usage.total_tokens == 3


def test_the_raw_object_is_copied_so_the_caller_cannot_change_it_later():
    answer = {"a": 1}
    response = GenericResponse(raw=answer)
    answer["a"] = 2
    assert response.raw == {"a": 1}


def test_a_response_is_text_or_an_object_never_both():
    with pytest.raises(InvalidValue):
        GenericResponse(
            text="x",
            raw={"a": 1},
        )


@pytest.mark.parametrize(
    "arguments",
    [
        {"text": 3},
        {"raw": ["a"]},
    ],
)
def test_what_is_not_text_or_an_object_is_refused(arguments):
    with pytest.raises(InvalidValue):
        GenericResponse(**arguments)


@pytest.mark.parametrize(
    "arguments",
    [
        {"model": " ", "provider": "p"},
        {"model": "m", "provider": ""},
        {"model": "m", "provider": "p", "duration_ms": -1},
        {"model": "m", "provider": "p", "duration_ms": True},
        {"model": "m", "provider": "p", "finish_reason": 3},
    ],
)
def test_the_metadata_refuses_what_is_not_valid(arguments):
    with pytest.raises(InvalidValue):
        ResponseMetadata(**arguments)
