import math
from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class ToolWaitBudget:
    """How long the tool calls of one message may wait in total (the sum of their durations), and how much of it is spent.

    Immutable: spending gives a new budget. Sharing one budget between the calls of a message (the old code kept a counter behind a lock and
    a context variable) is the application's job; the domain holds the numbers and the arithmetic.
    """
    seconds: float
    spent: float = 0.0

    def __post_init__(self) -> None:
        for name in ("seconds", "spent"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise InvalidValue(f"{name} must be a finite number of zero or more, not {value!r}.")

    def remaining(self) -> float:
        """Seconds still to spend, never below zero."""
        return max(0.0, self.seconds - self.spent)

    def after_spending(self, seconds: float) -> "ToolWaitBudget":
        """The budget once `seconds` more are spent. A negative or not finite time spends nothing."""
        extra = float(seconds) if isinstance(seconds, (int, float)) and not isinstance(seconds, bool) and math.isfinite(seconds) else 0.0
        return ToolWaitBudget(self.seconds, self.spent + max(0.0, extra))
