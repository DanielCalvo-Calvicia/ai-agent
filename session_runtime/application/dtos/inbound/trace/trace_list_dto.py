from dataclasses import dataclass
from typing import Tuple

from session_runtime.application.dtos.inbound.trace.trace_summary_dto import TraceSummaryDTO


# Used by: `TraceReadPort`, `traces_to_wire()`, `TraceRuntimeAdapter`, `TraceReaderPort`, `TraceReaderService`, `TraceLinkAdapter`; the tests also use it.
# Path: client_connection/application/ports/outbound/trace_read_port.py, client_connection/infrastructure/inbound/rest/helpers/server_sent_events.py,
# client_connection/infrastructure/outbound/session_runtime_link/trace_adapter.py, session_runtime/application/ports/inbound/trace_reader_port.py,
# session_runtime/application/runtime/trace/trace_reader_service.py, session_runtime/infrastructure/inbound/client_link/routes/trace_adapter.py
# Used for: The kept messages, newest first.
@dataclass(frozen=True)
class TraceListDTO:
    """The kept messages, newest first."""
    traces: Tuple[TraceSummaryDTO, ...] = ()
