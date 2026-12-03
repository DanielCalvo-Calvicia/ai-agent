from dataclasses import dataclass


# Used by: `TraceReadPort`, `TraceRuntimeAdapter`, `TraceReaderPort`, `TraceReaderService`, `TraceLinkAdapter`; the tests also use it.
# Path: client_connection/application/ports/outbound/trace_read_port.py, client_connection/infrastructure/outbound/session_runtime_link/trace_adapter.py,
# session_runtime/application/ports/inbound/trace_reader_port.py, session_runtime/application/runtime/trace/trace_reader_service.py,
# session_runtime/infrastructure/inbound/client_link/routes/trace_adapter.py
# Used for: How many messages a deletion forgot.
@dataclass(frozen=True)
class TraceForgottenDTO:
    """How many messages a deletion forgot."""
    count: int
