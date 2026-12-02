from typing import Any, Callable, Optional

from session_runtime.application.runtime.llm.step_caller import StepCaller
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.application.runtime.steps.helpers.named_functions import named_function
from session_runtime.domain.operations.flow.plain_apply import PlainApply
from session_runtime.domain.operations.flow.plain_input import PlainInput
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.flow.value_objects.step_ref import StepRef
from engine.domain.base_objects.step.step import Step
from engine.domain.base_objects.step.value_objects.step_kind import StepKind


# Used by: `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py
# Used for: A domain `Step` turned into what a flow runs.
class StepBuilder:
    """A domain `Step` turned into what a flow runs. A step that calls a model once is run by `_llm_function`; a code step is the function the caller gives for it (the
    flow builder makes those: they need the tools, the metrics and the scope); a step run once per action is not a position of a flow, it is run by the action
    executor, so a flow that lists one is refused. It was `build_step_function` of `runtime/step/build.py`."""

    _caller: StepCaller
    _text: ModelInputText

    def __init__(self, caller: StepCaller, text: ModelInputText) -> None:
        self._caller = caller
        self._text = text

    def build(self, step: Step, ref: StepRef, servers: ToolServers, code_function: Optional[Callable[[FlowState], None]] = None) -> RunnableStep:
        """The step at the place `ref` gives it in a flow. `servers` are the servers its scope allows; `code_function` is the function of a code step."""
        if step.kind is StepKind.LLM_PER_ACTION:
            raise ConfigError(f"step {step.name.value!r} is run once per action by the action executor: a flow cannot list it")
        if step.kind is StepKind.CODE:
            if code_function is None:
                raise ConfigError(f"step {step.name.value!r} is plain code and no function was given for it")
            run = code_function
        else:
            run = self._llm_function(step, servers)
        declared_reads = []
        for declared in step.reads:
            declared_reads.append((declared.key, declared.field.value))
        return RunnableStep(
            step.name.value,
            run,
            ref.pause_if,
            ref.retry_on_status,
            step.id.value,
            tuple(declared_reads),
            tuple(servers.names()),
        )

    def _llm_function(self, step: Step, servers: ToolServers) -> Callable[[FlowState], None]:
        """The work of a step that calls a model: it builds what the model is told (the function the declaration names, or its list of fields), asks, and writes the
        answer into the state (the function the declaration names, or its list of fields). `servers` are the ones this step may use (its scope): they are shown to the
        model and named in the schema of its actions, worked out at every run because a server may go down between messages. It was `LlmStep`."""
        named_functions = step.functions

        if named_functions.input is not None:
            build_input_for_model = named_function("input", named_functions.input.value)
        else:
            plain_input = PlainInput(step.reads)

            def build_input_for_model(state: FlowState, step_servers: ToolServers) -> Any:
                return plain_input(state)

        if named_functions.apply is not None:
            apply_answer_to_state = named_function("apply", named_functions.apply.value)
        else:
            written_field_names = []
            for written_field in step.writes:
                written_field_names.append(written_field.value)
            apply_answer_to_state = PlainApply(written_field_names, step.write_always)

        def run_step(state: FlowState) -> None:
            what_the_model_is_told = build_input_for_model(state, servers)
            server_names = servers.names()
            read_only_server_names = servers.names(read_only_only=True)
            response = self._caller.call_step(
                step,
                self._text.of(what_the_model_is_told),
                server_names,
                read_only_server_names,
            )
            apply_answer_to_state(state, response)

        return run_step
