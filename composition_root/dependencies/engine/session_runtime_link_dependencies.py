from typing import Optional

from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.ids_port import IdsPort
from engine.application.ports.outbound.random_port import RandomPort
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort
from engine.application.services.model.model_call_service import ModelCallService
from engine.application.services.platform.platform_service import PlatformService
from engine.application.services.tools.tools_service import ToolsService
from engine.application.services.usage.usage_report import UsageReport
from engine.infrastructure.inbound.session_runtime_link.routes.configuration_adapter import ConfigurationAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.definitions_adapter import DefinitionsAdapter
from engine.application.catalog.packed_definitions_service import PackedDefinitionsService
from engine.infrastructure.inbound.session_runtime_link.routes.model_call_adapter import ModelCallAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.tools_adapter import ToolsAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.usage_adapter import UsageAdapter


def new_configuration_adapter(service: ConfigurationService) -> ConfigurationAdapter:
    return ConfigurationAdapter(service)


def new_model_call_adapter(llm: LLMOutboundPort, tools: Optional[McpToolsPort]) -> ModelCallAdapter:
    return ModelCallAdapter(
        ModelCallService(
            llm,
            tools,
        ),
    )


def new_tools_adapter(tools: McpToolsPort) -> ToolsAdapter:
    return ToolsAdapter(ToolsService(tools))


def new_usage_adapter(reporter: Optional[UsageReporterPort]) -> UsageAdapter:
    return UsageAdapter(UsageReport(reporter))


def new_platform_adapter(clock: ClockPort, ids: IdsPort, random_source: RandomPort, settings: SettingsPort, resources: ResourcePort,
                         packs: Optional[PackSourcePort] = None) -> PlatformAdapter:
    return PlatformAdapter(
        PlatformService(
            clock,
            ids,
            random_source,
            settings,
            resources,
            packs,
        ),
    )


def new_definitions_adapter(service: PackedDefinitionsService) -> DefinitionsAdapter:
    return DefinitionsAdapter(service)
