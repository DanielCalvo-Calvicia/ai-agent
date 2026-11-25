from typing import Any, List, Mapping

from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.application.ports.outbound.random_port import RandomPort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.services.settings.agent_settings import AgentSettings
from engine.application.services.tools.context_tool_activity import ContextToolActivity
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.selector.flow_builder import FlowBuilder
from session_runtime.application.selector.state_inputs import StateInputs


def new_profile_runner(
    configuration: AgentConfiguration,
    llm: LLMOutboundPort,
    tools: McpToolsPort,
    server_names: List[str],
    resources: ResourcePort,
    clock: ClockPort,
    activity: ContextToolActivity,
    settings: SettingsPort,
    random: RandomPort,
    prompt_overrides: Mapping[str, Mapping[str, Any]],
) -> ProfileRunner:
    """Runs ONE profile for one message, with no session and no token check: what `scripts/run_profile.py` uses (the service puts the gates in front of it)."""
    builder = FlowBuilder(
        configuration,
        llm,
        tools,
        server_names,
        resources,
        clock,
        activity,
        AgentSettings(settings),
        random,
        prompt_overrides,
    )
    return ProfileRunner(
        configuration,
        builder,
        StateInputs(AgentSettings(settings)),
    )
