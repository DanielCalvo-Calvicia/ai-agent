from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class SchemaRef:
    """A schema property a step uses: the file (relative to schema/response/) and the top-level key inside it."""
    file: str
    key: str

    def __post_init__(self) -> None:
        for name in ("file", "key"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise InvalidValue(f"The {name} of a schema reference must be a text that is not blank.")
