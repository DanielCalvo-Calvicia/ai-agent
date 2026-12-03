import threading
from typing import Any, Dict, Mapping, Optional

from shared_logging import get_logger

from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.message_trace_port import MessageTracePort
from session_runtime.application.runtime.trace.silent_message_trace import SilentMessageTrace
from session_runtime.application.runtime.trace.trace_event_type import TraceEventType

logger = get_logger(__name__)


# Used by: `FlowRunner`, `StepAttempts`, `RecordingModelCaller`, `ProfileRunner`, `MessageService`, `TracingModelObserver`, `TracingTools`, `FlowBuilder`; the
# tests also use it.
# Path: session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/runtime/flow/step_attempts.py,
# session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/runtime/profile/profile_runner.py,
# session_runtime/application/runtime/session/message_service.py, session_runtime/application/runtime/trace/tracing_model_observer.py,
# session_runtime/application/runtime/trace/tracing_tools.py, session_runtime/application/selector/flow_builder.py
# Used for: The trace of ONE message as the code that runs it uses it: the step and the attempt that are running (so an event of a model call or a tool call
# knows where it belongs), the next number of a child of the running step ...
class FlowTrace:
    """The trace of ONE message as the code that runs it uses it: the step and the attempt that are running (so an event of a model call or a tool call knows where it belongs), the
    next number of a child of the running step (`triage/1/model/2`), the time (through the clock port, so a test can move it) and the one place where an event is written. **An event
    never breaks the message**: a failure to record is logged by its type and swallowed. When the trace is not active (the traces switch is off) every method does nothing and nothing
    is built: the caller asks `active` before it builds the data of an event."""

    _trace: MessageTracePort
    _clock: Optional[ClockPort]
    _lock: threading.Lock
    _step: str
    _attempt: int
    _counters: Dict[str, int]
    _stopped: bool

    def __init__(self, trace: MessageTracePort, clock: Optional[ClockPort] = None) -> None:
        self._trace = trace
        self._clock = clock
        self._lock = threading.Lock()
        self._step = ""
        self._attempt = 0
        self._counters = {}
        self._stopped = False

    @classmethod
    def silent(cls) -> "FlowTrace":
        """A trace that records nothing: what a message has when nobody asked for a trace."""
        return cls(SilentMessageTrace(""))

    @property
    def trace_id(self) -> str:
        return self._trace.trace_id

    @property
    def active(self) -> bool:
        return self._trace.active

    @property
    def stopped(self) -> bool:
        """True once the flow was said to stop (a failure, a pause or a refusal): the message that ends later does not say it again."""
        with self._lock:
            return self._stopped

    def now(self) -> float:
        """Seconds from the clock that never goes back, for timing a step, a call or a message; zero without a clock."""
        if self._clock is None:
            return 0.0
        return self._clock.monotonic()

    def elapsed_milliseconds(self, started: float) -> int:
        return max(
            0,
            round((self.now() - started) * 1000),
        )

    def begin_step(self, step_name: str, attempt: int) -> None:
        """The step and the attempt that are running now: what the events of its model calls and tool calls belong to."""
        with self._lock:
            self._step = step_name
            self._attempt = attempt

    def child_node(self, kind: str) -> str:
        """The place of the next child of the running step in the tree: `<step>/<attempt>/<kind>/<number>`; a retry or a loop is the same path with the next number."""
        with self._lock:
            step_name = self._step or "run"
            key = f"{step_name}/{self._attempt}/{kind}"
            number = self._counters.get(key, 0) + 1
            self._counters[key] = number
        return f"{key}/{number}"

    def step_node(self, step_name: str, attempt: int) -> str:
        return f"{step_name}/{attempt}"

    def emit(self, event_type: TraceEventType, node: str, event_data: Optional[Mapping[str, Any]] = None, step: Optional[str] = None, attempt: Optional[int] = None) -> None:
        """Writes one event. `step` and `attempt` default to the ones that are running."""
        if not self._trace.active:
            return
        with self._lock:
            running_step = self._step
            running_attempt = self._attempt
        if step is None:
            step = running_step
        if attempt is None:
            attempt = running_attempt
        try:
            self._trace.emit(
                event_type.value,
                node,
                event_data,
                step,
                attempt,
            )
        except Exception as error:
            logger.warning(
                "Trace event not recorded",
                error_type=type(error).__name__,
            )

    def mark_stopped(self) -> None:
        with self._lock:
            self._stopped = True
