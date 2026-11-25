"""T-12.12: ONE call to ONE model: failures are classified and nothing is retried."""
import pytest

from engine.application.dtos.outbound.llm import GenericResponse
from engine.application.services.model.model_call_service import ModelCallService
from engine.application.services.model.model_call_failed import ModelCallFailed
from engine.domain.operations.failure.failure_kind import FailureKind
from tests.application.fakes.scripted_llm import ScriptedLLM


class RateLimited(Exception):
    status_code = 429


def test_it_gives_back_the_generic_response_of_one_call():
    answer = GenericResponse(text="hi")
    llm = ScriptedLLM(answer)
    assert ModelCallService(llm).call("request") is answer
    assert len(llm.requests) == 1


def test_a_failure_is_classified_and_keeps_the_error_and_its_status():
    llm = ScriptedLLM(RateLimited("slow down"))
    with pytest.raises(ModelCallFailed) as raised:
        ModelCallService(llm).call("request")
    assert raised.value.kind == FailureKind.RATE_LIMIT
    assert raised.value.status_code == 429
    assert isinstance(raised.value.cause, RateLimited)


def test_it_retries_nothing():
    llm = ScriptedLLM(
        RateLimited("one"),
        GenericResponse(text="would have worked"),
    )
    with pytest.raises(ModelCallFailed):
        ModelCallService(llm).call("request")
    assert len(llm.requests) == 1


def test_an_answer_that_is_not_a_generic_response_fails_as_a_bad_answer():
    class WrongLLM(ScriptedLLM):
        def ask(self, request, tools=None):
            return "not a response"

    with pytest.raises(ModelCallFailed) as raised:
        ModelCallService(WrongLLM()).call("request")
    assert raised.value.kind == FailureKind.BAD_ANSWER
