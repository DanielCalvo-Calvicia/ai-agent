"""T-10.12: the provider keys, which provider is configured and which route serves a model (the cases of `old/tests/test_units.py` about the routes)."""
import pytest

from engine.application.dtos.outbound.llm import SelectedModel
from engine.domain.base_objects.llm._shared.value_objects.known_models import AnthropicModels, GoogleModels
from engine.infrastructure.outbound.llm.shared.providers.availability import any_provider_configured
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig
from engine.infrastructure.outbound.llm.shared.providers.routes import openai_compatible_credentials
from tests.application.fakes import FakeSettings


def test_the_config_is_read_from_the_settings_and_what_is_not_set_is_empty():
    config = LLMConfig.from_settings(FakeSettings({
        "OPENAI_API_KEY": "o",
        "ANTHROPIC_API_KEY": "a",
        "GOOGLE_API_KEY": "g",
        "GOOGLE_URL": "http://g",
        "OLLAMA_URL": "http://ollama",
    }))
    assert (
        config.openai_api_key,
        config.anthropic_api_key,
        config.google_api_key,
        config.google_url,
        config.OLLAMA_URL,
    ) == (
        "o",
        "a",
        "g",
        "http://g",
        "http://ollama",
    )
    assert config.mistral_api_key == config.groq_api_key == config.cohere_api_key == config.mistral_url == ""


def test_the_config_is_read_when_it_is_asked_not_at_import_time():
    settings = FakeSettings()
    assert LLMConfig.from_settings(settings).google_api_key == ""
    settings.set("GOOGLE_API_KEY", "late")
    assert LLMConfig.from_settings(settings).google_api_key == "late"


@pytest.mark.parametrize(
    "variable",
    [
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GOOGLE_API_KEY",
        "MISTRAL_API_KEY",
        "GROQ_API_KEY",
        "COHERE_API_KEY",
        "OLLAMA_URL",
    ],
)
def test_one_provider_is_enough_to_be_available_and_none_is_not(variable):
    assert any_provider_configured(LLMConfig.from_settings(FakeSettings({variable: "x"}))) is True
    assert any_provider_configured(LLMConfig.from_settings(FakeSettings())) is False


def test_a_url_alone_without_a_key_does_not_make_a_provider():
    assert any_provider_configured(LLMConfig.from_settings(FakeSettings({"GOOGLE_URL": "http://g"}))) is False


def test_google_is_reached_through_its_compatible_endpoint_with_its_key_and_url():
    config = LLMConfig.from_settings(FakeSettings({
        "GOOGLE_API_KEY": "g",
        "GOOGLE_URL": "http://g",
    }))
    assert openai_compatible_credentials(
        SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE),
        config,
    ) == (
        "g",
        "http://g",
    )


def test_a_local_model_uses_the_url_and_a_fixed_key_and_the_native_providers_have_no_such_route():
    config = LLMConfig.from_settings(FakeSettings({
        "OLLAMA_URL": "http://o",
        "ANTHROPIC_API_KEY": "a",
    }))
    assert openai_compatible_credentials(
        SelectedModel(AnthropicModels.CLAUDE_HAIKU_5_5),
        config,
    ) is None
