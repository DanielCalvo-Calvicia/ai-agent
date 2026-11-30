"""T-09.3: the intent (base_objects/llm/_shared/intent). It follows the schema property `intent` and the rules the code already had."""
import dataclasses
import json

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.intent import Intent
from engine.domain.base_objects.llm._shared.intent.value_objects.confidence import MAX_CONFIDENCE, MIN_CONFIDENCE, Confidence
from engine.domain.base_objects.llm._shared.intent.value_objects.primary_intent import PrimaryIntent
from engine.domain.base_objects.llm._shared.intent.value_objects.secondary_intents import SecondaryIntents
from tests.architecture.domain_guard.layout_rules import SCHEMA_FILE


@pytest.fixture(scope="module")
def schema_intent():
    with open(SCHEMA_FILE, encoding="utf-8") as handle:
        return json.load(handle)["properties"]["intent"]


class TestAgainstTheSchema:
    def test_the_primary_intents_are_exactly_the_enum_of_the_schema(self, schema_intent):
        assert {member.value for member in PrimaryIntent} == set(schema_intent["properties"]["primary"]["enum"])

    def test_the_object_has_the_three_properties_of_the_schema(self, schema_intent):
        assert set(schema_intent["properties"]) == {"primary", "secondary", "confidence"}
        assert set(Intent.of("information_request").to_dict()) == set(schema_intent["properties"])

    def test_the_secondary_property_is_a_list_of_texts(self, schema_intent):
        assert schema_intent["properties"]["secondary"]["type"] == "array"
        assert schema_intent["properties"]["secondary"]["items"]["type"] == "string"

    def test_the_range_of_the_confidence_is_the_one_of_the_schema(self, schema_intent):
        confidence = schema_intent["properties"]["confidence"]
        assert confidence["type"] == "number"
        assert (confidence["minimum"], confidence["maximum"]) == (MIN_CONFIDENCE, MAX_CONFIDENCE)


class TestPrimaryIntent:
    @pytest.mark.parametrize(
        "intent_text",
        [
            "information_request",
            "task_execution",
            "decision_support",
            "clarification_request",
            "content_generation",
            "system_operation",
        ],
    )
    def test_each_value_of_the_schema_is_accepted(self, intent_text):
        assert PrimaryIntent.of(intent_text).value == intent_text

    @pytest.mark.parametrize("refused_intent", ["", "x", "Information_Request", None, 3])
    def test_anything_else_is_refused_and_the_valid_ones_are_listed(self, refused_intent):
        with pytest.raises(InvalidValue, match="information_request"):
            PrimaryIntent.of(refused_intent)


class TestConfidence:
    @pytest.mark.parametrize("confidence_number", [0, 0.0, 0.5, 1, 1.0])
    def test_a_number_from_zero_to_one_is_accepted(self, confidence_number):
        assert Confidence(confidence_number).value == float(confidence_number)

    def test_a_whole_number_becomes_a_float(self):
        assert isinstance(
            Confidence(1).value,
            float,
        )

    @pytest.mark.parametrize(
        "number_outside_range",
        [-0.01, 1.01, 2, -1, float("nan"), float("inf"), float("-inf")],
    )
    def test_a_number_outside_the_range_is_refused(self, number_outside_range):
        with pytest.raises(InvalidValue, match="between"):
            Confidence(number_outside_range)

    @pytest.mark.parametrize("not_a_number", ["0.5", None, [0.5], True, False])
    def test_something_that_is_not_a_number_is_refused(self, not_a_number):
        with pytest.raises(InvalidValue, match="must be a number"):
            Confidence(not_a_number)

    def test_the_threshold_of_high_confidence_is_included(self):
        assert Confidence(0.75).is_at_least() and not Confidence(0.74).is_at_least()
        assert Confidence(0.3).is_at_least(0.3) and not Confidence(0.3).is_at_least(0.31)


class TestSecondaryIntents:
    def test_a_list_becomes_a_tuple(self):
        assert SecondaryIntents(["a", "b"]).values == ("a", "b")

    def test_none_is_an_empty_tuple_by_default(self):
        assert SecondaryIntents().values == ()

    @pytest.mark.parametrize("not_a_list", ["a text", 3, None, {"a": 1}])
    def test_something_that_is_not_a_list_is_refused(self, not_a_list):
        with pytest.raises(InvalidValue):
            SecondaryIntents(not_a_list)

    def test_an_item_that_is_not_a_text_is_refused(self):
        with pytest.raises(InvalidValue):
            SecondaryIntents(["a", 3])


class TestIntent:
    def test_it_is_made_from_plain_values(self):
        intent = Intent.of("information_request", ["task_execution"], 0.9)
        assert intent.primary is PrimaryIntent.INFORMATION_REQUEST
        assert intent.secondary.values == ("task_execution",)
        assert intent.confidence.value == 0.9

    def test_the_secondary_intents_and_the_confidence_are_optional(self):
        intent = Intent.of("task_execution")
        assert intent.secondary.values == () and intent.confidence.value == 0.0

    def test_the_secondary_intents_are_a_list_a_text_is_not_split_into_letters(self):
        with pytest.raises(InvalidValue, match="must be a list of texts"):
            Intent.of("information_request", "task_execution")
        with pytest.raises(InvalidValue, match="must be a list of texts"):
            Intent.from_dict({"primary": "information_request", "secondary": "task_execution"})

    def test_an_empty_primary_is_refused(self):
        with pytest.raises(InvalidValue):
            Intent.of("", [], 0.5)

    def test_a_confidence_out_of_range_is_refused(self):
        with pytest.raises(InvalidValue):
            Intent.of("information_request", [], 1.5)

    def test_it_round_trips_through_a_dictionary(self):
        intent_dictionary = {
            "primary": "decision_support",
            "secondary": ["information_request"],
            "confidence": 0.6,
        }
        assert Intent.from_dict(intent_dictionary).to_dict() == intent_dictionary

    def test_a_dictionary_with_no_primary_is_refused(self):
        with pytest.raises(InvalidValue):
            Intent.from_dict({"secondary": [], "confidence": 0.5})

    def test_a_dictionary_with_only_a_primary_gets_the_defaults(self):
        assert Intent.from_dict({"primary": "task_execution"}).to_dict() == {
            "primary": "task_execution",
            "secondary": [],
            "confidence": 0.0,
        }

    def test_high_confidence_uses_the_default_threshold_and_accepts_another(self):
        intent = Intent.of("information_request", [], 0.75)
        assert intent.is_high_confidence() and not Intent.of(
            "information_request",
            [],
            0.5,
        ).is_high_confidence()
        assert Intent.of("information_request", [], 0.5).is_high_confidence(0.5)

    def test_it_is_immutable_hashable_and_compares_by_value(self):
        first_intent = Intent.of(
            "information_request",
            ["x"],
            0.5,
        )
        second_intent = Intent.of(
            "information_request",
            ["x"],
            0.5,
        )
        assert first_intent == second_intent and hash(first_intent) == hash(second_intent)
        with pytest.raises(dataclasses.FrozenInstanceError):
            first_intent.primary = PrimaryIntent.TASK_EXECUTION

    def test_the_dictionary_it_gives_is_json(self):
        assert json.loads(json.dumps(Intent.of(
            "information_request",
            ["a"],
            0.5,
        ).to_dict()))["primary"] == "information_request"
