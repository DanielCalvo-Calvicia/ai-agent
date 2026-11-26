from abc import ABC, abstractmethod

from session_runtime.application.dtos.outbound.platform.platform_values_dto import PlatformValuesDTO


# Used by: `RuntimeSettings`, `SettingsLinkAdapter`; the tests also use it.
# Path: session_runtime/application/runtime/settings/runtime_settings.py, session_runtime/infrastructure/outbound/engine_link/settings_adapter.py
# Used for: The settings the runtime reads.
class SettingsPort(ABC):
    """The settings the runtime reads. The runtime never reads the environment itself."""

    @abstractmethod
    def values(self) -> PlatformValuesDTO:
        """Every setting the runtime uses, read now: a setting may change while the service runs, so nothing is kept."""
        raise NotImplementedError
