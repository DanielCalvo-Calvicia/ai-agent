"""T-12.12: the generic response of what a provider answered."""
import pytest

from engine.application.mappers.outbound.model.provider_answer_mapper import generic_response_of

USAGE = {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10}


def test_a_text_answer_is_the_text_with_its_tokens_and_the_data_of_the_call():
    response = generic_response_of(
        "hello",
        USAGE,
        "model-x",
        "GOOGLE",
        duration_ms=40,
        finish_reason="stop",
    )
    assert response.text == "hello" and response.raw is None
    assert response.tokens_usage.total_tokens == 10
    assert (
        response.metadata.model,
        response.metadata.provider,
        response.metadata.duration_ms,
        response.metadata.finish_reason,
    ) == (
        "model-x",
        "GOOGLE",
        40,
        "stop",
    )


def test_an_object_answer_is_kept_raw_with_no_meaning_given_to_it():
    response = generic_response_of(
        {"anything": {"goes": 1}},
        USAGE,
        "m",
        "P",
    )
    assert response.raw == {"anything": {"goes": 1}} and response.text is None


def test_usage_without_the_three_counts_is_refused():
    with pytest.raises(KeyError):
        generic_response_of(
            "x",
            {"prompt_tokens": 1},
            "m",
            "P",
        )
