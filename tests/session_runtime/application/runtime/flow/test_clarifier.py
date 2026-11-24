"""T-10.8: the question to the user (the cases of the clarification of the old `test_agent_behavior.py` and `test_failures.py`)."""
import json

from session_runtime.application.runtime.flow.clarifier import Clarifier
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from session_runtime.application.runtime.messages.messages import DEFAULT_CLARIFICATION
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from tests.application.engine.flow.helpers import CONFIG, Run, profile, text
from tests.application.engine.llm.helpers import FAST, HttpError, THIRD


def _state(items=("the customer code", "the date")):
    return FlowState(
        message="m",
        next_step=NextStep.of(
            "awaiting_user_input",
            requested_user_input=list(items),
        ),
    )


def _asked(*script, **run_options):
    run = Run(
        profile(),
        *script,
        **run_options,
    )
    return run, run.runner._pause_maker._clarifier


def test_nothing_to_ask_is_the_default_message_and_no_model_is_called():
    run, clarifier = _asked()
    assert clarifier.ask(FlowState(message="m")) == DEFAULT_CLARIFICATION and run.llm.requests == []


def test_the_items_are_asked_in_one_call_with_the_fixed_prompt_and_its_own_sampling():
    run, clarifier = _asked(text("Could you tell me the customer code and the date?"))
    assert clarifier.ask(_state()) == "Could you tell me the customer code and the date?"
    (request,) = run.llm.requests
    assert request.message.content.value == "The following information is required from the user:\n- the customer code\n- the date"
    assert request.system_prompt.content.value.startswith("You are communicating directly with an end user.") and "CURRENT DATE" not in request.system_prompt.content.value
    assert (
        request.temperature.value,
        request.max_tokens.value,
    ) == (
        0.7,
        2000,
    ) and request.response_format is None and request.model.id == FAST


def test_the_call_is_recorded_under_its_own_step_name_and_number():
    run, clarifier = _asked(text("Question?"))
    clarifier.ask(_state())
    assert run.steps_called() == ["user_clarification"] and run.metrics.request_log[0].phase_id == 99


def test_a_model_that_answers_nothing_gives_an_empty_text():
    assert _asked(text(""))[1].ask(_state()) == ""


def test_after_a_lack_of_capacity_the_fallback_models_of_the_profile_write_the_question():
    run, clarifier = _asked(
        *[HttpError(503)] * 3,
        text("From the second model."),
    )
    assert clarifier.ask(_state()) == "From the second model." and run.llm.requests[-1].model.id == "gemini-3.5-flash-lite"
