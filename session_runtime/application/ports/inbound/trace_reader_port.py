from abc import ABC, abstractmethod
from typing import Optional

from session_runtime.application.dtos.inbound.trace.trace_events_dto import TraceEventsDTO
from session_runtime.application.dtos.inbound.trace.trace_forgotten_dto import TraceForgottenDTO
from session_runtime.application.dtos.inbound.trace.trace_list_dto import TraceListDTO


# Used by: `client_link()`, `TraceContainer`, `new_trace_link()`, `new_trace_reader()`, `TraceReaderService`, `TraceLinkAdapter`; the tests also use it.
# Path: composition_root/containers/session_runtime/client_link_container.py, composition_root/containers/session_runtime/trace_container.py,
# composition_root/dependencies/session_runtime/client_link_dependencies.py, composition_root/dependencies/session_runtime/trace_dependencies.py,
# session_runtime/application/runtime/trace/trace_reader_service.py, session_runtime/infrastructure/inbound/client_link/routes/trace_adapter.py
# Used for: What the client calls to read the traces (the trace routes, only when the traces switch is on): the kept messages, the events of one after a
# sequence number, a wait for new events and the deletion.
class TraceReaderPort(ABC):
    """What the client calls to read the traces (the trace routes, only when the traces switch is on): the kept messages, the events of one after a sequence number, a wait for new
    events and the deletion."""

    @abstractmethod
    def list_traces(self, session_id: Optional[str]) -> TraceListDTO:
        raise NotImplementedError

    @abstractmethod
    def read_events(self, trace_id: str, after_sequence: int) -> TraceEventsDTO:
        raise NotImplementedError

    @abstractmethod
    def wait_for_events(self, trace_id: str, after_sequence: int, timeout_seconds: float) -> TraceEventsDTO:
        raise NotImplementedError

    @abstractmethod
    def forget(self, trace_id: Optional[str]) -> TraceForgottenDTO:
        raise NotImplementedError
