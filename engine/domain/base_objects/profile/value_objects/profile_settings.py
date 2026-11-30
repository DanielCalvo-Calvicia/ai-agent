from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

SETTING_KEYS = ("history_turns", "max_mcp_calls_per_message")


def _count(name: str, setting_value: Any) -> Optional[int]:
    if setting_value is None:
        return None
    if isinstance(setting_value, bool) or not isinstance(setting_value, int) or setting_value < 0:
        raise InvalidValue(f"settings.{name} must be a whole number, zero or more")
    return setting_value


# Used by: `Profile`; the tests also use it.
# Path: engine/domain/base_objects/profile/profile.py
# Used for: The numbers a profile may set for itself: how many turns of history it keeps and how many MCP calls one message may make (`0` is no limit).
@dataclass(frozen=True)
class ProfileSettings:
    """The numbers a profile may set for itself: how many turns of history it keeps and how many MCP calls one message may make (`0` is no limit).

    Applied by the application (Q13-7, T-10.10/T-10.11): the number a profile sets wins over `AI_AGENT_HISTORY_TURNS` and `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE`. A
    setting the profile does not make is `None`.
    """
    history_turns: Optional[int] = None
    max_mcp_calls_per_message: Optional[int] = None

    def __post_init__(self) -> None:
        for name in SETTING_KEYS:
            _count(
                name,
                getattr(self, name),
            )

    @property
    def is_empty(self) -> bool:
        return self.history_turns is None and self.max_mcp_calls_per_message is None

    @classmethod
    def from_dict(cls, settings_data: Optional[Mapping[str, Any]]) -> "ProfileSettings":
        if settings_data is None:
            return cls()
        if not isinstance(settings_data, Mapping):
            raise InvalidValue(f"settings must be an object, not {settings_data!r}")
        unknown = [key for key in settings_data if key not in SETTING_KEYS]
        if unknown:
            raise InvalidValue(f"settings has the key {unknown[0]!r}, which is not one of: {', '.join(SETTING_KEYS)}")
        return cls(**{name: _count(
            name,
            settings_data.get(name),
        ) for name in SETTING_KEYS})

    def to_dict(self) -> Dict[str, Any]:
        settings_data: Dict[str, Any] = {}
        for name in SETTING_KEYS:
            setting_value = getattr(self, name)
            if setting_value is not None:
                settings_data[name] = setting_value
        return settings_data
