"""Rules of the DATA files that the application relies on (T-10.16: the cases of the old `test_units.py`, `test_schema_tree.py`, `test_assemble.py`, `test_model_config.py` and
`test_metrics_and_hash.py` that no new test checked)."""
import json

import pytest

from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from session_runtime.domain.base_objects.session_objects.movement.value_objects.arm import ARMS
from session_runtime.domain.base_objects.session_objects.movement.value_objects.direction import DIRECTIONS
from tests.application.engine.assembly.helpers import ROOT
from tests.application.engine.profile.helpers import ASSEMBLED

SMALL_STEPS = {"triage_specialist", "data_engineer", "tool_selector", "emotion_reader"}


def _json(*parts):
    return json.loads(ROOT.joinpath("resources", *parts).read_text(encoding="utf-8"))


def _prices():
    models = _json(
        "config",
        "gemini_models.json",
    )["models"] + _json(
        "config",
        "other_models.json",
    )["models"]
    return {model["id"]: model for model in models}


# ---- the default models -----------------------------------------------------------------------------------------------------------------------

def test_every_step_that_calls_a_model_falls_back_to_a_google_model_with_a_free_tier():
    prices = _prices()
    for name, step in ASSEMBLED.configuration.steps.items():
        if step.default_models is None:
            continue
        for model_id in step.default_models.ids():
            assert model_id.startswith("gemini") and prices[model_id]["free_tier"] is True, (
                name,
                model_id,
            )


def test_the_small_steps_use_the_lite_model_and_the_others_the_flash_model():
    for name, step in ASSEMBLED.configuration.steps.items():
        if step.default_models is not None:
            expected_id = "gemini-3.6-flash"
            if name in SMALL_STEPS:
                expected_id = "gemini-3.1-flash-lite"
            assert step.default_models.first.id == expected_id, name


def test_the_shipped_google_sets_name_free_tier_fallbacks():
    prices = _prices()
    for name in ("proven", "google_free"):
        model_set = _json("model_sets", f"{name}.json")
        for key, ids in model_set.items():
            if isinstance(ids, list):
                assert all(prices[model_id]["free_tier"] is True for model_id in ids), (name, key)


@pytest.mark.parametrize(
    "model_id",
    [
        "gpt-4.1",
        "gpt-4.1-mini",
        "mistral-large-2411",
        "command-r7",
        "claude-3-5-haiku-latest",
        "gemini-3.7-flash",
    ],
)
def test_a_model_that_is_gone_is_not_in_the_catalog(model_id):
    with pytest.raises((TypeError, ValueError)):
        get_selected_model(model_id)


def test_the_models_that_the_api_refused_are_not_used_by_any_model_set():
    catalog = _json("config", "gemini_models.json")
    refused = set()
    for model in catalog["models"]:
        if str(model.get("api_check", "")).startswith("FAILED"):
            refused.add(model["id"])
    used = set()
    for path in (ROOT / "resources" / "model_sets").glob("*.json"):
        model_set = json.loads(path.read_text(encoding="utf-8"))
        for ids in model_set.values():
            if isinstance(ids, list):
                used.update(ids)
    assert not refused & used


def test_every_model_says_if_it_answered_a_test_call_and_every_step_has_its_tokens_and_calls():
    catalog = _json("config", "gemini_models.json")
    for model in catalog["models"]:
        api_check = str(model["api_check"])
        assert api_check == "answered" or api_check.startswith(("FAILED", "not called"))
    assert set(catalog["step_tokens"]) == set(catalog["steps"])
    for step_tokens in catalog["step_tokens"].values():
        assert step_tokens["tokens"] > 0 and step_tokens["calls"]


def test_the_price_files_keep_the_reserved_note_about_the_data_fields_and_a_price_ignores_them():
    from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
    for name in ("gemini_models.json", "other_models.json"):
        assert "RESERVED" in _json("config", name)["_data_allowed"]
    entry = {"id": "m", "input": 1.0, "output": 2.0}
    assert PriceList.from_dict({"models": [entry]}).price_of("m") == PriceList.from_dict({"models": [{
        **entry,
        "data_allowed": {"x": 1},
    }]}).price_of("m")


# ---- the schemas sent to the models ---------------------------------------------------------------------------------------------------------------

def _refs(node):
    if isinstance(node, dict):
        for key, child in node.items():
            if key == "$ref":
                yield child
            else:
                yield from _refs(child)
    elif isinstance(node, list):
        for child in node:
            yield from _refs(child)


def _resolves(schema, ref):
    node = schema
    for part in ref.lstrip("#/").split("/"):
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


def test_every_reference_of_the_planner_and_the_action_calls_resolves_from_the_root_of_the_schema():
    from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
    from session_runtime.application.runtime.llm.schemas.schema_loader import SchemaLoader
    from tests.application.fakes import RepositoryResources
    loader = SchemaLoader(RepositoryResources())
    answer = AnswerSchema(loader)
    planner = answer.for_pieces(
        ASSEMBLED.configuration.step("project_manager").answer,
        ["dynamics_microservice"],
        [],
    )
    worker = answer.for_actions("general/actions/actions.schema.json", ["dynamics_microservice"])
    for schema in (planner, worker):
        refs = list(_refs(schema))
        assert refs and all(_resolves(schema, ref) for ref in refs), refs


def test_the_motion_schema_lists_the_arms_and_directions_the_validator_accepts():
    movement_schema = _json(
        "schema",
        "response",
        "motion",
        "full.schema.json",
    )["properties"]["movements"]["items"]
    assert tuple(movement_schema["properties"]["arm"]["enum"]) == ARMS and tuple(movement_schema["properties"]["direction"]["enum"]) == DIRECTIONS
    assert set(movement_schema["required"]) == {"arm", "degrees", "direction"}


def test_the_motion_planner_asks_for_every_motion_field_the_spoken_reply_and_the_next_step():
    step = ASSEMBLED.configuration.step("motion_planner")
    assert {piece.name for piece in step.answer.pieces} == {
        "is_motion_request",
        "movements",
        "spoken_reply",
        "next_step",
    }


def test_every_schema_piece_the_catalog_of_fields_names_exists_under_schema_response():
    fields = _json("config", "state_fields.json")["fields"]
    named = []
    for spec in fields.values():
        if spec.get("schema"):
            named.append(spec["schema"])
    assert len(named) >= 10 and all((ROOT / "resources" / "schema" / "response" / path).exists() for path in named), named


def test_a_whole_plan_read_from_a_model_gives_back_the_same_data_when_written_and_read_again():
    from session_runtime.domain.base_objects.default_response.response import Response
    from tests.application.engine.flow.helpers import USAGE, goal
    leaf = {
        "id": "1.1",
        "description": "sub",
        "action_type": "analysis",
        "dependencies": [],
        "required_inputs": [],
        "output": "",
        "error": "",
        "mcp_context": {"server_id": "", "tool_name": "", "parameters": {}},
    }
    raw = {
        **goal("an outcome"),
        "actions": [{**leaf, "id": "1", "description": "d", "subactions": [leaf]}],
        "next_step": {"status": "proceed", "ready_to_execute": True},
    }
    once = Response.from_model_json(raw, USAGE).to_dict()
    assert Response.from_sections(once).to_dict() == once and once["actions"][0]["subactions"][0]["id"] == "1.1"
