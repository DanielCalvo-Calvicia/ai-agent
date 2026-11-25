from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.mcp_adapters import McpAdapters
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.dependencies.session_runtime.profile_dependencies import new_profile_runner
from composition_root.dependencies.session_runtime.session_dependencies import new_session_service
from engine.application.services.tools.context_tool_activity import ContextToolActivity
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.runtime.session.session_service import SessionService


def profile_runner(
    platform: PlatformContainer,
    capabilities: CapabilitiesContainer,
    assembly: AssemblyResult,
    activity: ContextToolActivity,
    mcp: McpAdapters,
) -> ProfileRunner:
    """Runs ONE profile for one message, with no session and no token check: what `scripts/run_profile.py` uses (the service puts the gates in front of it)."""
    return new_profile_runner(
        assembly.configuration,
        capabilities.llm,
        mcp.tools,
        mcp.server_names,
        platform.resources,
        platform.clock,
        activity,
        platform.settings,
        platform.random,
        assembly.prompt_overrides,
    )


def session_service(
    platform: PlatformContainer,
    capabilities: CapabilitiesContainer,
    assembly: AssemblyResult,
    activity: ContextToolActivity,
    mcp: McpAdapters,
) -> SessionService:
    """The application, wired: the `SessionService` that serves the assembled configuration. Nothing here is a singleton: one `ContextToolActivity` is made and given both to
    the MCP adapter (which reports into it) and to the flows (which read it)."""
    runner = profile_runner(
        platform,
        capabilities,
        assembly,
        activity,
        mcp,
    )
    return new_session_service(
        assembly,
        runner,
        capabilities.llm,
        platform.settings,
        platform.resources,
        platform.ids,
        capabilities.usage_reporter,
    )
