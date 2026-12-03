from abc import ABC, abstractmethod
from typing import Any, Mapping, Optional


# Used by: `TracePort`, `FlowTrace`, `RedactingMessageTrace`, `RedactingTrace`, `SilentMessageTrace`, `MemoryMessageTrace`, `MemoryTraceStore`, `NoTrace`.
# Path: session_runtime/application/ports/outbound/trace_port.py, session_runtime/application/runtime/trace/flow_trace.py,
# session_runtime/application/runtime/trace/redacting_message_trace.py, session_runtime/application/runtime/trace/redacting_trace.py,
# session_runtime/application/runtime/trace/silent_message_trace.py, session_runtime/infrastructure/outbound/trace/memory_message_trace.py,
# session_runtime/infrastructure/outbound/trace/memory_trace_store.py, session_runtime/infrastructure/outbound/trace/no_trace.py
# Used for: The trace of ONE message, as the code that runs it sees it: it says whether anybody records (`active`: build an event's data only when it is true)
# and it takes an event.
class MessageTracePort(ABC):
    """The trace of ONE message, as the code that runs it sees it: it says whether anybody records (`active`: build an event's data only when it is true) and it takes an event.
    An event never raises into the message: recording is optional and a failure to record is swallowed by the adapter. The data of an event is plain JSON-ready data."""

    @property
    @abstractmethod
    def trace_id(self) -> str:
        """The id under which this message is recorded (the request id, with a suffix when the same id was used twice)."""
        raise NotImplementedError

    @property
    @abstractmethod
    def active(self) -> bool:
        """True when events are kept; false for the adapter that does nothing."""
        raise NotImplementedError

    @abstractmethod
    def emit(self, event_type: str, node: str, event_data: Optional[Mapping[str, Any]] = None, step: str = "", attempt: int = 0) -> None:
        """Records one event of the message: its type, the place in the tree (`node`), the step and the attempt it belongs to, and its data (`event_data`)."""
        raise NotImplementedError
