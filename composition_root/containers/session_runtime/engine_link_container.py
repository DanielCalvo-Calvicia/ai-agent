from typing import Optional
from dataclasses import dataclass

from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.mcp_adapters import McpAdapters
from composition_root.dependencies.engine.session_runtime_link_dependencies import (
    new_definitions_adapter,
    new_model_call_adapter,
    new_platform_adapter,
    new_tools_adapter,
    new_usage_adapter,
)
from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.catalog.packed_definitions_service import PackedDefinitionsService
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.infrastructure.inbound.session_runtime_link.routes.configuration_adapter import ConfigurationAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.infrastructure.outbound.engine_link.clock_adapter import ClockLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.configuration_adapter import ConfigurationLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.configuration_overview_adapter import ConfigurationOverviewLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.definitions_adapter import DefinitionsLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.ids_adapter import IdsLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.model_adapter import ModelLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.prices_adapter import PricesLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.random_adapter import RandomLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.resource_adapter import ResourceLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.settings_adapter import SettingsLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.tools_adapter import ToolsLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.usage_adapter import UsageLinkAdapter


# Used by: `engine_link()`, `engine_link_of()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: What the runtime gets of the engine's platform: its clock, ids, randomness, project files and settings, each through a port of its own that the
# engine's platform door answers.
@dataclass(frozen=True)
class EngineLink:
    """What the runtime gets of the engine's platform: its clock, ids, randomness, project files and settings, each through a port of its own that the engine's platform door
    answers. The runtime reads nothing of the system itself."""
    clock: ClockLinkAdapter
    ids: IdsLinkAdapter
    random: RandomLinkAdapter
    prices: PricesLinkAdapter
    resources: ResourceLinkAdapter
    settings: RuntimeSettings


def engine_link_of(platform_door: PlatformAdapter) -> EngineLink:
    """The runtime's platform ports over one platform door of the engine."""
    return EngineLink(
        clock=ClockLinkAdapter(platform_door),
        ids=IdsLinkAdapter(platform_door),
        random=RandomLinkAdapter(platform_door),
        prices=PricesLinkAdapter(platform_door),
        resources=ResourceLinkAdapter(platform_door),
        settings=RuntimeSettings(SettingsLinkAdapter(platform_door)),
    )


def engine_link(platform: PlatformContainer) -> EngineLink:
    """The runtime's platform ports, over a platform door built from the engine's platform."""
    return engine_link_of(
        new_platform_adapter(
            platform.clock,
            platform.ids,
            platform.random,
            platform.settings,
            platform.resources,
            platform.pack_source,
        ),
    )


def model_link(llm: LLMOutboundPort) -> ModelLinkAdapter:
    """The runtime's model port: ONE call to ONE named model, answered by the engine's model door. The engine has no default tools here: the step's own tools go with each call."""
    return ModelLinkAdapter(
        new_model_call_adapter(
            llm,
            None,
        ),
    )


def tools_link(mcp: McpAdapters) -> Optional[ToolsLinkAdapter]:
    """The runtime's tools port: the tools of the servers the engine can use, answered by the engine's tools door. None when the engine has no tools (a test with no MCP)."""
    if mcp.tools is None:
        return None
    return ToolsLinkAdapter(new_tools_adapter(mcp.tools))


def usage_link(capabilities: CapabilitiesContainer) -> UsageLinkAdapter:
    """The runtime's usage port: the reporter of the engine (none unless the Langfuse keys are set), answered by the engine's usage door."""
    return UsageLinkAdapter(new_usage_adapter(capabilities.usage_reporter))


def configuration_link(service: ConfigurationService) -> ConfigurationLinkAdapter:
    """The runtime's configuration port: the current snapshot of the engine, answered by the engine's configuration door."""
    return ConfigurationLinkAdapter(ConfigurationAdapter(service))


def configuration_overview_link(service: ConfigurationService) -> ConfigurationOverviewLinkAdapter:
    """The runtime's overview port (for the dashboard): when the configuration was loaded, the versions kept, why a profile is disabled and the MCP servers, answered by the engine's configuration door."""
    return ConfigurationOverviewLinkAdapter(ConfigurationAdapter(service))


def definitions_link(service: PackedDefinitionsService) -> DefinitionsLinkAdapter:
    """The runtime's definitions port: add, change, remove, read and list the definitions of the agent, answered by the engine's definitions door."""
    return DefinitionsLinkAdapter(new_definitions_adapter(service))
