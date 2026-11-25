from abc import ABC, abstractmethod
from typing import Optional

from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.dtos.outbound.configuration.reload_result_dto import ReloadResultDTO


class ConfigurationPort(ABC):
    """What the runtime asks the engine for the configuration of the agent: the current snapshot, and a way to keep one while a run or a pause refers to it. The runtime reads the
    current snapshot once per message and keeps it to the end of the run."""

    @abstractmethod
    def current(self) -> ConfigurationSnapshotDTO:
        """The current snapshot, held for nobody."""
        raise NotImplementedError

    @abstractmethod
    def pin(self, version: Optional[int] = None) -> ConfigurationSnapshotDTO:
        """The snapshot of that version (the current one when none is given), kept while the caller refers to it. KeyError when that version is gone."""
        raise NotImplementedError

    @abstractmethod
    def unpin(self, version: int) -> None:
        """The caller stops referring to a snapshot."""
        raise NotImplementedError

    @abstractmethod
    def snapshot(self, version: int) -> Optional[ConfigurationSnapshotDTO]:
        """The snapshot of that version while the engine still keeps it, else None."""
        raise NotImplementedError

    @abstractmethod
    def reload(self) -> ReloadResultDTO:
        """Asks the engine to load and assemble the files again; a result that can serve becomes the current snapshot, anything else is refused and the current one stays."""
        raise NotImplementedError
