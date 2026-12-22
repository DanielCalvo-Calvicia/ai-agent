import random
from datetime import datetime
from typing import Any, Optional

from engine.application.dtos.inbound.platform.platform_values_dto import PlatformValuesDTO
from engine.application.ports.inbound.platform_port import PlatformPort
from engine.application.dtos.outbound.prices import PriceList


# Used by: `engine_link_of()`, `new_platform_adapter()`, `SessionRuntimeLinkHandler`, `ClockLinkAdapter`, `IdsLinkAdapter`, `PackResourceLinkAdapter`,
# `PricesLinkAdapter`, `RandomLinkAdapter`, `ResourceLinkAdapter`, `SettingsLinkAdapter`; the tests also use it.
# Path: composition_root/containers/session_runtime/engine_link_container.py, composition_root/dependencies/engine/session_runtime_link_dependencies.py,
# engine/infrastructure/inbound/session_runtime_link/session_runtime_link_handler.py, session_runtime/infrastructure/outbound/engine_link/clock_adapter.py,
# session_runtime/infrastructure/outbound/engine_link/ids_adapter.py, session_runtime/infrastructure/outbound/engine_link/pack_resource_adapter.py,
# session_runtime/infrastructure/outbound/engine_link/prices_adapter.py, session_runtime/infrastructure/outbound/engine_link/random_adapter.py and 2 more files
# Used for: The door the runtime calls for the clock, the ids, the random generator, the settings and the project files.
class PlatformAdapter:
    """The door the runtime calls for the clock, the ids, the random generator, the settings and the project files. It passes every call to the port; it holds no logic."""

    _port: PlatformPort

    def __init__(self, port: PlatformPort) -> None:
        self._port = port

    def now(self) -> datetime:
        return self._port.now()

    def monotonic(self) -> float:
        return self._port.monotonic()

    def time_ns(self) -> int:
        return self._port.time_ns()

    def sleep(self, seconds: float) -> None:
        self._port.sleep(seconds)

    def now_text(self) -> str:
        return self._port.now_text()

    def platform_values(self) -> PlatformValuesDTO:
        return self._port.platform_values()

    def price_list(self) -> PriceList:
        return self._port.price_list()

    def new_session_id(self) -> str:
        return self._port.new_session_id()

    def new_pause_id(self) -> str:
        return self._port.new_pause_id()

    def new_trace_id(self) -> str:
        return self._port.new_trace_id()

    def new_request_id(self) -> str:
        return self._port.new_request_id()

    def random_generator(self, seed: Optional[int] = None) -> random.Random:
        return self._port.random_generator(seed)

    def setting(self, name: str) -> Optional[str]:
        return self._port.setting(name)

    def read_text(self, relative_path: str) -> str:
        return self._port.read_text(relative_path)

    def read_json(self, relative_path: str) -> Any:
        return self._port.read_json(relative_path)

    def read_pack_text(self, pack_name: str, relative_path: str) -> str:
        return self._port.read_pack_text(pack_name, relative_path)

    def read_pack_json(self, pack_name: str, relative_path: str) -> Any:
        return self._port.read_pack_json(pack_name, relative_path)
