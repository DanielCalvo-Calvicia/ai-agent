"""T-09.6: the parts of a step declaration (base_objects/step/value_objects). `test_a_read_is_a_field_...` is ported from old/tests/test_step_declarations.py."""
import dataclasses

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.step.value_objects.answer_piece import AnswerPiece
from engine.domain.base_objects.step.value_objects.answer_pieces import AnswerPieces
from engine.domain.base_objects.step.value_objects.format_name import FormatName
from engine.domain.base_objects.step.value_objects.function_name import FunctionName
from engine.domain.base_objects.step.value_objects.state_field import StateField
from engine.domain.base_objects.step.value_objects.step_functions import SLOTS, StepFunctions
from engine.domain.base_objects.step.value_objects.step_group import StepGroup
from engine.domain.base_objects.step.value_objects.step_id import StepId
from engine.domain.base_objects.step.value_objects.step_kind import StepKind
from engine.domain.base_objects.step.value_objects.step_name import StepName
from engine.domain.base_objects.step.value_objects.step_read import StepRead


class TestNamesAndIds:
    @pytest.mark.parametrize("cls", [StepName, StateField, FunctionName, FormatName])
    def test_a_name_is_not_blank(self, cls):
        assert cls("x").value == "x"
        for given_value in ("", "  ", None, 3):
            with pytest.raises(InvalidValue, match="cannot be empty"):
                cls(given_value)

    @pytest.mark.parametrize("given_value", [1, 2, 52, 1000])
    def test_a_step_number_is_a_whole_number_of_one_or_more(self, given_value):
        assert StepId(given_value).value == given_value

    @pytest.mark.parametrize("given_value", [0, -1, 1.5, True, "7", None])
    def test_anything_else_is_refused(self, given_value):
        with pytest.raises(InvalidValue, match="legacy_id must be a whole number"):
            StepId(given_value)


class TestKindAndGroup:
    def test_a_step_is_run_by_a_model_by_a_model_per_action_or_by_code(self):
        assert [kind.value for kind in StepKind] == ["llm", "llm_per_action", "code"]

    def test_the_groups_are_the_six_the_old_registry_had(self):
        assert [group.value for group in StepGroup] == [
            "identification",
            "common",
            "special",
            "movement",
            "expression",
            "fast",
        ]

    def test_the_rank_is_the_order_of_the_tables_and_rank_zero_is_text(self):
        ranks = []
        for group_name in (
            "identification",
            "common",
            "special",
            "movement",
            "expression",
            "fast",
        ):
            ranks.append(StepGroup.of(group_name).rank)
        assert ranks == [
            0,
            0,
            0,
            1,
            2,
            3,
        ]
        assert [group.value for group in StepGroup if group.is_text] == [
            "identification",
            "common",
            "special",
        ]

    @pytest.mark.parametrize("enum, given_value", [(StepKind, "python"), (StepGroup, "nowhere")])
    def test_another_value_is_refused_and_the_valid_ones_are_listed(self, enum, given_value):
        with pytest.raises(InvalidValue, match="is not one of"):
            enum.of(given_value)


class TestStepRead:
    """Ported from old/tests/test_step_declarations.py: a read is a field, an optional field or a field under another key."""

    @pytest.mark.parametrize(
        "entry, expected",
        [
            ("user_goal", ("user_goal", "user_goal", False)),
            ("actions?", ("actions", "actions", True)),
            ({"user_message": "message"}, ("user_message", "message", False)),
            ({"user_message": "message?"}, ("user_message", "message", True)),
        ],
    )
    def test_a_read_is_a_field_an_optional_field_or_a_field_under_another_key(self, entry, expected):
        read = StepRead.from_entry(entry)
        assert (read.key, read.field.value, read.optional) == expected

    @pytest.mark.parametrize(
        "entry",
        ["user_goal", "actions?", {"user_message": "message"}, {"user_message": "message?"}],
    )
    def test_it_is_written_as_it_was_read(self, entry):
        assert StepRead.from_entry(entry).to_entry() == entry

    @pytest.mark.parametrize(
        "entry",
        [["user_goal"], {"a": "b", "c": "d"}, {}, {"a": 3}, {3: "a"}, 3, None, ""],
    )
    def test_anything_else_is_refused(self, entry):
        with pytest.raises(InvalidValue):
            StepRead.from_entry(entry)

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            StepRead.from_entry("a").key = "b"


class TestStepFunctions:
    def test_a_step_may_name_none_or_some_of_three(self):
        assert StepFunctions().is_empty() and SLOTS == ("input", "apply", "extra")
        functions = StepFunctions.from_dict({
            "input": "message_with_history",
            "apply": "load_from_response",
        })
        assert functions.input == FunctionName("message_with_history") and functions.extra is None and not functions.is_empty()

    def test_it_is_written_as_it_was_read(self):
        piece_fields = {"input": "planner_input", "extra": "worker_extra"}
        assert StepFunctions.from_dict(piece_fields).to_dict() == piece_fields

    def test_a_key_that_is_not_a_slot_is_refused(self):
        with pytest.raises(InvalidValue, match="unknown key 'output'"):
            StepFunctions.from_dict({"output": "message_with_history"})

    def test_a_blank_name_is_refused(self):
        with pytest.raises(InvalidValue):
            StepFunctions.from_dict({"input": ""})


PIECE = {"name": "user_goal", "file": "general/user_goal/user_goal.schema.json", "key": "user_goal"}


class TestAnswerPiece:
    def test_a_piece_is_a_name_and_a_property_of_the_schema(self):
        piece = AnswerPiece.from_dict(PIECE)
        assert piece.name == "user_goal" and piece.schema.file == PIECE["file"] and piece.schema.key == "user_goal" and piece.mcp_servers is None

    def test_the_key_is_the_name_when_it_is_left_out(self):
        assert AnswerPiece.from_dict({"name": "actions", "file": "f.json"}).schema.key == "actions"

    @pytest.mark.parametrize("given_value", [True, "read_only"])
    def test_a_piece_may_ask_for_the_servers_of_the_step_or_the_read_only_ones(self, given_value):
        piece = AnswerPiece.from_dict({**PIECE, "mcp_servers": given_value})
        assert piece.mcp_servers == given_value and piece.to_dict()["mcp_servers"] == given_value

    @pytest.mark.parametrize("given_value", ["all", 3, "no"])
    def test_another_value_for_the_servers_is_refused(self, given_value):
        with pytest.raises(InvalidValue, match="mcp_servers must be true or 'read_only'"):
            AnswerPiece.from_dict({**PIECE, "mcp_servers": given_value})

    @pytest.mark.parametrize(
        "piece_fields",
        [
            {},
            {"name": "a"},
            {"file": "f"},
            {"name": 1, "file": "f"},
            {**PIECE, "other": 1},
            "user_goal",
            None,
        ],
    )
    def test_a_piece_that_is_not_name_file_and_key_is_refused(self, piece_fields):
        with pytest.raises(InvalidValue):
            AnswerPiece.from_dict(piece_fields)

    def test_it_is_written_as_it_was_read(self):
        assert AnswerPiece.from_dict(PIECE).to_dict() == PIECE


class TestAnswerPieces:
    def test_an_answer_is_pieces_and_which_of_them_are_required(self):
        answer = AnswerPieces.from_dict({"required": ["user_goal"], "pieces": [PIECE]})
        assert answer.names == ["user_goal"] and answer.required == ("user_goal",) and answer.schema_file is None

    def test_or_one_whole_schema_file(self):
        answer = AnswerPieces.from_dict({"schema_file": "general/actions/actions.schema.json"})
        assert answer.schema_file == "general/actions/actions.schema.json" and answer.pieces == ()

    def test_an_answer_with_both_forms_is_refused(self):
        with pytest.raises(InvalidValue, match="not both"):
            AnswerPieces.from_dict({
                "schema_file": "f.json",
                "pieces": [PIECE],
                "required": ["user_goal"],
            })

    @pytest.mark.parametrize(
        "piece_fields",
        [{}, {"pieces": []}, {"required": ["a"]}, {"pieces": "no", "required": []}],
    )
    def test_an_answer_with_no_pieces_and_no_schema_file_is_refused(self, piece_fields):
        with pytest.raises(InvalidValue, match="answer.pieces must be a list"):
            AnswerPieces.from_dict(piece_fields)

    def test_a_required_name_that_is_not_a_piece_is_refused_and_the_pieces_are_listed(self):
        with pytest.raises(
            InvalidValue,
            match="answer.required must name pieces of the answer. Pieces: user_goal",
        ):
            AnswerPieces.from_dict({"required": ["other"], "pieces": [PIECE]})

    def test_a_piece_named_twice_is_refused(self):
        with pytest.raises(InvalidValue, match="named twice"):
            AnswerPieces.from_dict({"required": [], "pieces": [PIECE, PIECE]})

    def test_a_key_that_is_not_one_of_the_three_is_refused(self):
        with pytest.raises(InvalidValue, match="answer: unknown key 'schema'"):
            AnswerPieces.from_dict({"schema": {}, "pieces": [PIECE], "required": []})

    @pytest.mark.parametrize(
        "piece_fields",
        [
            {"required": ["user_goal"], "pieces": [PIECE]},
            {"schema_file": "general/actions/actions.schema.json"},
        ],
    )
    def test_it_is_written_as_it_was_read(self, piece_fields):
        assert AnswerPieces.from_dict(piece_fields).to_dict() == piece_fields

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            AnswerPieces.from_dict({"schema_file": "f.json"}).schema_file = "g.json"
