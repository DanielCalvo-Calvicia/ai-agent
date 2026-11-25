from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.llm.shared.providers.config import LLMConfig
from engine.infrastructure.outbound.llm.vercel.adapter import VercelAIAdapter


def new_llm(settings: SettingsPort) -> LLMOutboundPort:
    """The model client: the Vercel AI adapter with the providers the settings configure."""
    return VercelAIAdapter(LLMConfig.from_settings(settings))
