from typing import Any, Dict, Optional

from shared_logging import get_logger

from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.runtime.trace.helpers.diff_state import diff_state
from session_runtime.application.runtime.trace.helpers.plain_state import plain_state
from session_runtime.application.runtime.trace.trace_event_type import TraceEventType
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from engine.domain.operations.failure.failure_kind import FailureKind

logger = get_logger(__name__)


# Used by: `FlowRunner`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/selector/flow_builder.py
# Used for: Runs a step again while its answer says `retry` or `error`, up to `AI_AGENT_MAX_ATTEMPTS` runs in all, when the place of the step in the flow asks
# for it (`retry_on_status`).
class StepAttempts:
    """Runs a step again while its answer says `retry` or `error`, up to `AI_AGENT_MAX_ATTEMPTS` runs in all, when the place of the step in the flow asks for it
    (`retry_on_status`). A step that keeps saying so is a failure (`reported_error`): the model marked its own answer as an error and kept failing. When the trace is on it writes
    each run of a step: what it started with (the fields it declares it reads, with their values), what it wrote (the state before and after as a difference) and how it ended; with
    the trace off it does exactly what it did before and builds nothing."""

    _settings: RuntimeSettings
    _trace: FlowTrace

    def __init__(self, settings: RuntimeSettings, trace: Optional[FlowTrace] = None) -> None:
        self._settings = settings
        if trace is None:
            trace = FlowTrace.silent()
        self._trace = trace

    def run(self, step: RunnableStep, state: FlowState) -> None:
        attempts = self._settings.max_attempts()
        for attempt in range(1, attempts + 1):
            self._run_once(step, state, attempt)
            if not (step.retry_on_status and state.next_step_says_retry()):
                return
            logger.warning("Step reported retry or error", step=step.name, attempt=attempt)
            self._trace.emit(
                TraceEventType.STEP_ATTEMPT,
                self._trace.step_node(step.name, attempt),
                {
                    "attempt": attempt,
                    "status": "retry",
                },
                step.name,
                attempt,
            )
        raise AgentFailure(FailureKind.REPORTED_ERROR, step.name)

    def _run_once(self, step: RunnableStep, state: FlowState, attempt: int) -> None:
        if not self._trace.active:
            step.run(state)
            return
        self._trace.begin_step(step.name, attempt)
        node = self._trace.step_node(step.name, attempt)
        started = self._trace.now()
        state_before = self._plain(state)
        pause_condition = None
        if step.pause_if is not None:
            pause_condition = step.pause_if.value
        self._trace.emit(
            TraceEventType.STEP_STARTED,
            node,
            {
                "reads": self._declared_reads(step, state_before),
                "tool_servers": list(step.tool_servers),
                "pause_if": pause_condition,
            },
            step.name,
            attempt,
        )
        try:
            step.run(state)
        except Exception as error:
            failure_kind = "error"
            if isinstance(error, AgentFailure):
                failure_kind = error.kind.value
            self._trace.emit(
                TraceEventType.STEP_ENDED,
                node,
                {
                    "status": "failed",
                    "failure_kind": failure_kind,
                    "error_type": type(error).__name__,
                    "duration_ms": self._trace.elapsed_milliseconds(started),
                },
                step.name,
                attempt,
            )
            raise
        state_diff = self._state_diff(state_before, state)
        if state_diff is not None:
            self._trace.emit(
                TraceEventType.STEP_STATE_WRITTEN,
                node,
                state_diff,
                step.name,
                attempt,
            )
        status = "ok"
        if step.retry_on_status and state.next_step_says_retry():
            status = "retry"
        self._trace.emit(
            TraceEventType.STEP_ENDED,
            node,
            {
                "status": status,
                "duration_ms": self._trace.elapsed_milliseconds(started),
            },
            step.name,
            attempt,
        )

    @staticmethod
    def _plain(state: FlowState) -> Optional[Dict[str, Any]]:
        """The state as plain data for the trace, or None when it cannot be read: the trace never changes what a step does, so a failure here is logged by its type and swallowed."""
        try:
            return plain_state(state)
        except Exception as error:
            logger.warning(
                "State not written to the trace",
                error_type=type(error).__name__,
            )
            return None

    @staticmethod
    def _declared_reads(step: RunnableStep, state_before: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """The fields the step declares it reads, with their values (empty when the state could not be read)."""
        declared_reads: Dict[str, Any] = {}
        if state_before is None:
            return declared_reads
        for key, field_name in step.reads:
            declared_reads[key] = state_before.get(field_name)
        return declared_reads

    def _state_diff(self, state_before: Optional[Dict[str, Any]], state: FlowState) -> Optional[Dict[str, Any]]:
        """What the step did to the state, or None when it cannot be told."""
        if state_before is None:
            return None
        state_after = self._plain(state)
        if state_after is None:
            return None
        try:
            return diff_state(
                state_before,
                state_after,
            )
        except Exception as error:
            logger.warning(
                "State difference not written to the trace",
                error_type=type(error).__name__,
            )
            return None
