"""T-10.12: the adapter of the AI SDK with no network (`generate_text` is replaced): the messages, the options, the model of each provider, the answer and the errors."""
import json

import pytest

from engine.application.dtos.outbound.llm import GenericResponse, Message, Request, Role, SelectedModel
from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.known_models import AnthropicModels, GoogleModels
from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig
from engine.infrastructure.outbound.llm.shared.providers.routes import ErrProviderNotSupported
from engine.infrastructure.outbound.llm.vercel import adapter as adapter_module
from engine.infrastructure.outbound.llm.vercel.adapter import VercelAIAdapter
from engine.infrastructure.outbound.llm.vercel.messages import build_messages
from engine.infrastructure.outbound.llm.vercel.models import create_model
from engine.infrastructure.outbound.llm.vercel.options import build_options
from tests.application.fakes import FakeMcpTools, FakeSettings

CONFIG = LLMConfig.from_settings(FakeSettings({
    "GOOGLE_API_KEY": "g-key",
    "GOOGLE_URL": "http://g.example/v1",
    "ANTHROPIC_API_KEY": "a-key",
    "OPENAI_API_KEY": "o-key",
}))
GOOGLE = SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE)
CLAUDE = SelectedModel(AnthropicModels.CLAUDE_HAIKU_5_5)
FORMAT = ResponseFormat.of(
    "fmt",
    {"type": "object", "required": ["a"], "properties": {"a": {"type": "string", "maxLength": 5}}},
)


def _request(model=GOOGLE, system=True, response_format=None, tools=(), seed=None):
    return Request(
        intent=Intent.of("information_request"),
        model=model,
        system_prompt=Message.of(Role.SYSTEM, "the rules") if system else None,
        message=Message.of(Role.USER, "hello"),
        response_format=response_format,
        tools=tuple(tools),
        seed=seed,
    )


class _Result:
    text: str
    usage: object

    def __init__(self, text, usage=None):
        self.text = text
        self.usage = usage


class _Usage:
    token_counts: dict

    def __init__(self, **token_counts):
        self.token_counts = token_counts

    def model_dump(self):
        return dict(self.token_counts)


def _fake_sdk(monkeypatch, sdk_result=None, error=None):
    calls = []

    def generate_text(**kwargs):
        calls.append(kwargs)
        if error:
            raise error
        return sdk_result

    monkeypatch.setattr(adapter_module, "generate_text", generate_text)
    return calls


# ---- messages, options, models ---------------------------------------------------------------------------------------------------------------

def test_the_messages_are_the_system_prompt_when_there_is_one_and_the_user_message():
    messages = build_messages(_request())
    message_type_names = []
    for message in messages:
        message_type_names.append(type(message).__name__)
    assert message_type_names == [
        "CoreSystemMessage",
        "CoreUserMessage",
    ] and messages[0].content == "the rules" and messages[1].content == "hello"
    assert len(build_messages(_request(system=False))) == 1


def test_no_options_are_added_for_a_plain_request_and_the_seed_goes_in_when_given():
    assert build_options(
        _request(),
        None,
    ) == {} and build_options(
        _request(seed=7),
        None,
    ) == {"seed": 7}


def test_a_provider_that_takes_the_format_as_it_is_gets_it_as_it_is():
    assert build_options(
        _request(response_format=FORMAT),
        None,
    )["response_format"] == FORMAT.to_dict()


def test_claude_gets_a_strict_format_in_the_subset_it_accepts():
    sent = build_options(
        _request(CLAUDE, response_format=FORMAT),
        None,
    )["response_format"]
    assert sent["json_schema"]["strict"] is True and "maxLength" not in json.dumps(sent) and sent["json_schema"]["schema"]["additionalProperties"] is False


def test_the_tools_of_a_request_are_sdk_tools_that_run_through_the_port_of_the_call():
    definition = ToolDefinition.of("customer_card", "The card", {"type": "object"})
    tools = FakeMcpTools(
        {"s": [definition]},
        {"customer_card": ToolAnswer.success("ok")},
    )
    (sdk_tool,) = build_options(
        _request(tools=[definition]),
        tools,
    )["tools"]
    assert (
        sdk_tool.name,
        sdk_tool.description,
    ) == (
        "customer_card",
        "The card",
    ) and sdk_tool.handler(c="1") == {
        "result": "ok",
        "is_error": False,
    }


@pytest.mark.parametrize("model, kind", [(GOOGLE, "AnthropicModel"), (CLAUDE, "AnthropicModel")])
def test_a_model_is_made_for_each_provider_with_no_network_call(model, kind):
    assert create_model(
        CONFIG,
        _request(model),
    ) is not None


def test_a_provider_with_no_route_is_not_supported():
    class _Odd:
        id = "x"

        def is_openai(self):
            return False

        def is_anthropic(self):
            return False

        def is_google(self):
            return False

        def is_mistral(self):
            return False

        def is_groq(self):
            return False

        def is_cohere(self):
            return False

        def is_ollama(self):
            return False

    from engine.infrastructure.outbound.llm.vercel.models import resolve_provider_model
    with pytest.raises(ValueError, match="not supported"):
        resolve_provider_model(
            _Odd(),
            CONFIG,
            {},
        )
    assert ErrProviderNotSupported.args


# ---- the call ---------------------------------------------------------------------------------------------------------------------------

def test_a_plain_answer_is_the_text_of_a_response_with_its_tokens(monkeypatch):
    calls = _fake_sdk(
        monkeypatch,
        _Result(
            "hello there",
            _Usage(prompt_tokens=7, completion_tokens=3, total_tokens=10),
        ),
    )
    response = VercelAIAdapter(CONFIG).ask(_request())
    assert isinstance(
        response,
        GenericResponse,
    ) and response.text == "hello there" and (
        response.tokens_usage.prompt_tokens,
        response.tokens_usage.total_tokens,
    ) == (
        7,
        10,
    )
    sent_type_names = []
    for message in calls[0]["messages"]:
        sent_type_names.append(type(message).__name__)
    assert sent_type_names == [
        "CoreSystemMessage",
        "CoreUserMessage",
    ]


def test_a_structured_answer_is_read_as_a_response_with_its_raw_object(monkeypatch):
    answer = {"user_goal": {"summary": "s", "expected_outcome": "o"}}
    _fake_sdk(
        monkeypatch,
        _Result(
            json.dumps(answer),
            _Usage(prompt_tokens=1, completion_tokens=1, total_tokens=2),
        ),
    )
    response = VercelAIAdapter(CONFIG).ask(_request(response_format=FORMAT))
    assert response.raw == answer and response.text is None
    assert response.metadata.model and response.metadata.provider and response.metadata.duration_ms >= 0


def test_an_answer_with_no_usage_has_zero_tokens(monkeypatch):
    _fake_sdk(
        monkeypatch,
        _Result("x", None),
    )
    assert VercelAIAdapter(CONFIG).ask(_request()).tokens_usage.total_tokens == 0


def test_the_options_and_the_tools_reach_the_sdk_and_the_tools_port_of_the_call_is_the_one_that_runs_them(monkeypatch):
    definition = ToolDefinition.of("t", "d", {"type": "object"})
    tools = FakeMcpTools(
        {"s": [definition]},
        {"t": ToolAnswer.success("ran")},
    )
    calls = _fake_sdk(
        monkeypatch,
        _Result("x", None),
    )
    VercelAIAdapter(CONFIG).ask(
        _request(tools=[definition], seed=3),
        tools,
    )
    assert calls[0]["seed"] == 3 and calls[0]["tools"][0].handler()["result"] == "ran" and tools.calls[0][0] == "t"


def test_the_adapter_gives_no_meaning_to_the_answer_so_one_the_domain_would_refuse_goes_through(monkeypatch):
    bad = {"intent": {"primary": "not-an-intent", "secondary": [], "confidence": 0.5}}
    _fake_sdk(
        monkeypatch,
        _Result(
            json.dumps(bad),
            None,
        ),
    )
    response = VercelAIAdapter(CONFIG).ask(_request(response_format=FORMAT))
    assert response.raw == bad


def test_text_that_is_not_json_for_a_structured_request_raises_a_value_error(monkeypatch):
    _fake_sdk(
        monkeypatch,
        _Result("sorry, here is prose", None),
    )
    with pytest.raises(ValueError):
        VercelAIAdapter(CONFIG).ask(_request(response_format=FORMAT))


def test_the_error_of_a_provider_is_raised_as_it_came_with_its_status_code(monkeypatch):
    class _Http(Exception):
        status_code = 503

    _fake_sdk(
        monkeypatch,
        error=_Http("high demand"),
    )
    with pytest.raises(_Http) as raised:
        VercelAIAdapter(CONFIG).ask(_request())
    assert raised.value.status_code == 503


def test_the_adapter_is_available_when_a_provider_is_configured(monkeypatch):
    assert VercelAIAdapter(CONFIG).is_available() is True and VercelAIAdapter(LLMConfig()).is_available() is False
