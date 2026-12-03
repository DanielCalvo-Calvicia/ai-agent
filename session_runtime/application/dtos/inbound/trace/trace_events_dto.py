from dataclasses import dataclass
from typing import Tuple

from session_runtime.application.dtos.inbound.trace.trace_event_dto import TraceEventDTO


# Used by: `TraceReadPort`, `events_to_wire()`, `TraceRoutes`, `TraceRuntimeAdapter`, `TraceReaderPort`, `TraceReaderService`, `TraceLinkAdapter`; the tests
# also use it.
# Path: client_connection/application/ports/outbound/trace_read_port.py, client_connection/infrastructure/inbound/rest/helpers/server_sent_events.py,
# client_connection/infrastructure/inbound/rest/routes/trace_routes.py, client_connection/infrastructure/outbound/session_runtime_link/trace_adapter.py,
# session_runtime/application/ports/inbound/trace_reader_port.py, session_runtime/application/runtime/trace/trace_reader_service.py,
# session_runtime/infrastructure/inbound/client_link/routes/trace_adapter.py
# Used for: The events of a message after a sequence number: whether the message is kept at all (`found`), whether it has ended, the last sequence number it has
# and the events.
@dataclass(frozen=True)
class TraceEventsDTO:
    """The events of a message after a sequence number: whether the message is kept at all (`found`), whether it has ended, the last sequence number it has and the events."""
    trace_id: str
    found: bool
    ended: bool
    last_sequence: int
    events: Tuple[TraceEventDTO, ...] = ()
