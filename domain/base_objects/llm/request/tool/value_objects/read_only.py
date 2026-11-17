from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class ReadOnly:
    """True when the server says the tool changes nothing (the MCP `readOnlyHint`). A tool that says nothing is not read-only."""
    value: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.value, bool):
            raise InvalidValue(f"read_only must be true or false, not {self.value!r}.")
