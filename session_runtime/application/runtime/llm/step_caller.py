from typing import Dict, List, Mapping, Optional, Sequence

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.application.runtime.llm.recording_model_caller import RecordingModelCaller
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from session_runtime.application.runtime.llm.request_builder import RequestBuilder
from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.llm._shared.intent.intent import Intent
from engine.domain.base_objects.llm.request.response_format.response_format import ResponseFormat
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.base_objects.step.step import Step


# Used by: `AnswerChecker`, `FlowBuilder`, `ActionAsker`, `CodeStepContext`, `StepBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/answer_checker.py, session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/steps/code/action_asker.py,
# session_runtime/application/runtime/steps/code/code_step_context.py, session_runtime/application/selector/step_builder.py
# Used for: The call of ONE step: the models of the step in this flow, the request, the call.
class StepCaller:
    """The call of ONE step: the models of the step in this flow, the request, the call. The user message is already written (what a step is told is T-10.6); this
    chooses, builds and sends. One is made for each message and flow, with the tools servers the flow's scope allows (`server_names`, for the actions schema), the
    text of each step's prompt and what the profile does to it. It was `PhaseRunner.run_phase` and `run_action`."""

    _chooser: ModelChooser
    _builder: RequestBuilder
    _caller: RecordingModelCaller
    _answer_schema: AnswerSchema
    _flow_name: str
    _step_texts: Dict[str, str]
    _overrides: Dict[str, PromptOverride]
    _server_names: List[str]

    def __init__(self, chooser: ModelChooser, builder: RequestBuilder, caller: RecordingModelCaller, answer_schema: AnswerSchema, flow_name: str,
                 step_texts: Optional[Mapping[str, str]] = None, prompt_overrides: Optional[Mapping[str, PromptOverride]] = None,
                 server_names: Sequence[str] = ()) -> None:
        self._chooser = chooser
        self._builder = builder
        self._caller = caller
        self._answer_schema = answer_schema
        self._flow_name = flow_name
        self._step_texts = dict(step_texts or {})
        self._overrides = dict(prompt_overrides or {})
        self._server_names = list(server_names)

    def call(self, step_name: str, step_id: int, prompt_file: Optional[str], default_models: Optional[FallbackList], intent: Intent, user_message: str,
             response_format: Optional[ResponseFormat] = None, tool_definitions: Sequence[ToolDefinition] = (), tools: Optional[McpToolsPort] = None,
             action_id: Optional[str] = None) -> Response:
        """One call for a step that is not a declared `Step` (the answer check of the runtime), or the general form of the two below. `tool_definitions` are the
        tools the model is told about and `tools` is what runs them when it asks (the scoped tools of the step)."""
        models = self._chooser.models_for(self._flow_name, step_name, default_models)
        request = self._builder.for_step(
            intent,
            models.first,
            user_message,
            prompt_file,
            self._step_texts.get(step_name),
            self._overrides.get(step_name),
            response_format,
            tool_definitions,
        )
        return self._caller.send(
            request,
            step_name,
            step_id,
            models.first,
            models.fallbacks,
            action_id,
            tools,
        )

    def call_step(self, step: Step, user_message: str, server_names: Optional[Sequence[str]] = None,
                  read_only_server_names: Sequence[str] = ()) -> Response:
        """The whole answer of a step (its `answer` pieces). `server_names` are the servers this step may name in its actions (the flow's when None)."""
        answer = self._answer_of(step)
        names = self._server_names if server_names is None else server_names
        format_ = ResponseFormat.of(
            step.format_name.value,
            self._answer_schema.for_pieces(answer, names, read_only_server_names),
        )
        return self._call_declared(step, user_message, format_)

    def call_action(self, step: Step, user_message: str, tool_definitions: Sequence[ToolDefinition] = (), tools: Optional[McpToolsPort] = None,
                    action_id: Optional[str] = None) -> Response:
        """One call that processes ONE action (the worker, the operator, the data engineer): the answer is the actions schema."""
        answer = self._answer_of(step)
        if answer.schema_file is None:
            raise ConfigError(f"the step {step.name.value!r} is not run once per action: it has no answer.schema_file")
        format_ = ResponseFormat.of(
            step.format_name.value,
            self._answer_schema.for_actions(answer.schema_file, self._server_names),
        )
        return self._call_declared(step, user_message, format_, tool_definitions, tools, action_id)

    # -----------------------------------------------

    @staticmethod
    def _answer_of(step: Step):
        if step.answer is None or step.format_name is None or step.intent is None or step.prompt is None:
            raise ConfigError(f"the step {step.name.value!r} calls no model")
        return step.answer

    def _call_declared(self, step: Step, user_message: str, response_format: ResponseFormat, tool_definitions: Sequence[ToolDefinition] = (),
                       tools: Optional[McpToolsPort] = None, action_id: Optional[str] = None) -> Response:
        return self.call(
            step.name.value,
            step.id.value,
            step.prompt.file,
            step.default_models,
            step.intent,
            user_message,
            response_format,
            tool_definitions,
            tools,
            action_id,
        )
