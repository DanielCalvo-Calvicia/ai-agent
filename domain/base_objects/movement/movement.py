from dataclasses import dataclass

from domain.base_objects.movement.value_objects.direction import Direction


@dataclass(frozen=True)
class Movement:
    """One arm movement of a sequence: which arm, how many degrees, and in which direction.

    `degrees` is signed, so "left 90" followed by "left -90" brings the arm back. `pause_seconds` is how long to wait after the
    previous movement ends before this one starts (0 = at once); only an expressive gesture uses it.

    It does not check its own values on purpose: a movement comes from a model's answer, and the rule that refuses an unknown arm,
    a zero or an impossible turn (operations/movement) must be able to see it to answer the user in words.
    """
    arm: str
    degrees: float
    direction: str = Direction.FORWARD.value
    pause_seconds: float = 0.0
