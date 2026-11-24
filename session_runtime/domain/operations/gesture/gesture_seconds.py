from typing import Sequence

from session_runtime.domain.base_objects.session_objects.movement.movement import Movement

# What the robot does with a motor: 15 rpm is 90 degrees a second, and every movement costs a little on top (the request to the stepper, its start and
# stop). Measured on the real robot: 180 degrees took about 2.25 seconds.
SPEED_DEGREES_PER_SECOND = 90.0
OVERHEAD_SECONDS = 0.25


def movement_seconds(degrees: float) -> float:
    """How long a movement takes the motor."""
    return degrees / SPEED_DEGREES_PER_SECOND + OVERHEAD_SECONDS


def gesture_seconds(movements: Sequence[Movement]) -> float:
    """How long a gesture lasts, the pauses before each movement included."""
    return sum(movement.pause_seconds + movement_seconds(abs(movement.degrees)) for movement in movements)
