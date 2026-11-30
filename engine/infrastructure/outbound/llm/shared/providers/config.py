from dataclasses import dataclass

from engine.application.ports.outbound.settings_port import SettingsPort


# Used by: `new_llm()`, `any_provider_configured()`, `_cohere_credentials()`, `_google_credentials()`, `_groq_credentials()`, `_mistral_credentials()`,
# `_ollama_credentials()`, `openai_compatible_credentials()`, `routes`, `VercelAIAdapter` and 2 more; the tests also use it.
# Path: composition_root/dependencies/engine/llm_dependencies.py, engine/infrastructure/outbound/llm/shared/providers/availability.py,
# engine/infrastructure/outbound/llm/shared/providers/routes.py, engine/infrastructure/outbound/llm/vercel/adapter.py,
# engine/infrastructure/outbound/llm/vercel/models.py
# Used for: Immutable configuration of the LLM adapter: the provider keys and the endpoints.
@dataclass(frozen=True)
class LLMConfig:
    """Immutable configuration of the LLM adapter: the provider keys and the endpoints. (The MCP tool executor is not here any more: the tools of a call are an argument of `ask`.)"""

    openai_api_key: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""
    mistral_api_key: str = ""
    groq_api_key: str = ""
    cohere_api_key: str = ""
    # Base URLs of the OpenAI-compatible endpoints.
    google_url: str = ""
    mistral_url: str = ""
    groq_url: str = ""
    cohere_url: str = ""
    OLLAMA_URL: str = ""

    @classmethod
    def from_settings(cls, settings: SettingsPort) -> "LLMConfig":
        """Reads the settings when it is called (not at import time), so a `.env` loaded at start is respected."""
        def get(name: str) -> str:
            return settings.get(name) or ""

        return cls(
            openai_api_key=get("OPENAI_API_KEY"),
            anthropic_api_key=get("ANTHROPIC_API_KEY"),
            google_api_key=get("GOOGLE_API_KEY"),
            mistral_api_key=get("MISTRAL_API_KEY"),
            groq_api_key=get("GROQ_API_KEY"),
            cohere_api_key=get("COHERE_API_KEY"),
            google_url=get("GOOGLE_URL"),
            mistral_url=get("MISTRAL_URL"),
            groq_url=get("GROQ_URL"),
            cohere_url=get("COHERE_URL"),
            OLLAMA_URL=get("OLLAMA_URL"),
        )
