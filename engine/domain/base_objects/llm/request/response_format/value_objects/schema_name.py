from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ResponseFormat`.
# Path: engine/domain/base_objects/llm/request/response_format/response_format.py
# Used for: The name the provider shows for the schema of a structured answer: not blank.
@dataclass(frozen=True)
class SchemaName:
    """The name the provider shows for the schema of a structured answer: not blank."""
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise InvalidValue("Schema name cannot be empty.")
