from typing import Any, List, Mapping

from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.model_port import ModelPort
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.ports.outbound.random_port import RandomPort
from session_runtime.application.ports.outbound.resource_port import ResourcePort
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.selector.flow_builder import FlowBuilder
from session_runtime.application.selector.state_inputs import StateInputs


def new_profile_runner(
    configuration: AgentConfiguration,
    model: ModelPort,
    tools: ToolsPort,
    server_names: List[str],
    resources: ResourcePort,
    clock: ClockPort,
    activity: ContextToolActivity,
    settings: RuntimeSettings,
    random: RandomPort,
    prompt_overrides: Mapping[str, Mapping[str, Any]],
) -> ProfileRunner:
    """Runs ONE profile for one message, with no session and no token check: what `scripts/run_profile.py` uses (the service puts the gates in front of it)."""
    builder = FlowBuilder(
        configuration,
        model,
        tools,
        server_names,
        resources,
        clock,
        activity,
        settings,
        random,
        prompt_overrides,
    )
    return ProfileRunner(
        configuration,
        builder,
        StateInputs(settings),
    )
