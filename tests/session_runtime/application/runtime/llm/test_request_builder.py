"""T-10.5: the one place a request is built (D10)."""
import pytest

from engine.application.dtos.outbound.llm import SelectedModel
from engine.application.services.clock.current_date_text import CurrentDateText
from session_runtime.application.runtime.llm.request_builder import RequestBuilder
from session_runtime.application.runtime.llm.system_prompt_builder import CAPABILITIES_FILE, GENERIC_PROMPT_FILE, SystemPromptBuilder
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels
from engine.domain.base_objects.llm.request.request import STEP_MAX_TOKENS, STEP_TEMPERATURE
from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from tests.application.fakes import FakeClock, FakeResources

INTENT = Intent.of("decision_support", ["information_request"], 0.9)
MODEL = SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE)


def _builder():
    resources = FakeResources({
        GENERIC_PROMPT_FILE: "G",
        CAPABILITIES_FILE: "C",
        "prompts/p.txt": "P",
    })
    return RequestBuilder(SystemPromptBuilder(
        resources,
        CurrentDateText(FakeClock()),
    ))


def test_a_step_request_has_the_sampling_of_every_step_and_its_own_content():
    format_ = ResponseFormat.of("fmt", {"type": "object"})
    tool = ToolDefinition.of("t", "d", {"type": "object"})
    request = _builder().for_step(
        INTENT,
        MODEL,
        "what the user said",
        "prompts/p.txt",
        response_format=format_,
        tools=[tool],
    )
    assert request.model == MODEL and request.intent == INTENT and request.message.content.value == "what the user said" and request.message.role.value == "user"
    assert request.temperature.value == STEP_TEMPERATURE and request.max_tokens.value == STEP_MAX_TOKENS and request.top_p is None and request.seed is None
    assert request.response_format is format_ and request.tools == (tool,) and request.system_prompt.content.value.endswith("P")


def test_a_step_request_with_no_format_and_no_tools_asks_for_plain_text():
    request = _builder().for_step(INTENT, MODEL, "m", "prompts/p.txt")
    assert request.response_format is None and request.tools == ()


def test_the_step_text_and_the_override_reach_the_system_prompt():
    from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
    request = _builder().for_step(
        INTENT,
        MODEL,
        "m",
        "prompts/p.txt",
        step_text="TEXT",
        override=PromptOverride(append="MORE"),
    )
    assert request.system_prompt.content.value.endswith("TEXT\n\nMORE")


def test_a_blank_user_message_is_refused_by_the_domain_before_any_call():
    with pytest.raises(InvalidValue):
        _builder().for_step(INTENT, MODEL, "   ", "prompts/p.txt")


def test_a_text_request_has_a_fixed_system_prompt_its_own_sampling_and_a_plain_answer():
    request = _builder().for_text(
        INTENT,
        MODEL,
        "Write a friendly question.",
        "The following is required:\n- a customer",
        0.7,
        2000,
    )
    assert request.system_prompt.content.value == "Write a friendly question." and "G" not in request.system_prompt.content.value
    assert (
        request.temperature.value,
        request.max_tokens.value,
    ) == (
        0.7,
        2000,
    ) and request.response_format is None and request.tools == ()
