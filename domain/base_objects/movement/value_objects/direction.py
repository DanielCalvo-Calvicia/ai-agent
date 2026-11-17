from enum import Enum


class Direction(str, Enum):
    """The two ways an arm turns."""
    FORWARD = "forward"
    REVERSE = "reverse"


DIRECTIONS = tuple(direction.value for direction in Direction)      # ("forward", "reverse")
