"""Each provider gets its own key and base URL; the native clients are made with their own key (the cases of the old `test_units.py` about the routes; T-10.16). No network."""
from engine.application.dtos.outbound.llm import SelectedModel
from engine.domain.base_objects.llm._shared.value_objects import known_models
from engine.domain.base_objects.llm._shared.value_objects.known_models import AnthropicModels, GoogleModels
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig
from engine.infrastructure.outbound.llm.shared.providers.routes import openai_compatible_credentials
from engine.infrastructure.outbound.llm.vercel.models import resolve_provider_model
from tests.application.fakes import FakeSettings

CONFIG = LLMConfig.from_settings(FakeSettings({
    "GOOGLE_API_KEY": "g-key",
    "GOOGLE_URL": "http://g.example",
    "MISTRAL_API_KEY": "m-key",
    "MISTRAL_URL": "http://m.example",
    "GROQ_API_KEY": "q-key",
    "GROQ_URL": "http://q.example",
    "COHERE_API_KEY": "c-key",
    "COHERE_URL": "http://c.example",
    "OLLAMA_URL": "http://o.example",
    "OPENAI_API_KEY": "o-key",
    "ANTHROPIC_API_KEY": "a-key",
}))


def _models_of(provider):
    """The models of the catalog of one provider (the classes of `known_models` are named `<Provider>Models`)."""
    enum = getattr(known_models, f"{provider}Models", None)
    selected_models = []
    if enum is not None:
        for member in enum:
            selected_models.append(SelectedModel(member))
    return selected_models


def test_google_gets_its_key_and_url():
    assert openai_compatible_credentials(
        SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE),
        CONFIG,
    ) == (
        "g-key",
        "http://g.example",
    )


def test_every_other_provider_of_the_catalog_gets_its_own_key_and_url_and_ollama_a_fixed_key():
    expected = {
        "Groq": ("q-key", "http://q.example"),
        "Cohere": ("c-key", "http://c.example"),
        "Ollama": ("ollama", "http://o.example"),
        "Mistral": ("m-key", "http://m.example"),
    }
    for provider, credentials in expected.items():
        for model in _models_of(provider):
            assert openai_compatible_credentials(model, CONFIG) == credentials, (provider, model.id)


def test_the_native_providers_have_no_compatible_route_and_are_made_with_their_own_key():
    claude = SelectedModel(AnthropicModels.CLAUDE_HAIKU_5_5)
    assert openai_compatible_credentials(claude, CONFIG) is None
    assert resolve_provider_model(claude, CONFIG, {}) is not None
    for model in _models_of("OpenAI"):
        assert openai_compatible_credentials(
            model,
            CONFIG,
        ) is None and resolve_provider_model(
            model,
            CONFIG,
            {},
        ) is not None


def test_a_google_model_is_made_through_the_compatible_endpoint():
    assert resolve_provider_model(
        SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE),
        CONFIG,
        {},
    ) is not None
