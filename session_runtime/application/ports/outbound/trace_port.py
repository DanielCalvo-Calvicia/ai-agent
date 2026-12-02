from abc import ABC, abstractmethod

from session_runtime.application.ports.outbound.message_trace_port import MessageTracePort


# Used by: `session_service()`, `TraceContainer`, `new_session_service()`, `new_redacting_trace()`, `MessageService`, `RedactingTrace`, `MemoryTraceStore`,
# `NoTrace`.
# Path: composition_root/containers/session_runtime/services_container.py, composition_root/containers/session_runtime/trace_container.py,
# composition_root/dependencies/session_runtime/session_dependencies.py, composition_root/dependencies/session_runtime/trace_dependencies.py,
# session_runtime/application/runtime/session/message_service.py, session_runtime/application/runtime/trace/redacting_trace.py,
# session_runtime/infrastructure/outbound/trace/memory_trace_store.py, session_runtime/infrastructure/outbound/trace/no_trace.py
# Used for: Where the trace of a message begins (ADR-023): the runtime asks for the trace of one message and writes its events into it.
class TracePort(ABC):
    """Where the trace of a message begins (ADR-023): the runtime asks for the trace of one message and writes its events into it. With the traces switch off the composition root
    gives the adapter that does nothing, so no store exists and no event costs anything."""

    @abstractmethod
    def begin(self, trace_id: str, session_id: str, profile: str) -> MessageTracePort:
        """Opens the trace of one message: its id (the request id), the session and the profile it runs."""
        raise NotImplementedError
