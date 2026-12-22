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
from engine.infrastructure.inbound.session_runtime_link.session_runtime_link_handler import SessionRuntimeLinkHandler


def session_runtime_link(
    platform: PlatformContainer,
    capabilities: CapabilitiesContainer,
    mcp: McpAdapters,
    configuration: ConfigurationService,
) -> SessionRuntimeLinkHandler:
    """Builds the five doors over the services of the engine."""
    return SessionRuntimeLinkHandler(
        configuration=new_configuration_adapter(configuration),
        model_call=new_model_call_adapter(
            capabilities.llm,
            None,
        ),
        tools=new_tools_adapter(mcp.tools),
        usage=new_usage_adapter(capabilities.usage_reporter),
        platform=new_platform_adapter(
            platform.clock,
            platform.ids,
            platform.random,
            platform.settings,
            platform.resources,
            platform.pack_source,
        ),
    )
