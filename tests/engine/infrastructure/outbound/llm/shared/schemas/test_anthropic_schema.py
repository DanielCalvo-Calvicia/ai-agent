"""T-10.12: the schema a Claude model receives: Anthropic's structured outputs accept a subset of JSON Schema (the cases of `old/tests/test_anthropic_schema.py` and
`test_tool_parameters_as_text.py`), over the REAL schema files of the repository."""
import copy
import json
import pathlib

import pytest

from engine.infrastructure.outbound.llm.shared.schemas.anthropic_schema import ACTION_DEPTH, UNSUPPORTED_KEYWORDS, anthropic_response_format, sanitize_schema
from tests.support.flat_resources import RESOURCES_VIEW

ROOT = pathlib.Path(__file__).resolve().parents[7]
ACTIONS = json.loads((RESOURCES_VIEW / "schema" / "response" / "general" / "actions" / "actions.schema.json").read_text(encoding="utf-8"))
ACTION = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "description": {"type": "string", "maxLength": 200},
        "subactions": {"type": "array", "maxItems": 10, "items": {"$ref": "#/$defs/action"}},
    },
    "required": ["id", "description", "subactions"],
}
RECURSIVE = {
    "type": "object",
    "properties": {"actions": {
        "type": "array",
        "minItems": 1,
        "items": {"$ref": "#/$defs/action"},
        "$defs": {"action": ACTION},
    }},
    "required": ["actions"],
}


def _nesting(action):
    sub = action["properties"].get("subactions")
    return 1 + _nesting(sub["items"]) if sub else 1


def _walk(node):
    if isinstance(node, dict):
        yield node
        for child_node in node.values():
            yield from _walk(child_node)
    elif isinstance(node, list):
        for child_node in node:
            yield from _walk(child_node)


def test_the_recursive_reference_is_unrolled_to_a_fixed_depth_and_the_argument_is_not_changed():
    original = copy.deepcopy(RECURSIVE)
    sanitized = sanitize_schema(RECURSIVE)
    assert RECURSIVE == original and "$defs" not in json.dumps(sanitized) and "$ref" not in json.dumps(sanitized)
    assert _nesting(sanitized["properties"]["actions"]["items"]) == ACTION_DEPTH


def test_the_deepest_action_has_no_subactions_and_stays_valid():
    node = sanitize_schema(RECURSIVE)["properties"]["actions"]["items"]
    while "subactions" in node["properties"]:
        node = node["properties"]["subactions"]["items"]
    assert "subactions" not in node["required"] and set(node["required"]) <= set(node["properties"])


def test_the_keywords_anthropic_refuses_are_removed_everywhere_and_min_items_is_at_most_one():
    sanitized = sanitize_schema(RECURSIVE)
    for node in _walk(sanitized):
        assert not set(UNSUPPORTED_KEYWORDS) & set(node)
        assert node.get("minItems", 0) <= 1


def test_every_object_is_closed():
    for node in _walk(sanitize_schema(RECURSIVE)):
        if node.get("type") == "object" or "properties" in node:
            assert node["additionalProperties"] is False


def test_a_property_called_like_a_keyword_is_not_removed():
    schema = {
        "type": "object",
        "properties": {"minimum": {"type": "number"}, "maxLength": {"type": "string"}},
        "required": ["minimum"],
    }
    assert set(sanitize_schema(schema)["properties"]) == {"minimum", "maxLength"}


def test_the_response_format_is_strict_and_its_schema_is_the_sanitized_one_and_the_argument_is_not_changed():
    response_format = {
        "type": "json_schema",
        "json_schema": {"name": "x", "schema": copy.deepcopy(RECURSIVE)},
    }
    original = copy.deepcopy(response_format)
    formatted = anthropic_response_format(response_format)
    assert formatted["json_schema"]["strict"] is True and response_format == original and "$ref" not in json.dumps(formatted)


def test_the_real_actions_schema_is_accepted_in_the_subset_and_keeps_every_tool_field():
    sanitized = sanitize_schema(ACTIONS)
    text = json.dumps(sanitized)
    assert "$ref" not in text and "$defs" not in text and "server_id" in text and "tool_name" in text and "required_inputs" in text


def test_the_open_object_of_the_arguments_becomes_a_text_that_holds_a_json_object_at_every_level():
    sanitized = sanitize_schema(ACTIONS)
    contexts = []
    for node in _walk(sanitized):
        node_properties = node.get("properties")
        if isinstance(node_properties, dict) and "mcp_context" in node_properties:
            contexts.append(node_properties["mcp_context"]["properties"]["parameters"])
    assert len(contexts) == ACTION_DEPTH
    for context in contexts:
        assert context["type"] == "string" and "JSON object" in context["description"] and "{}" in context["description"]


def test_the_schema_of_any_provider_keeps_the_open_object_as_the_file_has_it():
    original = json.dumps(ACTIONS)
    sanitize_schema(ACTIONS)
    open_objects = []
    for node in _walk(ACTIONS):
        if node.get("type") == "object" and "properties" not in node and "$ref" not in node:
            open_objects.append(node)
    assert json.dumps(ACTIONS) == original and open_objects


def test_every_other_object_stays_closed_and_typed():
    sanitized = sanitize_schema(ACTIONS)
    parameters = set()
    for node in _walk(sanitized):
        if node.get("type") == "string" and "JSON object" in str(node.get("description")):
            parameters.add(id(node))
    assert parameters
    for node in _walk(sanitized):
        if node.get("type") == "object":
            assert node["additionalProperties"] is False


def test_a_schema_with_no_reference_passes_through_with_its_objects_closed():
    sanitized = sanitize_schema({
        "type": "object",
        "properties": {"a": {"type": "string", "maxLength": 5}},
        "required": ["a"],
    })
    assert sanitized == {
        "type": "object",
        "properties": {"a": {"type": "string"}},
        "required": ["a"],
        "additionalProperties": False,
    }
