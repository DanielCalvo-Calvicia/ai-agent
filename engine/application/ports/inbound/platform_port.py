import random
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional

from engine.application.dtos.inbound.platform.platform_values_dto import PlatformValuesDTO
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList


# Used by: `PlatformService`, `PlatformAdapter`.
# Path: engine/application/services/platform/platform_service.py, engine/infrastructure/inbound/session_runtime_link/routes/platform_adapter.py
# Used for: What the engine offers of the platform it runs on: the clock, the ids, the random generator, the settings and the files that ship with the project.
class PlatformPort(ABC):
    """What the engine offers of the platform it runs on: the clock, the ids, the random generator, the settings and the files that ship with the project. The runtime asks for
    them here and never reads the system itself."""

    @abstractmethod
    def now(self) -> datetime:
        raise NotImplementedError

    @abstractmethod
    def monotonic(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def time_ns(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def sleep(self, seconds: float) -> None:
        raise NotImplementedError

    @abstractmethod
    def now_text(self) -> str:
        """The current date and time as the system prompt says it."""
        raise NotImplementedError

    @abstractmethod
    def platform_values(self) -> PlatformValuesDTO:
        """The settings the runtime reads, read again on every call (a setting may change while the service runs)."""
        raise NotImplementedError

    @abstractmethod
    def price_list(self) -> PriceList:
        """What every model the service knows costs, read from the price files on every call (a price list can change while the service runs)."""
        raise NotImplementedError

    @abstractmethod
    def new_session_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def new_pause_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def new_trace_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def new_request_id(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def random_generator(self, seed: Optional[int] = None) -> random.Random:
        raise NotImplementedError

    @abstractmethod
    def setting(self, name: str) -> Optional[str]:
        raise NotImplementedError

    @abstractmethod
    def read_text(self, relative_path: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def read_json(self, relative_path: str) -> Any:
        raise NotImplementedError

    @abstractmethod
    def read_pack_text(self, pack_name: str, relative_path: str) -> str:
        """The text of a file of one pack (ADR-025), by a path from the pack's folder. Raises OSError when it cannot be read."""
        raise NotImplementedError

    @abstractmethod
    def read_pack_json(self, pack_name: str, relative_path: str) -> Any:
        """The parsed JSON of a file of one pack, by a path from the pack's folder."""
        raise NotImplementedError
