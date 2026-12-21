from abc import ABC, abstractmethod
from typing import Optional


# Used by: `CapabilitiesContainer`, `McpAdapters`, `PlatformContainer`, `new_config_source()`, `new_llm()`, `new_mcp()`, `new_platform_adapter()`,
# `new_settings()`, `new_telemetry_usage_reporter()`, `new_usage_reporter()` and 10 more; the tests also use it.
# Path: composition_root/containers/engine/capabilities_container.py, composition_root/containers/engine/mcp_adapters.py,
# composition_root/containers/engine/platform_container.py, composition_root/dependencies/engine/config_source_dependencies.py,
# composition_root/dependencies/engine/llm_dependencies.py, composition_root/dependencies/engine/mcp_dependencies.py,
# composition_root/dependencies/engine/session_runtime_link_dependencies.py, composition_root/dependencies/engine/settings_dependencies.py and 11 more files
# Used for: The settings of a run (today environment variables).
class SettingsPort(ABC):
    """The settings of a run (today environment variables). The application never reads the environment itself."""

    @abstractmethod
    def get(self, name: str) -> Optional[str]:
        """The value of a setting as text, or None when it is not set. Read each time: a setting may change while the service runs (tests)."""
        raise NotImplementedError
