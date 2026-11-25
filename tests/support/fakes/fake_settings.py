from typing import Dict, Optional

from engine.application.ports.outbound.settings_port import SettingsPort


class FakeSettings(SettingsPort):
    """The settings of a test: a dictionary that a test may change while it runs (the application reads on every call)."""

    values: Dict[str, str]

    def __init__(self, values: Optional[Dict[str, str]] = None) -> None:
        self.values = dict(values or {})

    def get(self, name: str) -> Optional[str]:
        return self.values.get(name)

    def set(self, name: str, new_text: Optional[str]) -> None:
        if new_text is None:
            self.values.pop(name, None)
        else:
            self.values[name] = new_text
