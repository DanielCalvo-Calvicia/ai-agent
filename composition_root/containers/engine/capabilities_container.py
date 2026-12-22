from dataclasses import dataclass
from typing import List, Optional

from composition_root.containers.engine.mcp_adapters import McpAdapters
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.dependencies.engine.llm_dependencies import new_llm
from composition_root.dependencies.engine.usage_dependencies import new_usage_reporter
from engine.application.dtos.outbound.tools import McpServer
from engine.application.ports.inbound.tool_activity_port import ToolActivityPort
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort


# Used by: `session_runtime_link()`, `create_app()`, `usage_link()`, `profile_runner()`, `session_service()`, `ProfileRuns`, `main()`, `main_packs()`; the tests
# also use it.
# Path: composition_root/containers/engine/session_runtime_link_container.py, composition_root/containers/service_container.py,
# composition_root/containers/session_runtime/engine_link_container.py, composition_root/containers/session_runtime/services_container.py,
# scripts/run_profile.py
# Used for: What the engine can do: ask a model and report the usage.
@dataclass(frozen=True)
class CapabilitiesContainer:
    """What the engine can do: ask a model and report the usage. The MCP tools are the third capability, but they depend on what was assembled (which servers can be used), so
    `mcp` builds them after the assembly. `real` builds the adapters the service runs with; a test builds this with a fake model."""
    llm: LLMOutboundPort
    usage_reporter: Optional[UsageReporterPort] = None       # None unless the LANGFUSE_* keys are set

    @classmethod
    def real(cls, settings: SettingsPort) -> "CapabilitiesContainer":
        return cls(
            llm=new_llm(settings),
            usage_reporter=new_usage_reporter(settings),
        )

    def mcp(self, servers: List[McpServer], activity: ToolActivityPort, platform: PlatformContainer) -> McpAdapters:
        return McpAdapters.build(
            servers,
            activity,
            platform.settings,
            platform.clock,
        )
