"""T-10.6: the two prompts the runtime runs itself (the constants of `answer_checker.py` and `user_clarification.py`, and what the answer check is told)."""
import json

from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.application.runtime.steps.runtime_prompts.answer_checker_prompt import AnswerCheckerPrompt
from session_runtime.domain.operations.prompting.clarification_prompt import ClarificationPrompt
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind
from engine.domain.operations.assembly.runtime_steps import RUNTIME_PROMPT_STEPS


def test_the_two_prompts_are_the_ones_the_assembly_knows_by_name():
    assert {
        AnswerCheckerPrompt.STEP_NAME,
        ClarificationPrompt.STEP_NAME,
    } == set(RUNTIME_PROMPT_STEPS)


def test_the_answer_check_keeps_its_number_its_file_its_format_its_intent_and_its_default_model():
    prompt = AnswerCheckerPrompt(ModelInputText())
    assert (
        prompt.STEP_ID,
        prompt.PROMPT_FILE,
        prompt.FORMAT_NAME,
    ) == (
        9,
        "prompts/9_answer_checker.txt",
        "answer_checker_phase9_response_format",
    )
    assert prompt.intent().primary.value == "clarification_request" and prompt.intent().confidence.value == 0.9
    assert [model.id for model in prompt.default_models().models] == ["gemini-3.1-flash-lite"]


def test_the_answer_check_format_is_an_object_with_the_three_properties_all_required():
    schema = AnswerCheckerPrompt.response_format().schema.value
    assert schema["type"] == "object" and schema["required"] == [
        "verdict",
        "answer",
        "message_to_user",
    ] and set(schema["properties"]) == {
        "verdict",
        "answer",
        "message_to_user",
    }
    assert schema["properties"]["verdict"]["enum"] == [
        "answered",
        "confirmed",
        "declined",
        "not_answered",
        "stop",
    ]
    assert AnswerCheckerPrompt.response_format().name.value == "answer_checker_phase9_response_format"


def test_the_answer_check_is_told_the_question_what_it_wanted_the_original_request_and_the_reply():
    paused = PausedRun(
        FlowState(message="the original request"),
        1,
        PauseKind.CONFIRMATION,
        "Shall I go on?",
        ["a yes or a no"],
        "special",
    )
    told = json.loads(AnswerCheckerPrompt(ModelInputText()).user_message(paused, "yes, do it"))
    assert told == {
        "kind": "confirmation",
        "question_asked": "Shall I go on?",
        "requested_items": ["a yes or a no"],
        "original_request": "the original request",
        "user_reply": "yes, do it",
    }


def test_the_clarification_keeps_its_constants_and_its_system_prompt_word_for_word():
    assert (
        ClarificationPrompt.STEP_ID,
        ClarificationPrompt.TEMPERATURE,
        ClarificationPrompt.MAX_TOKENS,
    ) == (
        99,
        0.7,
        2000,
    )
    assert ClarificationPrompt.SYSTEM_PROMPT == ("You are communicating directly with an end user. Write a clear, friendly message asking for the information listed below. "
                                                 "Be concise. Do not expose internal system details.")
    assert ClarificationPrompt.intent().confidence.value == 1.0 and [model.id for model in ClarificationPrompt.default_models().models] == ["gemini-3.1-flash-lite"]


def test_the_clarification_is_told_the_items_one_per_line():
    assert ClarificationPrompt.user_message([
        "the customer code",
        "the date",
    ]) == "The following information is required from the user:\n- the customer code\n- the date"
