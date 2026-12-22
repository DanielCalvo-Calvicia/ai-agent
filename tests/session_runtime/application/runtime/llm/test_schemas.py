"""T-10.5: the schemas the models must follow, over the REAL files of `schema/response/` (the cases of `old/application/support/llm/schemas.py`)."""
import json

import pytest

from session_runtime.application.runtime.llm.schemas.answer_schema import ACTIONS_SCHEMA_FILE
from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
from session_runtime.application.runtime.llm.schemas.schema_loader import SchemaLoader
from engine.domain.base_objects.step.step import Step
from tests.support.fakes import FakeResources, RepositoryResources
from tests.support.flat_resources import RESOURCES_VIEW


def _real():
    loader = SchemaLoader(RepositoryResources())
    answer = AnswerSchema(loader)
    return loader, answer, answer


def _step(name):
    import pathlib
    root = RESOURCES_VIEW / "step_defs"
    return Step.from_dict(
        json.loads((root / f"{name}.json").read_text(encoding="utf-8")),
        name,
    )


def _server_ids(schema):
    return schema["$defs"]["action"]["properties"]["mcp_context"]["properties"]["server_id"]


def test_the_loader_reads_through_the_port_once_and_gives_a_copy_every_time():
    resources = FakeResources({"schema/response/a.json": {"x": {"y": 1}}})
    loader = SchemaLoader(resources)
    first = loader.load("a.json")
    first["x"]["y"] = 99
    assert loader.load("a.json") == {"x": {"y": 1}} and resources.reads == ["schema/response/a.json"]


def test_a_file_that_is_missing_or_is_not_json_is_an_error():
    with pytest.raises(OSError):
        SchemaLoader(FakeResources()).load("missing.json")
    with pytest.raises(ValueError):
        SchemaLoader(FakeResources({"schema/response/bad.json": "not json {"})).load("bad.json")


def test_the_actions_schema_may_name_only_the_servers_it_is_given():
    _, actions, _ = _real()
    assert _server_ids(actions.actions(["dynamics_microservice"]))["enum"] == [
        "",
        "dynamics_microservice",
    ]
    assert "enum" not in _server_ids(actions.actions([]))
    assert "enum" not in _server_ids(actions.actions())


def test_the_servers_of_one_step_never_leak_into_the_next_one():
    _, actions, _ = _real()
    actions.actions(["a"])
    assert "enum" not in _server_ids(actions.actions([]))


def test_the_object_schema_moves_the_defs_of_a_property_to_the_root():
    schema = AnswerSchema.object_of(
        ["actions", "next_step"],
        {
            "actions": {"$defs": {"action": {"type": "object"}}, "type": "array"},
            "next_step": {"type": "object"},
        },
    )
    assert schema["type"] == "object" and schema["required"] == [
        "actions",
        "next_step",
    ] and schema["$defs"] == {"action": {"type": "object"}}
    assert "$defs" not in schema["properties"]["actions"] and schema["properties"]["actions"]["type"] == "array"


def test_an_object_schema_with_no_defs_has_none():
    assert "$defs" not in AnswerSchema.object_of([], {"a": {"type": "string"}})


def test_the_pieces_of_the_project_manager_make_one_object_with_the_servers_in_the_actions():
    _, _, schema = _real()
    answer_schema = schema.for_pieces(
        _step("project_manager").answer,
        ["dynamics_microservice"],
    )
    assert answer_schema["required"] == [
        "actions",
        "next_step",
        "task_category_complexity",
    ] and set(answer_schema["properties"]) == {
        "actions",
        "next_step",
        "task_category_complexity",
    }
    assert _server_ids(answer_schema)["enum"] == [
        "",
        "dynamics_microservice",
    ] and "action" in answer_schema["$defs"]


def test_the_read_only_piece_of_the_tool_selector_names_only_the_read_only_servers():
    _, _, schema = _real()
    answer_schema = schema.for_pieces(
        _step("tool_selector").answer,
        ["dynamics_microservice", "aws"],
        ["dynamics_microservice"],
    )
    assert _server_ids(answer_schema)["enum"] == ["", "dynamics_microservice"]


def test_a_step_run_once_per_action_has_an_object_with_the_actions_and_the_servers_of_the_flow():
    _, _, schema = _real()
    answer = _step("mcp_operator").answer
    answer_schema = schema.for_actions(answer.schema_file, ["dynamics_microservice"])
    assert answer_schema["required"] == ["actions"] and list(answer_schema["properties"]) == ["actions"] and _server_ids(answer_schema)["enum"] == [
        "",
        "dynamics_microservice",
    ]
    assert ACTIONS_SCHEMA_FILE == answer.schema_file


@pytest.mark.parametrize(
    "name",
    [
        "triage_specialist",
        "project_manager",
        "safety_quality_gatekeeper",
        "draft_writer",
        "editor_in_chief",
        "tool_selector",
        "emotion_reader",
        "motion_planner",
        "answer_writer",
    ],
)
def test_every_step_that_answers_with_pieces_has_a_schema_over_the_real_files(name):
    _, _, schema = _real()
    answer_schema = schema.for_pieces(
        _step(name).answer,
        ["s"],
        ["s"],
    )
    assert answer_schema["type"] == "object" and set(answer_schema["required"]) <= set(answer_schema["properties"]) and answer_schema["properties"]
