from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.config.environment_settings import EnvironmentSettings


def new_settings() -> SettingsPort:
    """The settings of a run: the environment variables."""
    return EnvironmentSettings()
