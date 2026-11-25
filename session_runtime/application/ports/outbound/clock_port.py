from abc import ABC, abstractmethod
from datetime import datetime


class ClockPort(ABC):
    """Time, and the wait, as the runtime needs them. The runtime never reads the system clock or sleeps itself, so a test can run a retry with no real time."""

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

    @abstractmethod
    def now_text(self) -> str:
        """The current date and time as the system prompt says it, for example `Monday, 2026-09-21, 14:03 (UTC+02:00)`."""
        raise NotImplementedError
