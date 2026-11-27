from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.dtos.outbound.platform.platform_values_dto import PlatformValuesDTO
from session_runtime.application.mappers.outbound.platform.platform_values_mapper import platform_values_of
from session_runtime.application.ports.outbound.settings_port import SettingsPort


# Used by: `engine_link_of()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The settings of the runtime, asked of the engine's platform door and given as the runtime's own plain data, read again on every call.
class SettingsLinkAdapter(SettingsPort):
    """The settings of the runtime, asked of the engine's platform door and given as the runtime's own plain data, read again on every call."""

    _platform: PlatformAdapter

    def __init__(self, platform: PlatformAdapter) -> None:
        self._platform = platform

    def values(self) -> PlatformValuesDTO:
        return platform_values_of(self._platform.platform_values())
