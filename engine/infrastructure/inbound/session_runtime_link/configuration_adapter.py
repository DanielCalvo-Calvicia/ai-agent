from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from engine.application.dtos.inbound.configuration.reload_result_dto import ReloadResultDTO
from engine.application.ports.inbound.configuration_port import ConfigurationPort


class ConfigurationAdapter:
    """The door the runtime calls to know the configuration of the engine and to reload it. It receives the call and passes it to the port; it holds no logic."""

    _port: ConfigurationPort

    def __init__(self, port: ConfigurationPort) -> None:
        self._port = port

    def describe(self) -> ConfigurationDescriptionDTO:
        return self._port.describe_configuration()

    def reload(self) -> ReloadResultDTO:
        return self._port.reload_configuration()
