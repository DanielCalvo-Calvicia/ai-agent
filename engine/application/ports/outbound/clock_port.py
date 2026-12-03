from abc import ABC, abstractmethod
from datetime import datetime


# Used by: `McpAdapters`, `PlatformContainer`, `new_configuration_service()`, `new_clock()`, `new_mcp()`, `new_platform_adapter()`, `ConfigurationReloader`,
# `CurrentDateText`, `PlatformService`, `SystemClock` and 1 more; the tests also use it.
# Path: composition_root/containers/engine/mcp_adapters.py, composition_root/containers/engine/platform_container.py,
# composition_root/dependencies/engine/catalog_dependencies.py, composition_root/dependencies/engine/clock_dependencies.py,
# composition_root/dependencies/engine/mcp_dependencies.py, composition_root/dependencies/engine/session_runtime_link_dependencies.py,
# engine/application/catalog/configuration_reloader.py, engine/application/services/clock/current_date_text.py and 3 more files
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
