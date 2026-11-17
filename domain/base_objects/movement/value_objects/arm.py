from enum import Enum


class Arm(str, Enum):
    """The arms the robot has."""
    LEFT = "left"
    RIGHT = "right"


ARMS = tuple(arm.value for arm in Arm)      # ("left", "right"): the values, for code that compares with the text of a movement
