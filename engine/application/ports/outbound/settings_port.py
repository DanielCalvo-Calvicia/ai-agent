from abc import ABC, abstractmethod
from typing import Optional


# Used by: `AgentSettings`, `McpAdapters`, `OutboundAdapters`, `EnvironmentSettings`, `FileConfigSource`, `LLMConfig`, `McpAvailabilityCheck`, `McpLimits`,
# `masking_enabled()`, `MCPToolExecutor` and 1 more; the tests also use it.
# Path: engine/application/services/settings/agent_settings.py, composition_root/mcp_adapters.py, composition_root/outbound_adapters.py,
# engine/infrastructure/outbound/config/environment_settings.py, engine/infrastructure/outbound/config/file_config_source.py,
# engine/infrastructure/outbound/llm/shared/providers/config.py, engine/infrastructure/outbound/mcp/catalog/availability.py,
# engine/infrastructure/outbound/mcp/connection/mcp_limits.py and 3 more files
# Used for: The settings of a run (today environment variables).
class SettingsPort(ABC):
    """The settings of a run (today environment variables). The application never reads the environment itself."""

    @abstractmethod
    def get(self, name: str) -> Optional[str]:
        """The value of a setting as text, or None when it is not set. Read each time: a setting may change while the service runs (tests)."""
        raise NotImplementedError
