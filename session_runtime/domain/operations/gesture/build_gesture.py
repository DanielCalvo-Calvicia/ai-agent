import math
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from session_runtime.domain.base_objects.session_objects.movement.value_objects.gesture import Gesture
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.arm import ARMS
from session_runtime.domain.base_objects.session_objects.movement.value_objects.direction import DIRECTIONS, Direction
from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import Emotion
from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import Intensity
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import DEFAULT_MOVEMENT_LIMITS, MovementLimits
from session_runtime.domain.operations.gesture.gesture_seconds import OVERHEAD_SECONDS, SPEED_DEGREES_PER_SECOND, movement_seconds

# The arm movements that go with a spoken reply, as the emotion of the conversation asks for them.
#
# There is no table "emotion X -> gesture Y": the movements are random. The emotion only shapes the randomness (how big the movements tend to be, how long
# the pauses between them, whether the other arm answers, which way) and the intensity scales it. The same emotion gives a different gesture every time.
# Every arm ends where it started, and the way back is part of the time budget, so the gesture lasts about as long as the speech. Pure: the random numbers
# come from the `rng` the caller gives, so a test can fix them.

MIN_TARGET_SECONDS = 1.5             # even a one-word reply gets a small gesture
TARGET_SPREAD = (0.7, 1.3)           # the gesture lasts about as long as the speech, never exactly
MIN_DEGREES = 5.0
ROUND_TO = 5.0
RETURN_PAUSE = (0.2, 0.6)
IMPROVISED_PAUSE = (0.1, 0.8)
PULL_BACK_FROM = 90.0                # an arm this far from where it started tends to turn back
PULL_BACK_CHANCE = 0.85


# Used by: `_direction()`, `build_gesture`.
# Path: session_runtime/domain/operations/gesture/build_gesture.py
# Used for: The shape of the randomness of one emotion (ranges, not recipes).
@dataclass(frozen=True)
class EmotionShape:
    """The shape of the randomness of one emotion (ranges, not recipes).

    degrees: the size of one movement at intensity 3; pause: seconds between movements; both_arms: the chance that the other arm moves next;
    reverse: the chance a movement goes the other way.
    """
    degrees: Tuple[float, float]
    pause: Tuple[float, float]
    both_arms: float
    reverse: float


SHAPES: Dict[Emotion, EmotionShape] = {
    Emotion.JOY: EmotionShape((40, 160), (0.1, 0.8), 0.6, 0.4),
    Emotion.SADNESS: EmotionShape((15, 60), (0.8, 2.2), 0.2, 0.7),
    Emotion.ANGER: EmotionShape((60, 180), (0.05, 0.4), 0.5, 0.5),
    Emotion.FEAR: EmotionShape((20, 70), (0.05, 0.5), 0.5, 0.5),
    Emotion.SURPRISE: EmotionShape((60, 150), (0.2, 1.0), 0.7, 0.3),
    Emotion.CURIOSITY: EmotionShape((20, 90), (0.4, 1.5), 0.1, 0.5),
    Emotion.AFFECTION: EmotionShape((20, 80), (0.5, 1.6), 0.7, 0.4),
    Emotion.CALM: EmotionShape((10, 45), (0.8, 2.0), 0.3, 0.5),
}
SIZE_BY_INTENSITY = {1: 0.5, 2: 0.75, 3: 1.0, 4: 1.25, 5: 1.5}
PAUSE_BY_INTENSITY = {1: 1.15, 2: 0.95, 3: 0.8, 4: 0.65, 5: 0.55}


def _rounded(degrees: float, max_degrees: float) -> float:
    return max(
        MIN_DEGREES,
        min(
            max_degrees,
            round(degrees / ROUND_TO) * ROUND_TO,
        ),
    )


def _clean(movement: Movement, max_degrees: float) -> Optional[Movement]:
    """An improvised movement as a gesture can use it, or None when it is not usable (unknown arm, no number...)."""
    if movement.arm not in ARMS or movement.direction not in DIRECTIONS:
        return None
    if not math.isfinite(movement.degrees) or movement.degrees == 0:
        return None
    return Movement(
        arm=movement.arm,
        degrees=min(
            abs(movement.degrees),
            max_degrees,
        ),
        direction=movement.direction,
    )


# Used by: `_direction()`, `build_gesture()`.
# Path: session_runtime/domain/operations/gesture/build_gesture.py
# Used for: How far each arm is from where it started, and what bringing both back costs.
class _Way:
    """How far each arm is from where it started, and what bringing both back costs."""

    max_degrees: float
    net: Dict[str, float]

    def __init__(self, max_degrees: float) -> None:
        self.max_degrees = max_degrees
        self.net = {arm: 0.0 for arm in ARMS}

    def after(self, arm: str, degrees: float, direction: str) -> "_Way":
        other = _Way(self.max_degrees)
        other.net = dict(self.net)
        if direction == Direction.FORWARD.value:
            other.net[arm] += degrees
        else:
            other.net[arm] += -degrees
        return other

    def back_movements(self) -> int:
        movements_back = 0
        for rotation in self.net.values():
            if abs(rotation) >= 1.0:
                movements_back += math.ceil(abs(rotation) / self.max_degrees)
        return movements_back

    def back_degrees(self) -> float:
        degrees_back = 0
        for rotation in self.net.values():
            if abs(rotation) >= 1.0:
                degrees_back += abs(rotation)
        return degrees_back

    def back_seconds(self) -> float:
        mean_pause = sum(RETURN_PAUSE) / 2
        seconds_back = 0
        for rotation in self.net.values():
            if abs(rotation) >= 1.0:
                seconds_back += OVERHEAD_SECONDS + mean_pause + abs(rotation) / SPEED_DEGREES_PER_SECOND
        return seconds_back


def build_gesture(
    emotion: Emotion,
    intensity: Intensity,
    improvised: Sequence[Movement],
    speech_seconds: float,
    rng: random.Random,
    limits: MovementLimits = DEFAULT_MOVEMENT_LIMITS,
) -> Gesture:
    """The movements of a gesture: random, shaped by the emotion, lasting about as long as the speech.

    `improvised` are movements the model suggested; the usable ones are kept and mixed in at random places. Every arm ends where it started. The result never
    has more movements than `limits.max_movements`, none bigger than `limits.max_degrees_per_movement` and no more than `limits.max_total_rotation` degrees in
    all, so the rule that checks it afterwards (operations/movement) has nothing to refuse.
    """
    shape = SHAPES[emotion]
    size = SIZE_BY_INTENSITY[intensity.value]
    pause_scale = PAUSE_BY_INTENSITY[intensity.value]
    max_movements, max_total, max_degrees = limits.max_movements, limits.max_total_rotation, limits.max_degrees_per_movement

    target = max(
        MIN_TARGET_SECONDS,
        speech_seconds * rng.uniform(*TARGET_SPREAD),
    )

    # The model's own ideas come first in the budget, as long as they leave room for the way back.
    way = _Way(max_degrees)
    extras: List[Movement] = []
    elapsed = 0.0
    total = 0.0
    usable_extras: List[Movement] = []
    for improvised_movement in improvised:
        cleaned_movement = _clean(improvised_movement, max_degrees)
        if cleaned_movement is not None:
            usable_extras.append(cleaned_movement)
    for extra in usable_extras:
        after = way.after(extra.arm, extra.degrees, extra.direction)
        if len(extras) + 1 + after.back_movements() > max_movements or total + extra.degrees + after.back_degrees() > max_total:
            continue
        extras.append(extra)
        way = after
        elapsed += movement_seconds(extra.degrees)
        total += extra.degrees

    generated: List[Movement] = []
    arm = rng.choice(ARMS)
    while True:
        if not generated:
            pause = 0.0
        else:
            pause = round(
                rng.uniform(*shape.pause) * pause_scale,
                2,
            )
        direction = _direction(way, arm, shape, rng)
        degrees = _rounded(
            rng.uniform(*shape.degrees) * size,
            max_degrees,
        )
        while degrees >= MIN_DEGREES:                                # the biggest size that still fits
            after = way.after(arm, degrees, direction)
            fits = (
                len(extras) + len(generated) + 1 + after.back_movements() <= max_movements
                and total + degrees + after.back_degrees() <= max_total
                and elapsed + pause + movement_seconds(degrees) + after.back_seconds() <= target
            )
            if fits:
                break
            degrees -= ROUND_TO
        else:
            break                                                    # nothing fits any more: the gesture is done
        generated.append(Movement(
            arm=arm,
            degrees=degrees,
            direction=direction,
            pause_seconds=pause,
        ))
        way = way.after(arm, degrees, direction)
        elapsed += pause + movement_seconds(degrees)
        total += degrees
        if rng.random() < shape.both_arms:
            if arm == ARMS[0]:
                arm = ARMS[1]
            else:
                arm = ARMS[0]

    movements = generated
    for extra in extras:                                             # the model's own ideas, anywhere in the gesture
        position = rng.randint(
            0,
            len(movements),
        )
        movements = (movements[:position]
                     + [Movement(
                         extra.arm,
                         extra.degrees,
                         extra.direction,
                         round(
                             rng.uniform(*IMPROVISED_PAUSE),
                             2,
                         ),
                     )]
                     + movements[position:])
    if movements:                                                    # the gesture starts with the speech
        first = movements[0]
        movements[0] = Movement(first.arm, first.degrees, first.direction, 0.0)

    return Gesture(tuple(movements + _returns(movements, rng, max_degrees)))


def _direction(way: _Way, arm: str, shape: EmotionShape, rng: random.Random) -> str:
    """Forward or reverse: the emotion's own taste, unless the arm has gone far and tends to turn back."""
    if abs(way.net[arm]) >= PULL_BACK_FROM and rng.random() < PULL_BACK_CHANCE:
        if way.net[arm] > 0:
            return Direction.REVERSE.value
        return Direction.FORWARD.value
    if rng.random() < shape.reverse:
        return Direction.REVERSE.value
    return Direction.FORWARD.value


def _returns(movements: Sequence[Movement], rng: random.Random, max_degrees: float) -> List[Movement]:
    """The movements that bring every arm back to where it started."""
    back: List[Movement] = []
    for arm in ARMS:
        remaining = Gesture(tuple(movements)).net_rotation(arm)
        while abs(remaining) >= 1.0:
            step = min(
                abs(remaining),
                max_degrees,
            )
            if remaining > 0:
                direction = Direction.REVERSE.value
            else:
                direction = Direction.FORWARD.value
            back.append(Movement(
                arm,
                step,
                direction,
                round(
                    rng.uniform(*RETURN_PAUSE),
                    2,
                ),
            ))
            if remaining > 0:
                remaining += -step
            else:
                remaining += step
    return back
