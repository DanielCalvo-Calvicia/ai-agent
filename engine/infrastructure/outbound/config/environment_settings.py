import os
from typing import Optional

from engine.application.ports.outbound.settings_port import SettingsPort


# Used by: `new_settings()`; the tests also use it.
# Path: composition_root/dependencies/engine/settings_dependencies.py
# Used for: The environment variables of the process, read each time (a setting may change while the service runs, as it does in the tests).
class EnvironmentSettings(SettingsPort):
    """The environment variables of the process, read each time (a setting may change while the service runs, as it does in the tests)."""

    def get(self, name: str) -> Optional[str]:
        return os.environ.get(name)
