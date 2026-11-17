import math
from dataclasses import dataclass
from typing import Tuple

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.movement.movement import Movement
from domain.base_objects.movement.value_objects.arm import ARMS
from domain.base_objects.movement.value_objects.direction import Direction

RETURN_TOLERANCE_DEGREES = 1.0      # an arm less than this far from where it started counts as back


@dataclass(frozen=True)
class Gesture:
    """The arm movements that go with a spoken reply, in order, each with the pause before it (`pause_seconds`).

    It is only the result: how it is built (random, shaped by an emotion) is operations/gesture. What it promises is that every
    arm ends where it started, which `returns_every_arm` tells.
    """
    movements: Tuple[Movement, ...] = ()

    def __post_init__(self) -> None:
        movements = tuple(self.movements)
        for movement in movements:
            if not math.isfinite(movement.pause_seconds) or movement.pause_seconds < 0:
                raise InvalidValue(f"The pause before a movement cannot be negative or infinite: {movement.pause_seconds!r}.")
        object.__setattr__(self, "movements", movements)

    def net_rotation(self, arm: str) -> float:
        """Where the arm ends relative to where it started: forward counts up, reverse counts down."""
        total = 0.0
        for movement in self.movements:
            if movement.arm == arm:
                total += abs(movement.degrees) if movement.direction == Direction.FORWARD.value else -abs(movement.degrees)
        return total

    def returns_every_arm(self, tolerance: float = RETURN_TOLERANCE_DEGREES) -> bool:
        """Whether every arm ends where it started (within `tolerance` degrees)."""
        return all(abs(self.net_rotation(arm)) < tolerance for arm in ARMS)
