from datetime import datetime

from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.clock_port import ClockPort


# Used by: `EngineLink`, `engine_link_of()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The runtime's clock, asked of the engine's platform door.
class ClockLinkAdapter(ClockPort):
    """The runtime's clock, asked of the engine's platform door. It holds no logic."""

    _platform: PlatformAdapter

    def __init__(self, platform: PlatformAdapter) -> None:
        self._platform = platform

    def now(self) -> datetime:
        return self._platform.now()

    def monotonic(self) -> float:
        return self._platform.monotonic()

    def time_ns(self) -> int:
        return self._platform.time_ns()

    def sleep(self, seconds: float) -> None:
        self._platform.sleep(seconds)

    def now_text(self) -> str:
        return self._platform.now_text()
