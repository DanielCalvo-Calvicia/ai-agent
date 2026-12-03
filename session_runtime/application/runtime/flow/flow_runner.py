from typing import List, Optional, Sequence

from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.built_flow import BuiltFlow
from session_runtime.application.runtime.flow.pause_maker import PauseMaker
from session_runtime.application.runtime.flow.resume_handler import ResumeHandler
from session_runtime.application.runtime.flow.step_attempts import StepAttempts
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.runtime.trace.trace_event_type import TraceEventType
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.llm.request.message.message import Message
from session_runtime.domain.operations.flow.pause_conditions import pause_condition_holds


# Used by: `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py
# Used for: Runs one flow: the steps in order, stopping to ask the user when a step leaves the flow waiting, and resuming from the step that waited when the
# next message answers.
class FlowRunner:
    """Runs one flow: the steps in order, stopping to ask the user when a step leaves the flow waiting, and resuming from the step that waited when the next message
    answers. It knows nothing about a particular flow: the steps, the rules of each place, the hooks and the result come from the flow it is given. One is made for each
    message (with the models, the tools and the metrics of that message). It was the `Pipeline`; the jump after a step is gone (no flow file uses it)."""

    _built: BuiltFlow
    _attempts: StepAttempts
    _pause_maker: PauseMaker
    _resume: ResumeHandler
    _trace: FlowTrace

    def __init__(self, built: BuiltFlow, attempts: StepAttempts, pause_maker: PauseMaker, resume_handler: ResumeHandler,
                 trace: Optional[FlowTrace] = None) -> None:
        self._built = built
        self._attempts = attempts
        self._pause_maker = pause_maker
        self._resume = resume_handler
        if trace is None:
            trace = FlowTrace.silent()
        self._trace = trace

    @property
    def flow_name(self) -> str:
        return self._built.name

    def new_state(self, message: str, history: List[Message]) -> FlowState:
        return self._built.new_state(
            message,
            list(history),
        )

    def run(self, message: str, history: Optional[List[Message]] = None, paused: Optional[PausedRun] = None, state: Optional[FlowState] = None) -> FlowResult:
        """A new message runs through every step. When a run is waiting for the user, the message is its answer instead. `state` is a state the caller prepared (what a
        client handed over); without it the flow starts a fresh one."""
        if paused is not None:
            return self._resume.resume(
                paused,
                message,
                list(history or []),
                self.run_from,
            )
        if state is None:
            state = self.new_state(message, history or [])
        return self.run_from(0, state)

    def run_from(self, start: int, state: FlowState) -> FlowResult:
        steps = self._built.steps
        for index in range(
            start,
            len(steps),
        ):
            step = steps[index]
            try:
                self._attempts.run(step, state)
            except Exception as error:
                self._stopped_by_failure(steps, index, error)
                raise
            if step.pause_if is not None and pause_condition_holds(step.pause_if, state):
                paused_result = self._pause_maker.make(state, index, step.name)
                self._stopped_waiting(steps, index)
                return self._tag(paused_result, state)
        return self._tag(
            self._built.build_result(state),
            state,
        )

    def _stopped_by_failure(self, steps: Sequence[RunnableStep], index: int, error: Exception) -> None:
        """The trace says the flow stopped because a step failed, and which steps were not run."""
        if not self._trace.active:
            return
        failure_kind = "error"
        if isinstance(error, AgentFailure):
            failure_kind = error.kind.value
        self._trace.emit(
            TraceEventType.FLOW_STOPPED,
            "flow",
            {
                "kind": "failure",
                "failure_kind": failure_kind,
                "step": steps[index].name,
            },
            steps[index].name,
        )
        self._trace.mark_stopped()
        self._skip_the_rest(steps, index + 1, "an earlier step failed")

    def _stopped_waiting(self, steps: Sequence[RunnableStep], index: int) -> None:
        """The trace says the flow stopped to ask the user, and which steps were not run."""
        if not self._trace.active:
            return
        reason = ""
        if steps[index].pause_if is not None:
            reason = steps[index].pause_if.value
        self._trace.emit(
            TraceEventType.FLOW_STOPPED,
            "flow",
            {
                "kind": "paused",
                "reason": reason,
                "step": steps[index].name,
            },
            steps[index].name,
        )
        self._trace.mark_stopped()
        self._skip_the_rest(steps, index + 1, "the flow is waiting for the user")

    def _skip_the_rest(self, steps: Sequence[RunnableStep], first: int, reason: str) -> None:
        for later in steps[first:]:
            self._trace.emit(
                TraceEventType.STEP_SKIPPED,
                self._trace.step_node(later.name, 0),
                {"reason": reason},
                later.name,
                0,
            )

    def _tag(self, flow_result: FlowResult, state: FlowState) -> FlowResult:
        """Says which flow produced the result and with which state."""
        flow_result.flow = self._built.name
        flow_result.state = state
        return flow_result
