from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.mcp_adapters import McpAdapters
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.session_runtime.engine_link_container import configuration_link, engine_link, model_link, tools_link, usage_link
from composition_root.dependencies.engine.catalog_dependencies import new_fixed_configuration_service
from composition_root.dependencies.session_runtime.profile_dependencies import new_profile_runner
from composition_root.dependencies.session_runtime.session_dependencies import new_session_service
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.ports.outbound.activity_port import ActivityPort
from session_runtime.application.ports.outbound.trace_port import TracePort
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.runtime.session.session_service import SessionService
from session_runtime.application.selector.configuration_selector import ConfigurationSelector
from engine.application.catalog.configuration_service import ConfigurationService
from typing import Optional


def profile_runner(
    platform: PlatformContainer,
    capabilities: CapabilitiesContainer,
    assembly: AssemblyResult,
    activity: ContextToolActivity,
    mcp: McpAdapters,
) -> ProfileRunner:
    """Runs ONE profile for one message, with no session and no token check: what `scripts/run_profile.py` uses (the service puts the gates in front of it)."""
    link = engine_link(platform)
    return new_profile_runner(
        assembly.configuration,
        model_link(capabilities.llm),
        tools_link(mcp),
        mcp.server_names,
        link.resources,
        link.clock,
        activity,
        link.settings,
        link.random,
        assembly.prompt_overrides,
    )


def session_service(
    platform: PlatformContainer,
    capabilities: CapabilitiesContainer,
    assembly: AssemblyResult,
    activity: ContextToolActivity,
    mcp: McpAdapters,
    configuration: Optional[ConfigurationService] = None,
    trace: Optional[TracePort] = None,
    registry: Optional[SessionRegistry] = None,
    dashboard_activity: Optional[ActivityPort] = None,
) -> SessionService:
    """The application, wired: the `SessionService` that serves the CURRENT configuration snapshot of the engine (`configuration`; when none is given, the assembly it is given as a
    snapshot that never changes). Nothing here is a singleton: one `ContextToolActivity` is made and given both to the MCP adapter (which reports into it) and to the flows (which read
    it)."""
    link = engine_link(platform)
    model = model_link(capabilities.llm)
    if configuration is None:
        configuration = new_fixed_configuration_service(assembly)
    selector = ConfigurationSelector(
        configuration_link(configuration),
        model,
        tools_link(mcp),
        mcp.server_names,
        link.resources,
        link.clock,
        activity,
        link.settings,
        link.random,
    )
    return new_session_service(
        selector,
        model,
        link.settings,
        link.prices,
        link.ids,
        usage_link(capabilities),
        trace,
        link.clock,
        registry,
        dashboard_activity,
    )
