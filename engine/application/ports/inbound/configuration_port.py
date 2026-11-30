from abc import ABC, abstractmethod

from typing import Optional

from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from engine.application.dtos.inbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO


# Used by: `ConfigurationService`, `ConfigurationAdapter`.
# Path: engine/application/catalog/configuration_service.py, engine/infrastructure/inbound/session_runtime_link/routes/configuration_adapter.py
# Used for: What the engine offers about its configuration to whoever calls it (the runtime): what is current, and a reload.
class ConfigurationPort(ABC):
    """What the engine offers about its configuration to whoever calls it (the runtime): what is current, and a reload. The answers are plain data."""

    @abstractmethod
    def describe_configuration(self) -> ConfigurationDescriptionDTO:
        """The version, the fingerprint and the names of the current configuration."""
        raise NotImplementedError

    @abstractmethod
    def reload_configuration(self) -> ReloadResultDTO:
        """Loads and assembles the files again; a result that can serve becomes the current one, anything else is refused and the current one stays."""
        raise NotImplementedError

    @abstractmethod
    def current_snapshot(self) -> ConfigurationSnapshotDTO:
        """The current snapshot with what the runtime needs to serve a message. Nothing is held for the caller: `pin_snapshot` keeps one."""
        raise NotImplementedError

    @abstractmethod
    def pin_snapshot(self, version: Optional[int] = None) -> ConfigurationSnapshotDTO:
        """The snapshot of that version (the current one when none is given), kept while the caller refers to it (a run, or a pause). KeyError when that version is gone."""
        raise NotImplementedError

    @abstractmethod
    def unpin_snapshot(self, version: int) -> None:
        """The caller stops referring to a snapshot; an old one nobody refers to is dropped."""
        raise NotImplementedError

    @abstractmethod
    def snapshot_of_version(self, version: int) -> Optional[ConfigurationSnapshotDTO]:
        """The snapshot of that version while the engine still keeps it, else None."""
        raise NotImplementedError
