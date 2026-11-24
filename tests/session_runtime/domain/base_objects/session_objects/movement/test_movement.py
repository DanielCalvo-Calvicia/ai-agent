"""T-09.3: the movement (base_objects/movement): the arms, the limits, the speech rate and the gesture as data.

The rules that build a gesture or refuse a movement are operations/ (T-09.9); their cases of old/tests/test_expression.py and
test_motion_flow.py are ported there.
"""
import dataclasses
import math

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.gesture import Gesture
from session_runtime.domain.base_objects.session_objects.movement.value_objects.arm import ARMS, Arm
from session_runtime.domain.base_objects.session_objects.movement.value_objects.direction import DIRECTIONS, Direction
from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import DEFAULT_EMOTION, Emotion
from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import DEFAULT_INTENSITY, Intensity
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import DEFAULT_MOVEMENT_LIMITS, MovementLimits
from engine.domain.base_objects.settings.value_objects.speech_rate import DEFAULT_CHARS_PER_SECOND, DEFAULT_SPEECH_RATE, SpeechRate


class TestArmsAndDirections:
    def test_the_robot_has_a_left_and_a_right_arm(self):
        assert ARMS == ("left", "right") and [arm.value for arm in Arm] == ["left", "right"]

    def test_an_arm_turns_forward_or_in_reverse(self):
        assert DIRECTIONS == (
            "forward",
            "reverse",
        )
        direction_values = []
        for direction in Direction:
            direction_values.append(direction.value)
        assert direction_values == [
            "forward",
            "reverse",
        ]

    def test_they_compare_with_the_text_of_a_movement(self):
        assert Arm.LEFT == "left" and Direction.REVERSE == "reverse"


class TestMovement:
    def test_it_goes_forward_with_no_pause_by_default(self):
        movement = Movement("left", 90)
        assert (
            movement.arm,
            movement.degrees,
            movement.direction,
            movement.pause_seconds,
        ) == (
            "left",
            90,
            "forward",
            0.0,
        )

    def test_degrees_are_signed_so_a_movement_can_be_undone(self):
        assert Movement("left", 90).degrees + Movement("left", -90).degrees == 0

    def test_it_does_not_check_its_values_so_the_rule_that_refuses_them_can_see_them(self):
        movement = Movement("middle", 0, "sideways")
        assert movement.arm == "middle" and movement.degrees == 0 and movement.direction == "sideways"

    def test_it_is_immutable_and_compares_by_value(self):
        assert Movement(
            "left",
            90,
        ) == Movement(
            "left",
            90,
        ) and hash(Movement(
            "left",
            90,
        )) == hash(Movement(
            "left",
            90,
        ))
        with pytest.raises(dataclasses.FrozenInstanceError):
            Movement("left", 90).degrees = 10


class TestMovementLimits:
    def test_the_defaults_are_the_ones_the_motion_validator_had(self):
        assert (
            DEFAULT_MOVEMENT_LIMITS.max_movements,
            DEFAULT_MOVEMENT_LIMITS.max_degrees_per_movement,
            DEFAULT_MOVEMENT_LIMITS.max_total_rotation,
        ) == (20, 360.0, 3600.0)

    def test_other_limits_can_be_given(self):
        assert MovementLimits(5, 90, 400).max_movements == 5

    @pytest.mark.parametrize("invalid_value", [0, -1, 1.5, True, None, "3"])
    def test_the_number_of_movements_is_a_whole_number_of_one_or_more(self, invalid_value):
        with pytest.raises(InvalidValue, match="max_movements"):
            MovementLimits(max_movements=invalid_value)

    @pytest.mark.parametrize("name", ["max_degrees_per_movement", "max_total_rotation"])
    @pytest.mark.parametrize(
        "invalid_value",
        [0, -5, float("nan"), float("inf"), True, None, "9"],
    )
    def test_the_degrees_are_a_finite_number_above_zero(self, name, invalid_value):
        with pytest.raises(InvalidValue, match=name):
            MovementLimits(**{name: invalid_value})


class TestSpeechRate:
    def test_the_robot_talks_14_characters_a_second_unless_told_otherwise(self):
        assert DEFAULT_CHARS_PER_SECOND == 14.0 and DEFAULT_SPEECH_RATE.chars_per_second == 14.0 and SpeechRate().chars_per_second == 14.0

    @pytest.mark.parametrize(
        "invalid_value",
        [0, -1, float("nan"), float("inf"), True, None, "14"],
    )
    def test_a_rate_that_is_not_a_finite_number_above_zero_is_refused(self, invalid_value):
        with pytest.raises(InvalidValue):
            SpeechRate(invalid_value)


class TestSpeechSeconds:
    def test_it_is_the_length_over_the_rate(self):
        assert DEFAULT_SPEECH_RATE.seconds_for("x" * 28) == 2.0
        assert SpeechRate(5).seconds_for("hello") == 1.0

    def test_blanks_at_the_ends_do_not_count(self):
        assert DEFAULT_SPEECH_RATE.seconds_for("   hello   ") == DEFAULT_SPEECH_RATE.seconds_for("hello")

    def test_an_empty_reply_takes_no_time(self):
        assert DEFAULT_SPEECH_RATE.seconds_for("") == 0.0 and DEFAULT_SPEECH_RATE.seconds_for("   ") == 0.0

    def test_a_faster_robot_takes_less_time(self):
        assert SpeechRate(28).seconds_for("x" * 42) < DEFAULT_SPEECH_RATE.seconds_for("x" * 42)


class TestGesture:
    def test_no_movement_is_a_gesture_that_leaves_every_arm_where_it_was(self):
        assert Gesture().movements == () and Gesture().returns_every_arm()

    def test_a_list_becomes_a_tuple(self):
        assert Gesture([Movement("left", 45)]).movements == (Movement("left", 45),)

    def test_forward_counts_up_and_reverse_counts_down(self):
        gesture = Gesture((
            Movement("left", 90),
            Movement("left", 30, "reverse"),
            Movement("right", 45),
        ))
        assert gesture.net_rotation("left") == 60 and gesture.net_rotation("right") == 45

    def test_the_sign_of_the_degrees_does_not_change_the_direction(self):
        assert Gesture((Movement("left", -90),)).net_rotation("left") == 90
        assert Gesture((Movement("left", -90, "reverse"),)).net_rotation("left") == -90

    def test_an_arm_that_did_not_move_has_not_turned(self):
        assert Gesture((Movement("left", 90),)).net_rotation("right") == 0

    def test_every_arm_back_where_it_started_is_balanced(self):
        gesture = Gesture((
            Movement("left", 90),
            Movement("right", 60, "reverse"),
            Movement("left", 90, "reverse"),
            Movement("right", 60),
        ))
        assert gesture.returns_every_arm()

    def test_one_arm_left_away_is_not(self):
        assert not Gesture((
            Movement("left", 90),
            Movement("right", 60),
            Movement("right", 60, "reverse"),
        )).returns_every_arm()

    def test_a_turn_of_less_than_a_degree_counts_as_back_and_the_tolerance_can_change(self):
        gesture = Gesture((Movement("left", 0.5),))
        assert gesture.returns_every_arm() and not gesture.returns_every_arm(tolerance=0.1)

    @pytest.mark.parametrize(
        "pause",
        [-0.1, float("nan"), float("inf")],
    )
    def test_a_pause_that_is_negative_or_not_finite_is_refused(self, pause):
        with pytest.raises(InvalidValue, match="pause"):
            Gesture((Movement("left", 10, pause_seconds=pause),))

    def test_a_pause_of_zero_or_more_is_accepted(self):
        assert Gesture((
            Movement("left", 10, pause_seconds=0.0),
            Movement("left", 10, "reverse", pause_seconds=2.5),
        )).returns_every_arm()

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            Gesture().movements = (Movement("left", 1),)

    def test_two_gestures_with_the_same_movements_are_equal(self):
        assert Gesture((Movement(
            "left",
            45,
        ),)) == Gesture([Movement(
            "left",
            45,
        )]) and math.isclose(
            Gesture().net_rotation("left"),
            0,
        )


class TestEmotionAndIntensity:
    """What the emotion reader says about an exchange (T-09.6)."""

    def test_the_eight_emotions_and_the_calm_default(self):
        emotion_values = []
        for emotion in Emotion:
            emotion_values.append(emotion.value)
        assert emotion_values == [
            "joy",
            "sadness",
            "anger",
            "fear",
            "surprise",
            "curiosity",
            "affection",
            "calm",
        ]
        assert DEFAULT_EMOTION is Emotion.CALM
        with pytest.raises(InvalidValue, match="joy"):
            Emotion.of("boredom")

    def test_the_intensity_is_a_whole_number_from_one_to_five(self):
        intensity_values = []
        for level in range(
            1,
            6,
        ):
            intensity_values.append(Intensity(level).value)
        assert intensity_values == [
            1,
            2,
            3,
            4,
            5,
        ] and DEFAULT_INTENSITY == Intensity(3) and Intensity().value == 3

    @pytest.mark.parametrize("invalid_value", [0, 6, -1, 2.5, "3", True, None])
    def test_anything_else_is_refused(self, invalid_value):
        with pytest.raises(InvalidValue):
            Intensity(invalid_value)
