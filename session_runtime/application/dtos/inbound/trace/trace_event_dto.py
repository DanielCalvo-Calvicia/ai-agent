from dataclasses import dataclass
from typing import Any, Mapping


# Used by: `event_message()`, `event_to_wire()`, `TraceEventsDTO`, `TraceReaderService`.
# Path: client_connection/infrastructure/inbound/rest/helpers/server_sent_events.py, session_runtime/application/dtos/inbound/trace/trace_events_dto.py,
# session_runtime/application/runtime/trace/trace_reader_service.py
# Used for: One event of the trace of a message, as the client reads it: the message, its place in the order (`sequence`, 1, 2, 3 for a message), the
# milliseconds since the message was accepted, the type, the step and the attempt it belongs ...
@dataclass(frozen=True)
class TraceEventDTO:
    """One event of the trace of a message, as the client reads it: the message, its place in the order (`sequence`, 1, 2, 3 for a message), the milliseconds since the message was
    accepted, the type, the step and the attempt it belongs to, its place in the tree (`node`) and its data."""
    trace_id: str
    sequence: int
    milliseconds: int
    event_type: str
    step: str
    attempt: int
    node: str
    data: Mapping[str, Any]
