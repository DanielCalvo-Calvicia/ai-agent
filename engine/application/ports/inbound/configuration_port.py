from abc import ABC, abstractmethod

from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO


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
