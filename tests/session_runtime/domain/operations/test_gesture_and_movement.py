"""T-09.9: the gesture builder and the rule that refuses a sequence of movements (operations/gesture, operations/movement). Ported from `TestGestureBuilder` and
`TestImprovisedMovements` of old/tests/test_expression.py and `TestValidator` of old/tests/test_motion_flow.py. The emotion and the intensity are objects now, so
the old cases of an unknown emotion or intensity cannot happen (the reader refuses them first); the rest is the same, seed for seed."""
import random
import statistics

import pytest

from session_runtime.domain.base_objects.session_objects.movement.value_objects.gesture import Gesture
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.arm import ARMS
from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import Emotion
from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import Intensity
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import DEFAULT_MOVEMENT_LIMITS, MovementLimits
from session_runtime.domain.operations.gesture.build_gesture import MIN_DEGREES, MIN_TARGET_SECONDS, SHAPES, build_gesture
from session_runtime.domain.operations.gesture.gesture_seconds import gesture_seconds, movement_seconds
from session_runtime.domain.operations.movement import refusal_texts
from session_runtime.domain.operations.movement.refuse_movements import refusal_for

M = Movement


def make(emotion=Emotion.JOY, intensity=3, improvised=(), speech=10.0, seed=1, limits=DEFAULT_MOVEMENT_LIMITS):
    return build_gesture(
        emotion,
        Intensity(intensity),
        list(improvised),
        speech,
        random.Random(seed),
        limits,
    ).movements


def net(movements, arm):
    return Gesture(tuple(movements)).net_rotation(arm)


class TestGestureBuilder:
    def test_it_gives_a_gesture(self):
        assert isinstance(
            build_gesture(
                Emotion.CALM,
                Intensity(3),
                [],
                5.0,
                random.Random(1),
            ),
            Gesture,
        )

    def test_the_same_seed_gives_the_same_gesture_and_another_seed_a_different_one(self):
        assert make(seed=7) == make(seed=7)
        assert len({make(seed=seed) for seed in range(20)}) > 15

    def test_the_first_movement_starts_with_the_speech(self):
        assert all(make(seed=seed)[0].pause_seconds == 0.0 for seed in range(30))

    @pytest.mark.parametrize(
        "emotion",
        list(Emotion),
    )
    @pytest.mark.parametrize("intensity", [1, 2, 3, 4, 5])
    def test_every_gesture_is_one_the_rule_accepts_and_leaves_every_arm_where_it_started(self, emotion, intensity):
        for seed in range(15):
            movements = make(emotion, intensity, seed=seed)
            assert movements and refusal_for(movements) is None
            assert abs(net(movements, "left")) < 1 and abs(net(movements, "right")) < 1
            assert Gesture(movements).returns_every_arm()

    @pytest.mark.parametrize("speech", [1.0, 4.0, 10.0, 30.0])
    def test_it_lasts_about_as_long_as_the_speech(self, speech):
        # the target is the speech times a random 0.7 to 1.3; the way back is inside the budget
        target = max(MIN_TARGET_SECONDS, speech)
        ratios = []
        for emotion in Emotion:
            for seed in range(25):
                movements = make(
                    emotion,
                    3,
                    speech=speech,
                    seed=seed,
                )
                ratios.append(gesture_seconds(movements) / target)
        assert max(ratios) <= 1.35 and statistics.median(ratios) >= 0.75

    def test_a_long_speech_is_not_a_thirty_second_dance_for_ten_seconds_of_talking(self):
        assert max(gesture_seconds(make(speech=10.0, seed=seed)) for seed in range(60)) < 14.0

    def test_even_a_one_word_reply_gets_a_small_gesture(self):
        assert all(make(Emotion.CALM, 1, speech=0.0, seed=seed) for seed in range(30))

    def test_the_emotion_shapes_the_randomness_without_dictating_the_gesture(self):
        def pause_of(movement):
            return movement.pause_seconds

        def degrees_of(movement):
            return movement.degrees

        def mean(emotion, attribute_of_movement):
            measured = []
            for seed in range(150):
                for movement in make(emotion, 3, seed=seed)[1:]:
                    measured.append(attribute_of_movement(movement))
            return statistics.mean(measured)

        assert mean(Emotion.SADNESS, pause_of) > 2 * mean(Emotion.ANGER, pause_of)
        assert mean(Emotion.ANGER, degrees_of) > 1.5 * mean(Emotion.SADNESS, degrees_of)
        assert len({make(
            Emotion.ANGER,
            3,
            seed=seed,
        ) for seed in range(40)}) > 30            # still different every time

    def test_a_stronger_emotion_moves_the_arms_more(self):
        def mean_degrees(intensity):
            all_degrees = []
            for seed in range(150):
                for movement in make(Emotion.JOY, intensity, seed=seed):
                    all_degrees.append(movement.degrees)
            return statistics.mean(all_degrees)

        assert mean_degrees(5) > 1.8 * mean_degrees(1)

    def test_every_emotion_has_a_shape(self):
        assert set(SHAPES) == set(Emotion)

    def test_it_never_goes_over_the_limits_it_is_given(self):
        limits = MovementLimits(max_movements=6, max_total_rotation=500)
        for seed in range(40):
            movements = make(Emotion.ANGER, 5, speech=60.0, seed=seed, limits=limits)
            assert len(movements) <= 6 and sum(movement.degrees for movement in movements) <= 500
            assert abs(net(movements, "left")) < 1 and abs(net(movements, "right")) < 1

    def test_it_never_turns_an_arm_more_than_the_limit_of_one_movement(self):
        limits = MovementLimits(max_degrees_per_movement=90.0)
        for seed in range(40):
            movements = make(Emotion.ANGER, 5, speech=30.0, seed=seed, limits=limits)
            assert movements and max(movement.degrees for movement in movements) <= 90.0 and refusal_for(
                movements,
                limits,
            ) is None
            assert Gesture(movements).returns_every_arm()

    def test_every_movement_is_a_valid_one(self):
        for seed in range(40):
            for movement in make(Emotion.SURPRISE, 5, speech=20.0, seed=seed):
                assert movement.arm in ARMS and movement.direction in ("forward", "reverse")
                assert MIN_DEGREES <= movement.degrees <= 360.0 and movement.pause_seconds >= 0

    def test_it_takes_the_random_numbers_it_is_given_and_nothing_else(self):
        first, second = random.Random(5), random.Random(5)
        assert build_gesture(
            Emotion.JOY,
            Intensity(3),
            [],
            8.0,
            first,
        ) == build_gesture(
            Emotion.JOY,
            Intensity(3),
            [],
            8.0,
            second,
        )
        assert first.random() == second.random()                                              # both used the same amount of randomness


class TestImprovisedMovements:
    def test_the_models_own_ideas_are_mixed_in_and_the_arm_still_comes_back(self):
        idea = M("left", 33.0, "forward")
        for seed in range(20):
            movements = make(Emotion.JOY, improvised=[idea], seed=seed)
            assert any(movement.degrees == 33.0 and movement.arm == "left" and movement.direction == "forward" for movement in movements)
            assert abs(net(movements, "left")) < 1 and abs(net(movements, "right")) < 1

    def test_a_movement_that_cannot_be_used_is_left_out(self):
        junk = [
            M("middle", 30.0, "forward"),
            M(
                "left",
                float("nan"),
                "forward",
            ),
            M("left", 0.0, "forward"),
            M("right", 30.0, "sideways"),
        ]
        assert make(Emotion.JOY, improvised=junk, seed=5) == make(Emotion.JOY, seed=5)

    def test_a_huge_idea_is_cut_to_one_movement_of_at_most_360_degrees(self):
        movements = make(
            Emotion.JOY,
            improvised=[M("left", 5000.0, "forward")],
            speech=60.0,
            seed=2,
        )
        assert max(movement.degrees for movement in movements) <= 360.0 and refusal_for(movements) is None

    def test_an_idea_that_leaves_no_room_for_the_way_back_is_left_out(self):
        limits = MovementLimits(max_movements=2, max_total_rotation=100)
        movements = make(
            Emotion.JOY,
            improvised=[M("left", 90.0, "forward")],
            limits=limits,
            seed=3,
        )
        assert len(movements) <= 2 and sum(movement.degrees for movement in movements) <= 100 and Gesture(movements).returns_every_arm()


class TestGestureSeconds:
    def test_a_movement_takes_the_motor_its_degrees_at_90_a_second_plus_a_little(self):
        assert movement_seconds(180) == pytest.approx(2.25) and movement_seconds(0) == 0.25      # measured on the real robot

    def test_a_gesture_lasts_its_movements_and_its_pauses(self):
        assert gesture_seconds([
            M("left", 90, "forward", 0.0),
            M("right", -90, "reverse", 0.5),
        ]) == pytest.approx(1.25 + 0.5 + 1.25)
        assert gesture_seconds([]) == 0


class TestRefusingMovements:
    @pytest.mark.parametrize(
        "movements",
        [
            [M("left", 90.0, "forward")],
            [M("left", 90.0, "forward"), M("left", -90.0, "forward")],
            [M("right", 360.0, "forward")],
            [M("left", 45.0, "reverse"), M("right", 45.0, "reverse")],
            [M("left", 10.0, "forward")] * DEFAULT_MOVEMENT_LIMITS.max_movements,
        ],
    )
    def test_a_good_sequence_passes(self, movements):
        assert refusal_for(movements) is None

    @pytest.mark.parametrize(
        "movements, reason",
        [
            ([], refusal_texts.NO_MOVEMENT_UNDERSTOOD),
            (
                [M("left", 10.0, "forward")] * 21,
                refusal_texts.too_many_movements(DEFAULT_MOVEMENT_LIMITS),
            ),
            ([M("middle", 90.0, "forward")], refusal_texts.UNKNOWN_ARM),
            ([M("left", 90.0, "sideways")], refusal_texts.UNKNOWN_DIRECTION),
            (
                [M(
                    "left",
                    float("nan"),
                    "forward",
                )],
                refusal_texts.NOT_A_NUMBER,
            ),
            (
                [M(
                    "left",
                    float("inf"),
                    "forward",
                )],
                refusal_texts.NOT_A_NUMBER,
            ),
            ([M("left", 0.0, "forward")], refusal_texts.ZERO_DEGREES),
            ([M("left", -90.0, "reverse")], refusal_texts.CONTRADICTORY),
            ([M("left", 361.0, "forward")], refusal_texts.too_far(DEFAULT_MOVEMENT_LIMITS)),
            ([M("left", -361.0, "forward")], refusal_texts.too_far(DEFAULT_MOVEMENT_LIMITS)),
            (
                [M("left", 360.0, "forward")] * 11,
                refusal_texts.too_much_in_total(DEFAULT_MOVEMENT_LIMITS),
            ),
        ],
    )
    def test_a_bad_sequence_is_refused_with_a_reason(self, movements, reason):
        assert refusal_for(movements) == reason

    def test_the_texts_are_the_old_ones(self):
        assert refusal_texts.NO_MOVEMENT_UNDERSTOOD == "I did not understand which movement you want. Which arm, and how many degrees?"
        assert refusal_texts.too_many_movements(DEFAULT_MOVEMENT_LIMITS) == "That is too many movements in one go. I can do up to 20 at a time."
        assert refusal_texts.UNKNOWN_ARM == "I can only move my left or right arm."
        assert refusal_texts.UNKNOWN_DIRECTION == "A movement can only go forward or reverse."
        assert refusal_texts.NOT_A_NUMBER == "I could not tell how many degrees to move."
        assert refusal_texts.ZERO_DEGREES == "A movement of zero degrees does nothing."
        assert refusal_texts.CONTRADICTORY == "A negative number of degrees in the reverse direction is ambiguous. Tell me it again, please."
        assert refusal_texts.too_far(DEFAULT_MOVEMENT_LIMITS) == "I cannot turn an arm more than 360 degrees in one movement."
        assert refusal_texts.too_much_in_total(DEFAULT_MOVEMENT_LIMITS) == "That sequence turns the arms more than 3600 degrees in total, which is too much."

    def test_one_bad_movement_refuses_the_whole_sequence(self):
        assert refusal_for([
            M("left", 90, "forward"),
            M("left", 9999, "forward"),
        ]) == refusal_texts.too_far(DEFAULT_MOVEMENT_LIMITS)

    def test_the_limits_are_the_ones_it_is_given_and_the_texts_say_them(self):
        limits = MovementLimits(
            max_movements=3,
            max_degrees_per_movement=100,
            max_total_rotation=150,
        )
        assert refusal_for(
            [M("left", 10, "forward")] * 4,
            limits,
        ) == "That is too many movements in one go. I can do up to 3 at a time."
        assert refusal_for(
            [M("left", 101, "forward")],
            limits,
        ) == "I cannot turn an arm more than 100 degrees in one movement."
        assert refusal_for(
            [M("left", 100, "forward"), M("left", 60, "forward")],
            limits,
        ) == (
            "That sequence turns the arms more than 150 degrees in total, which is too much.")
        assert refusal_for(
            [M("left", 100, "forward"), M("left", 50, "forward")],
            limits,
        ) is None

    def test_it_never_reads_or_changes_what_it_is_given(self):
        movements = [M("left", 90.0, "forward")]
        refusal_for(movements)
        assert movements == [M("left", 90.0, "forward")]

    def test_the_order_of_the_checks_is_the_old_one(self):
        # an unknown arm is reported before a zero, a zero before a contradiction, and so on, movement by movement
        assert refusal_for([M("middle", 0.0, "sideways")]) == refusal_texts.UNKNOWN_ARM
        assert refusal_for([M("left", 0.0, "sideways")]) == refusal_texts.UNKNOWN_DIRECTION
        assert refusal_for([M(
            "left",
            float("nan"),
            "reverse",
        )]) == refusal_texts.NOT_A_NUMBER
