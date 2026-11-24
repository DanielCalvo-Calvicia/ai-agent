from enum import Enum


# Used by: `Gesture`, `Movement`, `direction`, `_Way`, `_direction()`, `_returns()`, `refusal_for()`; the tests also use it.
# Path: domain/base_objects/movement/entities/gesture.py, domain/base_objects/movement/movement.py, domain/base_objects/movement/value_objects/direction.py,
# domain/operations/gesture/build_gesture.py, domain/operations/movement/refuse_movements.py
# Used for: The two ways an arm turns.
class Direction(str, Enum):
    """The two ways an arm turns."""
    FORWARD = "forward"
    REVERSE = "reverse"


DIRECTIONS = tuple(direction.value for direction in Direction)      # ("forward", "reverse")
