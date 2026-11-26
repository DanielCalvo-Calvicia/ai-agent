from enum import Enum


# Used by: `Movement`, `direction`, `Gesture`, `_Way`, `_direction()`, `_returns()`, `refusal_for()`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/movement/movement.py,
# session_runtime/domain/base_objects/session_objects/movement/value_objects/direction.py,
# session_runtime/domain/base_objects/session_objects/movement/value_objects/gesture.py, session_runtime/domain/operations/gesture/build_gesture.py,
# session_runtime/domain/operations/movement/refuse_movements.py
# Used for: The two ways an arm turns.
class Direction(str, Enum):
    """The two ways an arm turns."""
    FORWARD = "forward"
    REVERSE = "reverse"


DIRECTIONS = tuple(direction.value for direction in Direction)      # ("forward", "reverse")
