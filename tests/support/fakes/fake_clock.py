from datetime import datetime, timedelta, timezone
from typing import List

from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.services.clock.current_date_text import CurrentDateText


class FakeClock(ClockPort):
    """A clock that only moves when a test says so or when the code sleeps: a sleep takes no real time and is remembered."""

    start: datetime
    elapsed: float
    sleeps: List[float]

    def __init__(self, start: datetime = datetime(
        2026,
        11,
        18,
        10,
        0,
        tzinfo=timezone(timedelta(hours=1)),
    )) -> None:
        self.start = start
        self.elapsed = 0.0
        self.sleeps = []

    def advance(self, seconds: float) -> None:
        self.elapsed += seconds

    def now(self) -> datetime:
        return self.start + timedelta(seconds=self.elapsed)

    def monotonic(self) -> float:
        return self.elapsed

    def time_ns(self) -> int:
        return int((self.start.timestamp() + self.elapsed) * 1_000_000_000)

    def now_text(self) -> str:
        """The date as the system prompt says it: the runtime asks its clock for it."""
        return CurrentDateText(self).now_text()

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.elapsed += seconds
