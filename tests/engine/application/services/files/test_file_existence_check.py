"""T-10.9: the files of `schema/response/` a step names exist and have the key it takes (`_check_pieces` and `_schema_file` of the old assembly)."""
import dataclasses

from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.domain.base_objects.prompt.value_objects.schema_ref import SchemaRef
from engine.domain.base_objects.step.step import Step
from engine.domain.base_objects.step.value_objects.answer_piece import AnswerPiece
from engine.domain.base_objects.step.value_objects.answer_pieces import AnswerPieces
from tests.application.engine.assembly.helpers import real_items
from tests.application.fakes import FakeResources, RepositoryResources


def _steps():
    return {name: Step.from_dict(
        declaration,
        name,
    ) for name, declaration in real_items()["step_defs"].items()}


def _with_piece(steps, name, piece):
    answer = steps[name].answer
    steps[name] = dataclasses.replace(
        steps[name],
        answer=AnswerPieces(
            pieces=answer.pieces[:-1] + (piece,),
            required=answer.required[:-1] + (piece.name,),
        ),
    )
    return steps


def test_every_schema_file_of_every_real_step_exists_and_has_its_key():
    assert not FileExistenceCheck(RepositoryResources()).check(_steps()).has_problems


def test_a_piece_whose_file_does_not_exist_is_a_problem_of_the_step():
    steps = _with_piece(
        _steps(),
        "draft_writer",
        AnswerPiece(
            "task_category",
            SchemaRef("general/nothing.schema.json", "task_category"),
        ),
    )
    report = FileExistenceCheck(RepositoryResources()).check(steps)
    (message,) = report.all_problems()
    assert "the schema file 'general/nothing.schema.json' does not exist in schema/response/" in message and list(report.problems)[0].value == "step_defs/draft_writer"


def test_a_piece_whose_key_is_not_in_its_file_is_a_problem():
    steps = _with_piece(
        _steps(),
        "editor_in_chief",
        AnswerPiece(
            "complexity",
            SchemaRef("general/task_category/task_category.complexity.schema.json", "complication"),
        ),
    )
    (message,) = FileExistenceCheck(RepositoryResources()).check(steps).all_problems()
    assert "has no key 'complication'" in message


def test_a_piece_that_names_the_servers_is_not_asked_for_its_key():
    steps = _steps()
    assert not FileExistenceCheck(RepositoryResources()).check({"project_manager": steps["project_manager"]}).has_problems


def test_the_actions_schema_of_a_step_run_once_per_action_must_exist():
    steps = _steps()
    steps["mcp_operator"] = dataclasses.replace(
        steps["mcp_operator"],
        answer=AnswerPieces(schema_file="general/actions/missing.json"),
    )
    (message,) = FileExistenceCheck(RepositoryResources()).check(steps).all_problems()
    assert message.startswith("answer.schema_file: the schema file 'general/actions/missing.json' does not exist")


def test_a_file_that_is_not_json_or_not_an_object_counts_as_missing():
    steps = {"draft_writer": _steps()["draft_writer"]}
    for content in ("not json {", "[1, 2]"):
        files = {f"schema/response/{piece.schema.file}": content for piece in steps["draft_writer"].answer.pieces}
        assert FileExistenceCheck(FakeResources(files)).check(steps).has_problems


def test_a_code_step_has_no_files_to_check():
    assert not FileExistenceCheck(FakeResources()).check({"motion_validator": _steps()["motion_validator"]}).has_problems
