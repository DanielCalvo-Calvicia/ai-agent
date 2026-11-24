from abc import ABC, abstractmethod


# Used by: `MessageMetrics`, `MessageService`, `SessionService`, `OutboundAdapters`, `UuidIds`; the tests also use it.
# Path: session_runtime/application/runtime/metrics/message_metrics.py, session_runtime/application/runtime/session/message_service.py, session_runtime/application/runtime/session/session_service.py,
# composition_root/outbound_adapters.py, engine/infrastructure/outbound/ids/uuid_ids.py
# Used for: Makes the ids the service hands out, so a test can know them.
class IdsPort(ABC):
    """Makes the ids the service hands out, so a test can know them."""

    @abstractmethod
    def new_session_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def new_pause_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def new_trace_id(self) -> str:
        """The id of a message in the usage report, when the request carries none."""
        raise NotImplementedError

    @abstractmethod
    def new_request_id(self) -> str:
        """The short id of one LLM call in the metrics."""
        raise NotImplementedError
