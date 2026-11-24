from abc import ABC, abstractmethod
from datetime import datetime


# Used by: `FlowBuilder`, `CurrentDateText`, `ModelCaller`, `RetryWait`, `McpAdapters`, `OutboundAdapters`, `SystemClock`, `MCPToolExecutor`; the tests also use
# it.
# Path: session_runtime/application/selector/flow_builder.py, engine/application/services/clock/current_date_text.py, session_runtime/application/runtime/model/model_caller.py,
# session_runtime/application/runtime/model/retry_wait.py, composition_root/mcp_adapters.py, composition_root/outbound_adapters.py,
# engine/infrastructure/outbound/clock/system_clock.py, engine/infrastructure/outbound/mcp/execution/tool_executor.py
# Used for: Time, and the wait.
class ClockPort(ABC):
    """Time, and the wait. The application never reads the system clock or sleeps itself, so a test can run a retry with no real time."""

    @abstractmethod
    def now(self) -> datetime:
        """The current date and time, with its time zone."""
        raise NotImplementedError

    @abstractmethod
    def monotonic(self) -> float:
        """Seconds from a clock that never goes back: for measuring how long something took."""
        raise NotImplementedError

    @abstractmethod
    def time_ns(self) -> int:
        """Nanoseconds since the epoch: for the start and the end of a call in the usage report."""
        raise NotImplementedError

    @abstractmethod
    def sleep(self, seconds: float) -> None:
        """Waits."""
        raise NotImplementedError
