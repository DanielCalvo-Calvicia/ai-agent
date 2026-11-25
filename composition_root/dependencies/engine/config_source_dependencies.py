from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource


def new_config_source(resources_root: str, settings: SettingsPort) -> ConfigSourcePort:
    """What the agent is made of (profiles, flows, step declarations, model sets, MCP servers, prompts), read from the files of `resources/`."""
    return FileConfigSource(resources_root, settings)
