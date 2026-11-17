import math
from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class CostUsd:
    """An amount in US dollars: a finite number, zero or more. A model with no price has no CostUsd (None), not a zero."""
    amount: float

    def __post_init__(self) -> None:
        if isinstance(self.amount, bool) or not isinstance(self.amount, (int, float)):
            raise InvalidValue(f"A cost must be a number, not {self.amount!r}.")
        if not math.isfinite(self.amount) or self.amount < 0:
            raise InvalidValue(f"A cost must be a finite number of zero or more, not {self.amount!r}.")

    def __float__(self) -> float:
        return float(self.amount)
