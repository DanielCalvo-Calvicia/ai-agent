from typing import Any, Dict

from ai_sdk import anthropic as anthropic_provider
from ai_sdk import openai as openai_provider
from ai_sdk.providers.anthropic import AnthropicModel as OpenAICompatibleModel

from engine.application.dtos.outbound.llm import Request, SelectedModel
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig
from engine.infrastructure.outbound.llm.shared.providers.routes import ErrProviderNotSupported, openai_compatible_credentials
# ai_sdk's AnthropicModel is an OpenAI-client provider with a base_url, which is why it serves every OpenAI-compatible provider.


def create_model(config: LLMConfig, request: Request) -> Any:
    """The ai_sdk model for the request, with its sampling options (temperature, max tokens, top_p)."""
    options: Dict[str, Any] = {}
    if request.temperature is not None:
        options["temperature"] = request.temperature.value
    if request.max_tokens is not None:
        options["max_tokens"] = request.max_tokens.value
    if request.top_p is not None:
        options["top_p"] = request.top_p.value
    return resolve_provider_model(request.model, config, options)


def resolve_provider_model(model: SelectedModel, config: LLMConfig, options: Dict[str, Any]) -> Any:
    """Raises ErrProviderNotSupported for a provider without a route."""
    if model.is_openai():
        return openai_provider(model.id, api_key=config.openai_api_key, **options)
    if model.is_anthropic():
        return anthropic_provider(model.id, api_key=config.anthropic_api_key, **options)
    credentials = openai_compatible_credentials(model, config)
    if credentials is None:
        raise ErrProviderNotSupported
    api_key, base_url = credentials
    return OpenAICompatibleModel(model.id, api_key=api_key, base_url=base_url, **options)
