import random
from datetime import datetime
from typing import Any, Optional

from engine.application.dtos.inbound.platform.platform_values_dto import PlatformValuesDTO
from engine.application.ports.inbound.platform_port import PlatformPort
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.ids_port import IdsPort
from engine.application.ports.outbound.random_port import RandomPort
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.services.clock.current_date_text import CurrentDateText
from engine.application.services.files.price_list_loader import PriceListLoader
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.application.services.settings.agent_settings import AgentSettings


# Used by: `new_platform_adapter()`; the tests also use it.
# Path: composition_root/dependencies/engine/session_runtime_link_dependencies.py
# Used for: The platform door: the clock, the ids, the random generator, the settings and the project files, each one asked of its own port.
class PlatformService(PlatformPort):
    """The platform door: the clock, the ids, the random generator, the settings and the project files, each one asked of its own port. It decides nothing."""

    _clock: ClockPort
    _ids: IdsPort
    _random: RandomPort
    _settings: SettingsPort
    _resources: ResourcePort
    _packs: Optional[PackSourcePort]
    _date_text: CurrentDateText
    _agent_settings: AgentSettings
    _prices: PriceListLoader

    def __init__(self, clock: ClockPort, ids: IdsPort, random_source: RandomPort, settings: SettingsPort, resources: ResourcePort,
                 packs: Optional[PackSourcePort] = None) -> None:
        self._clock = clock
        self._ids = ids
        self._random = random_source
        self._settings = settings
        self._resources = resources
        self._packs = packs
        self._date_text = CurrentDateText(clock)
        self._agent_settings = AgentSettings(settings)
        self._prices = PriceListLoader(resources)

    def now(self) -> datetime:
        return self._clock.now()

    def monotonic(self) -> float:
        return self._clock.monotonic()

    def time_ns(self) -> int:
        return self._clock.time_ns()

    def sleep(self, seconds: float) -> None:
        self._clock.sleep(seconds)

    def now_text(self) -> str:
        return self._date_text.now_text()

    def platform_values(self) -> PlatformValuesDTO:
        settings = self._agent_settings
        return PlatformValuesDTO(
            history_turns=settings.history_limit().turns,
            max_attempts=settings.max_attempts(),
            retry_wait_seconds=settings.retry_wait_seconds(),
            speech_chars_per_second=settings.speech_rate().chars_per_second,
            gesture_seed=settings.gesture_seed(),
            max_mcp_calls=settings.max_mcp_calls(),
            parallel_actions=settings.parallel_actions(),
        )

    def price_list(self) -> PriceList:
        return self._prices.load()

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

    def read_pack_text(self, pack_name: str, relative_path: str) -> str:
        return self._pack_files(pack_name).read_text(relative_path)

    def read_pack_json(self, pack_name: str, relative_path: str) -> Any:
        return self._pack_files(pack_name).read_json(relative_path)

    def _pack_files(self, pack_name: str) -> ResourcePort:
        if self._packs is None:
            raise OSError("The service has no packs.")
        return self._packs.resources_of(pack_name)
