from abc import ABC, abstractmethod
from typing import Optional

from session_runtime.application.dtos.inbound.trace.trace_events_dto import TraceEventsDTO
from session_runtime.application.dtos.inbound.trace.trace_forgotten_dto import TraceForgottenDTO
from session_runtime.application.dtos.inbound.trace.trace_list_dto import TraceListDTO


# Used by: `RestHandler`, `TraceRoutes`, `TraceRuntimeAdapter`, `http_app()`, `trace_read_port()`, `new_app()`, `new_trace_read_port()`.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py, client_connection/infrastructure/inbound/rest/routes/trace_routes.py,
# client_connection/infrastructure/outbound/session_runtime_link/trace_adapter.py, composition_root/containers/client_connection/http_container.py,
# composition_root/containers/client_connection/session_runtime_link_container.py, composition_root/dependencies/client_connection/routes_dependencies.py,
# composition_root/dependencies/client_connection/session_runtime_link_dependencies.py
# Used for: What the client (the trace routes) asks of the session runtime: the kept messages, the events of one after a sequence number, a wait for new events
# (for the live stream) and the deletion.
class TraceReadPort(ABC):
    """What the client (the trace routes) asks of the session runtime: the kept messages, the events of one after a sequence number, a wait for new events (for the live stream) and
    the deletion. Only when the traces switch is on."""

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
