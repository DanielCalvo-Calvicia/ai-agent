from dataclasses import dataclass

from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.mcp_adapters import McpAdapters
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.dependencies.engine.session_runtime_link_dependencies import (
    new_configuration_adapter,
    new_model_call_adapter,
    new_platform_adapter,
    new_tools_adapter,
    new_usage_adapter,
)
from engine.application.catalog.configuration_service import ConfigurationService
from engine.infrastructure.inbound.session_runtime_link.configuration_adapter import ConfigurationAdapter
from engine.infrastructure.inbound.session_runtime_link.model_call_adapter import ModelCallAdapter
from engine.infrastructure.inbound.session_runtime_link.platform_adapter import PlatformAdapter
from engine.infrastructure.inbound.session_runtime_link.tools_adapter import ToolsAdapter
from engine.infrastructure.inbound.session_runtime_link.usage_adapter import UsageAdapter


# Used by: `session_runtime_link()`.
# Path: composition_root/containers/engine/session_runtime_link_container.py
# Used for: The five doors of the engine the runtime calls: configuration, model call, tools, usage and platform.
@dataclass(frozen=True)
class SessionRuntimeLink:
    """The five doors of the engine the runtime calls: configuration, model call, tools, usage and platform. Nothing in the runtime uses them yet (T-12.15 to T-12.17 move it
    onto them one by one)."""
    configuration: ConfigurationAdapter
    model_call: ModelCallAdapter
    tools: ToolsAdapter
    usage: UsageAdapter
    platform: PlatformAdapter


def session_runtime_link(
    platform: PlatformContainer,
    capabilities: CapabilitiesContainer,
    mcp: McpAdapters,
    configuration: ConfigurationService,
) -> SessionRuntimeLink:
    """Builds the five doors over the services of the engine."""
    return SessionRuntimeLink(
        configuration=new_configuration_adapter(configuration),
        model_call=new_model_call_adapter(
            capabilities.llm,
            mcp.tools,
        ),
        tools=new_tools_adapter(mcp.tools),
        usage=new_usage_adapter(capabilities.usage_reporter),
        platform=new_platform_adapter(
            platform.clock,
            platform.ids,
            platform.random,
            platform.settings,
            platform.resources,
        ),
    )
