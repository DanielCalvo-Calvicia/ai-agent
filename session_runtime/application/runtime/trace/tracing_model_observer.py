from session_runtime.application.ports.outbound.model_call_observer_port import ModelCallObserverPort
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.runtime.trace.trace_event_type import TraceEventType


# Used by: `RecordingModelCaller`.
# Path: session_runtime/application/runtime/llm/recording_model_caller.py
# Used for: Writes into the trace what happens inside ONE model call: a try that failed and will be repeated, and a fallback model that was tried.
class TracingModelObserver(ModelCallObserverPort):
    """Writes into the trace what happens inside ONE model call: a try that failed and will be repeated, and a fallback model that was tried. It belongs to the node of that call."""

    _trace: FlowTrace
    _node: str

    def __init__(self, trace: FlowTrace, node: str) -> None:
        self._trace = trace
        self._node = node

    def retrying(self, model_id: str, attempt: int, error_type: str, failure_kind: str) -> None:
        self._trace.emit(
            TraceEventType.MODEL_RETRY,
            self._node,
            {
                "model": model_id,
                "attempt": attempt,
                "error_type": error_type,
                "kind": failure_kind,
            },
        )

    def fell_back(self, chosen_model_id: str, fallback_model_id: str, failed: bool, error_type: str) -> None:
        self._trace.emit(
            TraceEventType.MODEL_FALLBACK,
            self._node,
            {
                "chosen_model": chosen_model_id,
                "fallback_model": fallback_model_id,
                "failed": failed,
                "error_type": error_type,
            },
        )
