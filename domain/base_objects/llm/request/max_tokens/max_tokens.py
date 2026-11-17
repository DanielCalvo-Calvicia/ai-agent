from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class MaxTokens:
    """The most tokens a model may write in an answer: a whole number of one or more (the old code also let a zero through, which no provider accepts)."""
    value: int

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, int) or self.value < 1:
            raise InvalidValue(f"Max tokens must be a whole number of one or more, not {self.value!r}.")
