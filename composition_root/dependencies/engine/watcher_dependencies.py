from typing import Optional, Union

from engine.application.catalog.configuration_service import ConfigurationService
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.application.services.settings.agent_settings import AgentSettings
from engine.infrastructure.inbound.config_watch.config_watch_handler import ConfigWatchHandler


def new_config_watcher(source: Union[ConfigSourcePort, PackSourcePort], service: ConfigurationService, settings: AgentSettings) -> Optional[ConfigWatchHandler]:
    """The watcher of the configuration files, or None unless `AI_AGENT_WATCH_CONFIG=1` (off by default, D6)."""
    if not settings.watch_config():
        return None
    return ConfigWatchHandler(
        source,
        service,
    )
