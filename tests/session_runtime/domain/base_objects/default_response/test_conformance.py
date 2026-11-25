"""T-09.4: the domain and the real schema agree. Instances are made from `schema/response/general/full.schema.json` itself (a small, a full one
and one per property), so a change of the schema that the domain does not follow fails here. What the domain writes is validated by the same schema."""
import copy
import json

import jsonschema
import pytest

from session_runtime.domain.base_objects.default_response.response import Response
from tests.architecture.domain_guard.layout_rules import SCHEMA_FILE

USAGE = {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3}
ROOT_PROPERTIES = [
    "intent",
    "user_goal",
    "task_category",
    "actions",
    "missing_information",
    "constraints",
    "safety_and_validation",
    "next_step",
    "mcp_routing",
]


@pytest.fixture(scope="module")
def schema():
    with open(SCHEMA_FILE, encoding="utf-8") as handle:
        return json.load(handle)


def _make(node, schema, full, depth=0):
    """A valid value for a schema node: the first value of an enum, the minimum of a number, `text` for a string. With `full` every property is
    made (a subaction too, two levels deep); without it only the required ones."""
    if "$ref" in node:
        node = schema["$defs"][node["$ref"].rsplit("/", 1)[1]]
    if "enum" in node:
        return node["enum"][0]
    kind = node.get("type")
    if kind == "object":
        properties = node.get("properties", {})
        names = list(properties) if full else node.get("required", [])
        made = {}
        for name in names:
            if name == "subactions" and depth >= 2:
                continue
            made[name] = _make(
                properties[name],
                schema,
                full,
                depth + (1 if name == "subactions" else 0),
            )
        return made
    if kind == "array":
        items = node.get("items")
        minimum_items = node.get("minItems", 0)
        if items and (full or minimum_items >= 1):
            return [
                _make(
                    items,
                    schema,
                    full,
                    depth,
                ),
            ]
        return []
    if kind == "string":
        return "text"
    if kind == "number":
        lowest = node.get("minimum")
        highest = node.get("maximum")
        if lowest is not None and highest is not None:
            return (lowest + highest) / 2
        return 0.5
    if kind == "boolean":
        return True
    return None


def _instance(schema, full):
    return _make(schema, schema, full)


def _piece_schema(schema, name):
    return {"$defs": schema["$defs"], **schema["properties"][name]}


@pytest.fixture(scope="module", params=[False, True], ids=["required properties", "every property"])
def instance(request, schema):
    made = _instance(schema, request.param)
    if request.param:       # give the first action real arguments, so its MCP context is built
        made["actions"][0]["mcp_context"]["parameters"] = {"customer": "CL-1001"}
    return made


def test_the_instances_made_from_the_schema_are_valid_for_it(schema, instance):
    jsonschema.validate(instance, schema)


def test_the_domain_reads_every_instance_of_the_schema(instance):
    response = Response.from_model_json(instance, USAGE)
    assert response.intent is not None and response.user_goal is not None and response.task_category is not None
    assert response.actions and response.constraints is not None and response.safety_and_validation is not None
    assert response.next_step is not None and response.mcp_routing is not None


def test_what_the_domain_writes_is_valid_for_the_schema(schema, instance):
    written = Response.from_model_json(instance, USAGE).to_dict()
    assert set(written) <= set(ROOT_PROPERTIES)
    assert "missing_information" in written or not instance["missing_information"]      # an empty list is not written
    for name in written:
        jsonschema.validate(
            written[name],
            _piece_schema(schema, name),
        )


def test_what_the_domain_writes_it_reads_back_the_same(instance):
    written = Response.from_model_json(instance, USAGE).to_dict()
    assert Response.from_model_json(written, USAGE).to_dict() == written


@pytest.mark.parametrize("name", ROOT_PROPERTIES)
def test_each_property_of_the_schema_alone_is_read_and_written_back_valid(schema, name):
    """A step answers with a few properties of the schema, not all of them."""
    made = _instance(schema, True)
    response = Response.from_model_json({name: made[name]}, USAGE)
    written = response.to_dict()
    if name == "missing_information":
        assert written["missing_information"] and len(written["missing_information"]) == 1
    assert name in written
    jsonschema.validate(
        written[name],
        _piece_schema(schema, name),
    )


# --- what the domain refuses is what the schema refuses -------------------------------------------------------------------------------
def _break_intent_primary(instance):
    instance["intent"].update(primary="chat")


def _break_intent_confidence_above_the_maximum(instance):
    instance["intent"].update(confidence=1.1)


def _break_intent_confidence_below_the_minimum(instance):
    instance["intent"].update(confidence=-0.1)


def _break_task_category_domain(instance):
    instance["task_category"].update(domain="weather")


def _break_task_category_type(instance):
    instance["task_category"].update(type="chat")


def _break_task_category_complexity(instance):
    instance["task_category"].update(complexity="extreme")


def _break_constraints_format(instance):
    instance["constraints"].update(format="pdf")


def _break_constraints_tone(instance):
    instance["constraints"].update(tone="informal")


def _break_constraints_length(instance):
    instance["constraints"].update(length="huge")


def _break_next_step_status(instance):
    instance["next_step"].update(status="go")


def _break_action_action_type(instance):
    instance["actions"][0].update(action_type="cognitive_task")


def _break_safety_sensitive(instance):
    instance["safety_and_validation"].update(sensitive="yes")


def _break_missing_information_blocking(instance):
    instance["missing_information"][0].update(blocking="yes")


BREAKS = [
    ("intent.primary", _break_intent_primary),
    ("intent.confidence above the maximum", _break_intent_confidence_above_the_maximum),
    ("intent.confidence below the minimum", _break_intent_confidence_below_the_minimum),
    ("task_category.domain", _break_task_category_domain),
    ("task_category.type", _break_task_category_type),
    ("task_category.complexity", _break_task_category_complexity),
    ("constraints.format", _break_constraints_format),
    ("constraints.tone", _break_constraints_tone),
    ("constraints.length", _break_constraints_length),
    ("next_step.status", _break_next_step_status),
    ("action.action_type", _break_action_action_type),
    ("safety.sensitive", _break_safety_sensitive),
    ("missing_information.blocking", _break_missing_information_blocking),
]


@pytest.mark.parametrize("name, change", BREAKS, ids=[name for name, _ in BREAKS])
def test_a_value_the_schema_refuses_is_refused_by_the_domain_too(schema, name, change):
    broken = copy.deepcopy(_instance(schema, True))
    change(broken)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(broken, schema)
    with pytest.raises(ValueError):
        Response.from_model_json(broken, USAGE)
