from enum import Enum


# Used by: `arm`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/movement/value_objects/arm.py
# Used for: The arms the robot has.
class Arm(str, Enum):
    """The arms the robot has."""
    LEFT = "left"
    RIGHT = "right"


ARMS = tuple(arm.value for arm in Arm)      # ("left", "right"): the values, for code that compares with the text of a movement
