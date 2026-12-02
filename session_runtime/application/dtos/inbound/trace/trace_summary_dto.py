from dataclasses import dataclass


# Used by: `TraceListDTO`, `TraceReaderService`.
# Path: session_runtime/application/dtos/inbound/trace/trace_list_dto.py, session_runtime/application/runtime/trace/trace_reader_service.py
# Used for: One kept message in a list: its id, the session and the profile, when it began, whether it is `running` or `ended`, and how many events it has.
@dataclass(frozen=True)
class TraceSummaryDTO:
    """One kept message in a list: its id, the session and the profile, when it began, whether it is `running` or `ended`, and how many events it has."""
    trace_id: str
    session_id: str
    profile: str
    started_at: str
    status: str
    event_count: int
