import random
from datetime import datetime
from typing import Any, Optional

from engine.application.ports.inbound.platform_port import PlatformPort
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.ids_port import IdsPort
from engine.application.ports.outbound.random_port import RandomPort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.ports.outbound.settings_port import SettingsPort


class PlatformService(PlatformPort):
    """The platform door: the clock, the ids, the random generator, the settings and the project files, each one asked of its own port. It decides nothing."""

    _clock: ClockPort
    _ids: IdsPort
    _random: RandomPort
    _settings: SettingsPort
    _resources: ResourcePort

    def __init__(self, clock: ClockPort, ids: IdsPort, random_source: RandomPort, settings: SettingsPort, resources: ResourcePort) -> None:
        self._clock = clock
        self._ids = ids
        self._random = random_source
        self._settings = settings
        self._resources = resources

    def now(self) -> datetime:
        return self._clock.now()

    def monotonic(self) -> float:
        return self._clock.monotonic()

    def time_ns(self) -> int:
        return self._clock.time_ns()

    def sleep(self, seconds: float) -> None:
        self._clock.sleep(seconds)

    def new_session_id(self) -> str:
        return self._ids.new_session_id()

    def new_pause_id(self) -> str:
        return self._ids.new_pause_id()

    def new_trace_id(self) -> str:
        return self._ids.new_trace_id()

    def new_request_id(self) -> str:
        return self._ids.new_request_id()

    def random_generator(self, seed: Optional[int] = None) -> random.Random:
        return self._random.generator(seed)

    def setting(self, name: str) -> Optional[str]:
        return self._settings.get(name)

    def read_text(self, relative_path: str) -> str:
        return self._resources.read_text(relative_path)

    def read_json(self, relative_path: str) -> Any:
        return self._resources.read_json(relative_path)
