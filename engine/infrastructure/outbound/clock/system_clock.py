import time
from datetime import datetime

from engine.application.ports.outbound.clock_port import ClockPort


# Used by: `new_clock()`; the tests also use it.
# Path: composition_root/dependencies/engine/clock_dependencies.py
# Used for: The clock of the machine, and a real wait.
class SystemClock(ClockPort):
    """The clock of the machine, and a real wait."""

    def now(self) -> datetime:
        return datetime.now().astimezone()

    def monotonic(self) -> float:
        return time.monotonic()

    def time_ns(self) -> int:
        return time.time_ns()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)
