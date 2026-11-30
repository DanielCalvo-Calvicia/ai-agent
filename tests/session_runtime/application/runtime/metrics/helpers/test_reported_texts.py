"""T-10.4: the texts of a call as the usage report shows them (the cases of `_input_text` and `_output_text` of the old runner)."""
import json

from engine.application.dtos.outbound.llm import Message, Request, Role, SelectedModel
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.application.runtime.metrics.helpers.reported_texts import MAX_REPORTED_CHARS, reported_input_text, reported_output_text
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels


def _request(system=True):
    return Request(
        intent=Intent.of("information_request", [], 0.9),
        model=SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE),
        system_prompt=Message.of(Role.SYSTEM, "the rules") if system else None,
        message=Message.of(Role.USER, "what the user said, with accents: caf\u00e9"),
    )


def test_the_input_is_the_system_prompt_and_the_message_as_chat_messages_and_keeps_accents():
    text = reported_input_text(_request())
    assert json.loads(text) == [
        {"role": "system", "content": "the rules"},
        {"role": "user", "content": "what the user said, with accents: caf\u00e9"},
    ]
    assert "caf\u00e9" in text and "\\u00e9" not in text


def test_a_request_with_no_system_prompt_has_one_message_and_no_request_has_no_text():
    assert len(json.loads(reported_input_text(_request(system=False)))) == 1
    assert reported_input_text(None) is None


def test_the_input_is_cut_at_the_limit():
    big = Request(
        intent=_request().intent,
        model=_request().model,
        system_prompt=None,
        message=Message.of(Role.USER, "x" * (MAX_REPORTED_CHARS + 500)),
    )
    assert len(reported_input_text(big)) == MAX_REPORTED_CHARS


def test_the_output_is_the_json_object_or_the_text_or_none():
    assert json.loads(reported_output_text(Response(raw={"a": [
        1,
        "caf\u00e9",
    ]}))) == {"a": [
        1,
        "caf\u00e9",
    ]}
    assert reported_output_text(Response(text="plain answer")) == "plain answer"
    assert reported_output_text(Response()) is None and reported_output_text(Response(text="")) is None


def test_the_output_is_cut_at_the_limit():
    assert len(reported_output_text(Response(text="y" * (MAX_REPORTED_CHARS + 1)))) == MAX_REPORTED_CHARS
    assert len(reported_output_text(Response(raw={"k": "z" * (MAX_REPORTED_CHARS + 1)}))) == MAX_REPORTED_CHARS
