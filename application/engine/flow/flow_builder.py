from dataclasses import replace
from typing import Mapping, Optional, Sequence

from application.engine.flow.answer_checker import AnswerChecker
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.built_flow import BuiltFlow
from application.engine.flow.clarifier import Clarifier
from application.engine.flow.flow_runner import FlowRunner
from application.engine.flow.pause_maker import PauseMaker
from application.engine.flow.resume_handler import ResumeHandler
from application.engine.flow.step_attempts import StepAttempts
from application.engine.llm.call_recorder import CallRecorder
from engine.application.services.clock.current_date_text import CurrentDateText
from application.gateways.model.fallback_caller import FallbackCaller
from application.gateways.model.model_caller import ModelCaller
from application.engine.llm.recording_model_caller import RecordingModelCaller
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from application.engine.llm.request_builder import RequestBuilder
from application.gateways.model.retry_wait import RetryWait
from application.gateways.model.retrying_caller import RetryingCaller
from application.engine.llm.schemas.answer_schema import AnswerSchema
from engine.application.services.files.schema_loader import SchemaLoader
from application.engine.llm.step_caller import StepCaller
from application.engine.llm.system_prompt_builder import SystemPromptBuilder
from application.engine.metrics.message_metrics import MessageMetrics
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.application.ports.outbound.random_port import RandomPort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.services.settings.agent_settings import AgentSettings
from application.engine.steps.code.code_step_context import CodeStepContext
from application.engine.steps.code.helpers.code_steps import build_code_step
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from application.engine.steps.runtime_prompts.answer_checker_prompt import AnswerCheckerPrompt
from application.engine.steps.step_builder import StepBuilder
from engine.application.services.tools.context_tool_activity import ContextToolActivity
from application.gateways.tools.tool_scopes import ToolScopes
from engine.application.services.tools.tool_servers import ToolServers
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import DEFAULT_MOVEMENT_LIMITS, MovementLimits
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.base_objects.step.value_objects.step_kind import StepKind


# Used by: `ProfileRunner`, `ApplicationServices`; the tests also use it.
# Path: application/engine/profile/profile_runner.py, composition_root/application_services.py
# Used for: Builds, for ONE message, the runner of the flow a profile runs: the models of the profile for each step, the tools each step may use (every level
# that is set allows them), the prompt of each step with what the profile does to it, ...
class FlowBuilder:
    """Builds, for ONE message, the runner of the flow a profile runs: the models of the profile for each step, the tools each step may use (every level that is set
    allows them), the prompt of each step with what the profile does to it, and the metrics of the message. It is made once with what lives as long as the service
    (the configuration, the ports, the settings) and `build` is called for each message. The servers a step may use are worked out from its scope here, so a step never
    sees a tool its scope does not allow. It was the constructor of `Pipeline` and `Flow.build_steps`."""

    _config: AgentConfiguration
    _llm: LLMOutboundPort
    _tools: Optional[McpToolsPort]
    _server_names: List[str]
    _resources: ResourcePort
    _clock: ClockPort
    _activity: ContextToolActivity
    _settings: AgentSettings
    _random: RandomPort
    _overrides: Mapping[str, Mapping[str, PromptOverride]]
    _limits: MovementLimits
    _loader: SchemaLoader

    def __init__(self, config: AgentConfiguration, llm: LLMOutboundPort, mcp_tools: Optional[McpToolsPort], server_names: Sequence[str], resources: ResourcePort,
                 clock: ClockPort, activity: ContextToolActivity, settings: AgentSettings,
                 random: RandomPort, prompt_overrides: Optional[Mapping[str, Mapping[str, PromptOverride]]] = None,
                 limits: MovementLimits = DEFAULT_MOVEMENT_LIMITS) -> None:
        self._config = config
        self._llm = llm
        self._tools = mcp_tools
        self._server_names = list(server_names)
        self._resources = resources
        self._clock = clock
        self._activity = activity
        self._settings = settings
        self._random = random
        self._overrides = prompt_overrides or {}
        self._limits = limits
        self._loader = SchemaLoader(resources)           # one cache for every message: the schemas do not change while the service runs

    def build(self, profile: Profile, metrics: MessageMetrics) -> FlowRunner:
        flow = self._config.flow_of(profile)
        scopes = ToolScopes(profile, flow)
        flow_servers = ToolServers(
            scopes.server_names(self._server_names),
            scopes.tools_for(self._tools),
        )
        retry_wait = RetryWait(self._settings, self._clock)
        model_caller = RecordingModelCaller(
            ModelCaller(
                RetryingCaller(self._llm, self._settings, retry_wait),
                FallbackCaller(self._llm),
                self._clock,
            ),
            CallRecorder(metrics),
        )
        chooser = ModelChooser(profile, self._config.model_sets)
        builder = RequestBuilder(SystemPromptBuilder(
            self._resources,
            CurrentDateText(self._clock),
        ))
        step_texts = {name: prompt.text for name, prompt in self._config.step_prompts.items()}
        caller = StepCaller(
            chooser,
            builder,
            model_caller,
            AnswerSchema(self._loader),
            flow.name.value,
            step_texts,
            self._overrides.get(profile.name.value),
            flow_servers.names(),
        )

        text = ModelInputText()
        steps = StepBuilder(caller, text)
        context = CodeStepContext(
            caller,
            flow_servers,
            scopes.tools_for(self._tools),
            self._activity,
            metrics,
            self._settings,
            text,
            self._config.steps,
            profile.settings.max_mcp_calls_per_message,
            self._random,
            self._limits,
        )
        runnable = []
        for ref in flow.steps:
            declared = self._config.step(ref.step.value)
            step_servers = ToolServers(
                scopes.server_names(self._server_names, declared.name.value),
                scopes.tools_for(self._tools, declared.name.value),
            )
            code_function = None
            if declared.kind is StepKind.CODE:
                code_function = build_code_step(
                    declared,
                    replace(
                        context,
                        servers=step_servers,
                        tools=scopes.tools_for(self._tools, declared.name.value),
                    ),
                )
            runnable.append(steps.build(declared, ref, step_servers, code_function))

        clarifier = Clarifier(chooser, builder, model_caller, flow.name.value)
        checker = AnswerChecker(
            caller,
            AnswerCheckerPrompt(text),
        )
        return FlowRunner(
            BuiltFlow(
                flow,
                tuple(runnable),
            ),
            StepAttempts(self._settings),
            PauseMaker(clarifier, flow),
            ResumeHandler(checker, flow),
        )
