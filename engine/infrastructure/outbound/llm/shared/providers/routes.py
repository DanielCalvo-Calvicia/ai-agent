# ===============================================
#  PROVIDER ROUTES
#  Which key and base URL serve a model. No SDK is imported here.
#  OpenAI and Anthropic are native (the key only). Every other provider is reached
#  through its OpenAI-compatible endpoint (base URL + key of the config).
# ===============================================

from typing import Callable, List, Optional, Tuple

from engine.application.dtos.outbound.llm import SelectedModel
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig

ErrProviderNotSupported = ValueError(
    "The selected model provider is not supported by Vercel AI SDK."
)

# (does the route serve this model?, (api key, base url) taken from the config)
_Route = Tuple[Callable[[SelectedModel], bool], Callable[[LLMConfig], Tuple[str, str]]]


def _is_google(model: SelectedModel) -> bool:
    return model.is_google()


def _is_mistral(model: SelectedModel) -> bool:
    return model.is_mistral()


def _is_groq(model: SelectedModel) -> bool:
    return model.is_groq()


def _is_cohere(model: SelectedModel) -> bool:
    return model.is_cohere()


def _is_ollama(model: SelectedModel) -> bool:
    return model.is_ollama()


def _google_credentials(config: LLMConfig) -> Tuple[str, str]:
    return config.google_api_key, config.google_url


def _mistral_credentials(config: LLMConfig) -> Tuple[str, str]:
    return config.mistral_api_key, config.mistral_url


def _groq_credentials(config: LLMConfig) -> Tuple[str, str]:
    return config.groq_api_key, config.groq_url


def _cohere_credentials(config: LLMConfig) -> Tuple[str, str]:
    return config.cohere_api_key, config.cohere_url


def _ollama_credentials(config: LLMConfig) -> Tuple[str, str]:
    return "ollama", config.OLLAMA_URL


_OPENAI_COMPATIBLE_ROUTES: List[_Route] = [
    (_is_google, _google_credentials),
    (_is_mistral, _mistral_credentials),
    (_is_groq, _groq_credentials),
    (_is_cohere, _cohere_credentials),
    (_is_ollama, _ollama_credentials),
]


def openai_compatible_credentials(model: SelectedModel, config: LLMConfig) -> Optional[Tuple[str, str]]:
    """The (api key, base url) of the OpenAI-compatible route that serves the model, or None when no route does."""
    for serves, credentials in _OPENAI_COMPATIBLE_ROUTES:
        if serves(model):
            return credentials(config)
    return None
