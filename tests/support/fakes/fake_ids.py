from itertools import count
from typing import Dict, Iterator

from engine.application.ports.outbound.ids_port import IdsPort


class FakeIds(IdsPort):
    """Ids that a test can predict: `session-1`, `pause-1`, `trace-1`, `req-1`..."""

    _counters: Dict[str, Iterator[int]]

    def __init__(self) -> None:
        self._counters = {kind: count(1) for kind in ("session", "pause", "trace", "req")}

    def _next(self, kind: str) -> str:
        return f"{kind}-{next(self._counters[kind])}"

    def new_session_id(self) -> str:
        return self._next("session")

    def new_pause_id(self) -> str:
        return self._next("pause")

    def new_trace_id(self) -> str:
        return self._next("trace")

    def new_request_id(self) -> str:
        return self._next("req")
