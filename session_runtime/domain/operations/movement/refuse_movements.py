import math
from typing import Optional, Sequence

from session_runtime.domain.base_objects.session_objects.movement.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.arm import ARMS
from session_runtime.domain.base_objects.session_objects.movement.value_objects.direction import DIRECTIONS, Direction
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import DEFAULT_MOVEMENT_LIMITS, MovementLimits
from session_runtime.domain.operations.movement import refusal_texts


def refusal_for(movements: Sequence[Movement], limits: MovementLimits = DEFAULT_MOVEMENT_LIMITS) -> Optional[str]:
    """Why the sequence cannot be done (a sentence to say), or None when every movement and the whole sequence are fine.

    One bad movement refuses the whole sequence: half of a choreography is never sent. The same answer every time: no model, no randomness.
    """
    if not movements:
        return refusal_texts.NO_MOVEMENT_UNDERSTOOD
    if len(movements) > limits.max_movements:
        return refusal_texts.too_many_movements(limits)

    for movement in movements:
        if movement.arm not in ARMS:
            return refusal_texts.UNKNOWN_ARM
        if movement.direction not in DIRECTIONS:
            return refusal_texts.UNKNOWN_DIRECTION
        if math.isnan(movement.degrees) or math.isinf(movement.degrees):
            return refusal_texts.NOT_A_NUMBER
        if movement.degrees == 0:
            return refusal_texts.ZERO_DEGREES
        if movement.degrees < 0 and movement.direction == Direction.REVERSE.value:
            return refusal_texts.CONTRADICTORY
        if abs(movement.degrees) > limits.max_degrees_per_movement:
            return refusal_texts.too_far(limits)

    if sum(abs(movement.degrees) for movement in movements) > limits.max_total_rotation:
        return refusal_texts.too_much_in_total(limits)

    return None
