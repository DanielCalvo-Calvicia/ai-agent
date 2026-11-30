from dataclasses import dataclass
from typing import Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `generic_response_of()`, `GenericResponse`; the tests also use it.
# Path: engine/application/mappers/outbound/model/provider_answer_mapper.py, engine/domain/base_objects/llm/_shared/value_objects/generic_response.py
# Used for: What the engine knows about the call that gave a response: the model that answered, its provider, how long the call took and why the model stopped.
@dataclass(frozen=True)
class ResponseMetadata:
    """What the engine knows about the call that gave a response: the model that answered, its provider, how long the call took and why the model stopped. It says nothing of what
    the answer means."""
    model: str
    provider: str
    duration_ms: int = 0
    finish_reason: Optional[str] = None

    def __post_init__(self) -> None:
        for name in ("model", "provider"):
            text = getattr(self, name)
            if not isinstance(text, str) or not text.strip():
                raise InvalidValue(f"{name} of the metadata of a response must be text that is not blank, not {text!r}.")
        if isinstance(
            self.duration_ms,
            bool,
        ) or not isinstance(
            self.duration_ms,
            int,
        ) or self.duration_ms < 0:
            raise InvalidValue(f"duration_ms must be a whole number of zero or more, not {self.duration_ms!r}.")
        if self.finish_reason is not None and not isinstance(self.finish_reason, str):
            raise InvalidValue("finish_reason must be text or None.")
