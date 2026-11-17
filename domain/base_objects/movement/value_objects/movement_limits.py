import math
from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue


@dataclass(frozen=True)
class MovementLimits:
    """How much the robot may be asked to move in one go. The rule that applies them is operations/movement."""
    max_movements: int = 20                    # movements in one sequence
    max_degrees_per_movement: float = 360.0    # one movement, in either sign
    max_total_rotation: float = 3600.0         # the sum of |degrees| of the whole sequence

    def __post_init__(self) -> None:
        if isinstance(self.max_movements, bool) or not isinstance(self.max_movements, int) or self.max_movements < 1:
            raise InvalidValue(f"max_movements must be a whole number of one or more, not {self.max_movements!r}.")
        for name in ("max_degrees_per_movement", "max_total_rotation"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise InvalidValue(f"{name} must be a finite number above zero, not {value!r}.")


DEFAULT_MOVEMENT_LIMITS = MovementLimits()
