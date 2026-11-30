from session_runtime.application.runtime.flow.clarifier import Clarifier
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.flow.value_objects.hook_name import HookName
from engine.domain.base_objects.flow.value_objects.pause_kind import PauseKind


# Used by: `FlowRunner`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/selector/flow_builder.py
# Used for: When a step leaves the flow waiting, makes the run that is kept for the next message: the state, the step that must run again, what was asked
# (information, or a yes or a no before anything runs) and the question, written by the ...
class PauseMaker:
    """When a step leaves the flow waiting, makes the run that is kept for the next message: the state, the step that must run again, what was asked (information, or
    a yes or a no before anything runs) and the question, written by the clarifier. The result of the message is that question."""

    _clarifier: Clarifier
    _flow: Flow

    def __init__(self, clarifier: Clarifier, flow: Flow) -> None:
        self._clarifier = clarifier
        self._flow = flow

    def make(self, state: FlowState, step_index: int, step_name: str) -> FlowResult:
        if self._flow.on_pause is not HookName.USER_CLARIFICATION:
            raise ConfigError(f"flow {self._flow.name.value!r}: step {step_name!r} can ask the user, but the flow has no on_pause hook")
        kind = PauseKind.INPUT
        if state.needs_confirmation():
            kind = PauseKind.CONFIRMATION
        question = self._clarifier.ask(state)
        return FlowResult(
            reply=question,
            paused=PausedRun(
                state,
                step_index,
                kind,
                question,
                state.items_to_ask(),
                flow=self._flow.name.value,
            ),
        )
