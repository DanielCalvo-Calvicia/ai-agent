from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from domain.base_objects._shared.errors.invalid_value import InvalidValue

SETTING_KEYS = ("history_turns", "max_mcp_calls_per_message")


def _count(name: str, value: Any) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise InvalidValue(f"settings.{name} must be a whole number, zero or more")
    return value


@dataclass(frozen=True)
class ProfileSettings:
    """The numbers a profile may set for itself: how many turns of history it keeps and how many MCP calls one message may make (`0` is no limit).

    Checked but not applied yet: the service still uses `AI_AGENT_HISTORY_TURNS` and `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` for every profile. A
    setting the profile does not make is `None`.
    """
    history_turns: Optional[int] = None
    max_mcp_calls_per_message: Optional[int] = None

    def __post_init__(self) -> None:
        for name in SETTING_KEYS:
            _count(name, getattr(self, name))

    @property
    def is_empty(self) -> bool:
        return self.history_turns is None and self.max_mcp_calls_per_message is None

    @classmethod
    def from_dict(cls, data: Optional[Mapping[str, Any]]) -> "ProfileSettings":
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise InvalidValue(f"settings must be an object, not {data!r}")
        unknown = [key for key in data if key not in SETTING_KEYS]
        if unknown:
            raise InvalidValue(f"settings has the key {unknown[0]!r}, which is not one of: {', '.join(SETTING_KEYS)}")
        return cls(**{name: _count(name, data.get(name)) for name in SETTING_KEYS})

    def to_dict(self) -> Dict[str, Any]:
        return {name: getattr(self, name) for name in SETTING_KEYS if getattr(self, name) is not None}
