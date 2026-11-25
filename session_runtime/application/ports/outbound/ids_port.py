from abc import ABC, abstractmethod


class IdsPort(ABC):
    """Makes the ids the runtime hands out, so a test can know them."""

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
