from dataclasses import dataclass
from typing import Any, Mapping

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue


# Used by: `generic_response_of()`, `GenericResponse`, `MockLLM`, `Response`; the tests also use it.
# Path: engine/application/mappers/outbound/model/provider_answer_mapper.py, engine/domain/base_objects/llm/_shared/value_objects/generic_response.py,
# scripts/mock_llm.py, session_runtime/domain/base_objects/default_response/response.py
# Used for: The tokens a provider says a response used: what was sent, what came back and the total.
@dataclass(frozen=True)
class TokensUsage:
    """The tokens a provider says a response used: what was sent, what came back and the total. Whole numbers, zero or more."""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

    def __post_init__(self) -> None:
        for name in ("prompt_tokens", "completion_tokens", "total_tokens"):
            token_count = getattr(self, name)
            if isinstance(token_count, bool) or not isinstance(token_count, int) or token_count < 0:
                raise InvalidValue(f"{name} must be a whole number of zero or more, not {token_count!r}.")

    @classmethod
    def from_usage(cls, usage: Mapping[str, Any]) -> "TokensUsage":
        """The tokens a provider reported. KeyError when `prompt_tokens`, `completion_tokens` or `total_tokens` is missing."""
        return cls(usage["prompt_tokens"], usage["completion_tokens"], usage["total_tokens"])
