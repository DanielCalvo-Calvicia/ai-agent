from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class TokensUsage:
    """The tokens a provider says a response used: what was sent, what came back and the total. Whole numbers, zero or more."""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

    def __post_init__(self) -> None:
        for name in ("prompt_tokens", "completion_tokens", "total_tokens"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise InvalidValue(f"{name} must be a whole number of zero or more, not {value!r}.")
