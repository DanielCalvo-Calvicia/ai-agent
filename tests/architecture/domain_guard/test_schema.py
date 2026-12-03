"""T-09.2: one value object per property of schema/response/general/full.schema.json.

The schema is read as it is (it does not change in T-09). The objects of `llm/response` and `llm/_shared/intent` must have in
`value_objects/` exactly one file per property, named as the table of T-09.4 says. The first tests read the real schema and
the real `domain/` (objects not written yet are skipped); the rest use a small domain in a temporary folder.
"""
import copy
import json

import pytest

from tests.architecture.domain_guard.layout_rules import (SCHEMA_FILE, expected_value_objects, real_tree, root_property_violations,
                                       schema_violations)
from tests.architecture.domain_guard.tree_builder import build_tree, nested_object

# The table of T-09.4, written by hand: it must equal what the schema gives with the renames of layout_rules.
EXPECTED = {
    "llm/_shared/intent": {"primary_intent", "secondary_intents", "confidence"},
    "llm/response/user_goal": {"summary", "expected_outcome", "agent_response"},
    "llm/response/task_category": {"task_domain", "task_type", "task_complexity"},
    "llm/response/action": {
        "action_id",
        "action_description",
        "action_type",
        "dependencies",
        "required_inputs",
        "mcp_context",
        "mcp_server_id",
        "mcp_tool_name",
        "mcp_parameters",
        "action_output",
        "action_error",
    },
    "llm/response/missing_information": {"missing_field", "why_needed", "blocking"},
    "llm/response/constraints": {"output_format", "language", "tone", "length"},
    "llm/response/safety_and_validation": {"sensitive", "requires_confirmation"},
    "llm/response/next_step": {
        "ready_to_execute",
        "next_step_status",
        "recommended_action",
        "blocking_reason",
        "requested_user_input",
        "retry_action_id",
    },
    "llm/response/mcp_routing": {"required_servers"},
}


@pytest.fixture(scope="module")
def schema():
    with open(SCHEMA_FILE, encoding="utf-8") as handle:
        return json.load(handle)


def test_the_schema_has_the_root_properties_the_layout_knows(schema):
    assert root_property_violations(schema) == []


def test_the_files_the_schema_asks_for_are_the_table_of_the_task(schema):
    assert expected_value_objects(schema) == EXPECTED


def test_subactions_is_a_field_of_action_not_a_file(schema):
    assert "subactions" not in expected_value_objects(schema)["llm/response/action"]
    assert "subactions" in schema["$defs"]["action"]["properties"]


def test_the_real_domain_has_one_value_object_per_schema_property(schema):
    assert schema_violations(
        real_tree(),
        schema,
    ) == []


def _tree(folder, names):
    files = nested_object(
        f"base_objects/{folder}",
        folder.rsplit("/", 1)[1],
        "Thing",
    )
    for name in names:
        files[f"base_objects/{folder}/value_objects/{name}.py"] = "class Value:\n    pass\n"
    return build_tree(files)


def test_an_object_that_is_not_written_yet_is_skipped(schema):
    assert schema_violations(
        build_tree({}),
        schema,
    ) == []


def test_a_complete_object_passes(schema):
    domain = _tree("llm/response/user_goal", {"summary", "expected_outcome", "agent_response"})
    assert schema_violations(domain, schema) == []


def test_a_missing_value_object_is_found(schema):
    domain = _tree("llm/response/user_goal", {"summary"})
    found = schema_violations(domain, schema)
    assert any("expected_outcome" in violation and "no file" in violation for violation in found), found


def test_a_file_that_is_not_a_property_is_found(schema):
    domain = _tree(
        "llm/response/user_goal",
        {"summary", "expected_outcome", "agent_response", "extra"},
    )
    found = schema_violations(domain, schema)
    assert any("extra" in violation and "not properties of the schema" in violation for violation in found), found


def test_a_name_the_task_replaces_is_found(schema):
    domain = _tree("llm/response/task_category", {"domain", "type", "complexity"})
    found = schema_violations(domain, schema)
    assert any("task_domain" in violation for violation in found), found


def test_an_object_without_value_objects_is_found(schema):
    domain = build_tree({"base_objects/llm/response/user_goal/user_goal.py": "class UserGoal:\n    pass\n"})
    found = schema_violations(domain, schema)
    assert any("value_objects/: missing" in violation for violation in found), found


def test_the_intent_object_is_checked_in_llm_shared(schema):
    domain = _tree("llm/_shared/intent", {"primary_intent", "secondary_intents"})
    found = schema_violations(domain, schema)
    assert any("confidence" in violation for violation in found), found


def test_a_new_schema_property_asks_for_a_file(schema):
    changed = copy.deepcopy(schema)
    changed["properties"]["user_goal"]["properties"]["deadline"] = {"type": "string"}
    domain = _tree("llm/response/user_goal", {"summary", "expected_outcome", "agent_response"})
    found = schema_violations(domain, changed)
    assert any("deadline" in violation for violation in found), found


def test_a_removed_schema_property_leaves_a_file_without_a_property(schema):
    changed = copy.deepcopy(schema)
    del changed["properties"]["user_goal"]["properties"]["summary"]
    domain = _tree("llm/response/user_goal", {"summary", "expected_outcome", "agent_response"})
    found = schema_violations(domain, changed)
    assert any("summary" in violation and "not properties" in violation for violation in found), found


def test_a_new_root_property_is_found(schema):
    changed = copy.deepcopy(schema)
    changed["properties"]["confidence_note"] = {"type": "string"}
    assert any("new root properties" in violation for violation in root_property_violations(changed))


def test_a_new_nested_object_must_be_mapped(schema):
    changed = copy.deepcopy(schema)
    changed["properties"]["intent"]["properties"]["extra"] = {
        "type": "object",
        "properties": {"a": {"type": "string"}},
    }
    with pytest.raises(AssertionError, match="no entry in NESTED"):
        expected_value_objects(changed)
