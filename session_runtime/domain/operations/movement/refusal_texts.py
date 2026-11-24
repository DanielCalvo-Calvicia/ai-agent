from session_runtime.domain.base_objects.session_objects.movement.value_objects.arm import ARMS
from session_runtime.domain.base_objects.session_objects.movement.value_objects.direction import DIRECTIONS
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import MovementLimits

# The sentences the robot says when it refuses a sequence of movements. Each one can be spoken aloud: no code, no raw value.
NO_MOVEMENT_UNDERSTOOD = "I did not understand which movement you want. Which arm, and how many degrees?"
UNKNOWN_ARM = f"I can only move my {' or '.join(ARMS)} arm."
UNKNOWN_DIRECTION = f"A movement can only go {' or '.join(DIRECTIONS)}."
NOT_A_NUMBER = "I could not tell how many degrees to move."
ZERO_DEGREES = "A movement of zero degrees does nothing."
CONTRADICTORY = "A negative number of degrees in the reverse direction is ambiguous. Tell me it again, please."


def too_many_movements(limits: MovementLimits) -> str:
    return f"That is too many movements in one go. I can do up to {limits.max_movements} at a time."


def too_far(limits: MovementLimits) -> str:
    return f"I cannot turn an arm more than {limits.max_degrees_per_movement:g} degrees in one movement."


def too_much_in_total(limits: MovementLimits) -> str:
    return f"That sequence turns the arms more than {limits.max_total_rotation:g} degrees in total, which is too much."
