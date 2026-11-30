from dataclasses import dataclass
from typing import Any, Mapping

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `ResponseFormat`; the tests also use it.
# Path: engine/domain/base_objects/llm/request/response_format/response_format.py
# Used for: The JSON schema a structured answer must follow: an object, kept as it was given.
@dataclass(frozen=True)
class JsonSchema:
    """The JSON schema a structured answer must follow: an object, kept as it was given. Whether it is a correct schema is the provider's to say."""
    value: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.value, Mapping):
            raise InvalidValue(f"A response schema must be a JSON object, not {self.value!r}.")
        object.__setattr__(
            self,
            "value",
            dict(self.value),
        )
