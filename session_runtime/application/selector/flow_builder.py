from dataclasses import replace
from typing import Mapping, Optional, Sequence

from session_runtime.application.runtime.flow.answer_checker import AnswerChecker
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.built_flow import BuiltFlow
from session_runtime.application.runtime.flow.clarifier import Clarifier
from session_runtime.application.runtime.flow.flow_runner import FlowRunner
from session_runtime.application.runtime.flow.pause_maker import PauseMaker
from session_runtime.application.runtime.flow.resume_handler import ResumeHandler
from session_runtime.application.runtime.flow.step_attempts import StepAttempts
from session_runtime.application.runtime.llm.call_recorder import CallRecorder
from session_runtime.application.runtime.model.fallback_caller import FallbackCaller
from session_runtime.application.runtime.model.model_caller import ModelCaller
from session_runtime.application.runtime.llm.recording_model_caller import RecordingModelCaller
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from session_runtime.application.runtime.llm.request_builder import RequestBuilder
from session_runtime.application.runtime.model.retry_wait import RetryWait
from session_runtime.application.runtime.model.retrying_caller import RetryingCaller
from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
from session_runtime.application.runtime.llm.schemas.schema_loader import SchemaLoader
from session_runtime.application.runtime.llm.step_caller import StepCaller
from session_runtime.application.runtime.llm.system_prompt_builder import SystemPromptBuilder
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.model_port import ModelPort
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.ports.outbound.random_port import RandomPort
from session_runtime.application.ports.outbound.resource_port import ResourcePort
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.runtime.steps.code.code_step_context import CodeStepContext
from session_runtime.application.runtime.steps.code.helpers.code_steps import build_code_step
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.application.runtime.steps.runtime_prompts.answer_checker_prompt import AnswerCheckerPrompt
from session_runtime.application.selector.step_builder import StepBuilder
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.selector.tool_scopes import ToolScopes
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.runtime.trace.tracing_tools import TracingTools
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import DEFAULT_MOVEMENT_LIMITS, MovementLimits
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.base_objects.step.value_objects.step_kind import StepKind


# Used by: `new_profile_runner()`, `ProfileRunner`, `ConfigurationSelector`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/profile_dependencies.py, session_runtime/application/runtime/profile/profile_runner.py,
# session_runtime/application/selector/configuration_selector.py
# Used for: Builds, for ONE message, the runner of the flow a profile runs: the models of the profile for each step, the tools each step may use (every level
# that is set allows them), the prompt of each step with what the profile does to it, ...
class FlowBuilder:
    """Builds, for ONE message, the runner of the flow a profile runs: the models of the profile for each step, the tools each step may use (every level that is set
    allows them), the prompt of each step with what the profile does to it, and the metrics of the message. It is made once with what lives as long as the service
    (the configuration, the ports, the settings) and `build` is called for each message. The servers a step may use are worked out from its scope here, so a step never
    sees a tool its scope does not allow. It was the constructor of `Pipeline` and `Flow.build_steps`."""

    _config: AgentConfiguration
    _model: ModelPort
    _tools: Optional[ToolsPort]
    _server_names: List[str]
    _resources: ResourcePort
    _clock: ClockPort
    _activity: ContextToolActivity
    _settings: RuntimeSettings
    _random: RandomPort
    _overrides: Mapping[str, Mapping[str, PromptOverride]]
    _limits: MovementLimits
    _loader: SchemaLoader

    def __init__(self, config: AgentConfiguration, model: ModelPort, mcp_tools: Optional[ToolsPort], server_names: Sequence[str], resources: ResourcePort,
                 clock: ClockPort, activity: ContextToolActivity, settings: RuntimeSettings,
                 random: RandomPort, prompt_overrides: Optional[Mapping[str, Mapping[str, PromptOverride]]] = None,
                 limits: MovementLimits = DEFAULT_MOVEMENT_LIMITS) -> None:
        self._config = config
        self._model = model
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

    def build(self, profile: Profile, metrics: MessageMetrics, trace: Optional[FlowTrace] = None) -> FlowRunner:
        if trace is None:
            trace = FlowTrace.silent()
        flow = self._config.flow_of(profile)
        scopes = ToolScopes(profile, flow)
        flow_servers = ToolServers(
            scopes.server_names(self._server_names),
            self._traced(
                scopes.tools_for(self._tools),
                trace,
            ),
        )
        retry_wait = RetryWait(self._settings, self._clock)
        model_caller = RecordingModelCaller(
            ModelCaller(
                RetryingCaller(self._model, self._settings, retry_wait),
                FallbackCaller(self._model),
                self._clock,
            ),
            CallRecorder(metrics),
            trace,
        )
        chooser = ModelChooser(profile, self._config.model_sets)
        builder = RequestBuilder(SystemPromptBuilder(
            self._resources,
            self._clock,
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
            self._traced(
                scopes.tools_for(self._tools),
                trace,
            ),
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
                self._traced(
                    scopes.tools_for(self._tools, declared.name.value),
                    trace,
                ),
            )
            code_function = None
            if declared.kind is StepKind.CODE:
                code_function = build_code_step(
                    declared,
                    replace(
                        context,
                        servers=step_servers,
                        tools=self._traced(
                            scopes.tools_for(self._tools, declared.name.value),
                            trace,
                        ),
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
            StepAttempts(self._settings, trace),
            PauseMaker(clarifier, flow),
            ResumeHandler(checker, flow),
            trace,
        )

    def _traced(self, tools: Optional[ToolsPort], trace: FlowTrace) -> Optional[ToolsPort]:
        """The tools of a step with their calls written into the trace; the same tools when the trace is off or there are none."""
        if tools is None or not trace.active:
            return tools
        return TracingTools(tools, trace, self._activity)
