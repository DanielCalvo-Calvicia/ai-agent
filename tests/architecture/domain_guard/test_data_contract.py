"""T-09.12: the data folders are a contract (decision 13 of T-09.1). Every real file of `profiles/`, `flows/`, `step_defs/`, `model_sets/`, `mcps/` and the price
files of `config/` becomes its typed object, the objects together make a configuration that passes every check of `operations/assembly`, and a `Response` is
built from answers made from the schemas of `schema/response/` (the schemas have no examples, so each one is made from the schema itself).

The other half of the contract, that the files and the schema are the same as before T-09, is a `git diff` of those folders against the commit before the epic
(`d1a9a51`), empty when T-09.12 was checked: it needs git, so it is not a test.
"""
import glob
import json
import os

import pytest

from session_runtime.domain.base_objects.default_response.response import Response
from engine.domain.base_objects.agent_configuration import AgentConfiguration
from engine.domain.base_objects.flow import Flow
from engine.domain.base_objects.mcp.mcp import McpServer
from engine.domain.base_objects.model_set import ModelSet
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.profile import Profile
from engine.domain.base_objects.step import Step
from engine.domain.operations.assembly.check_profile_references import check_profile_references
from engine.domain.operations.assembly.check_step_names import check_step_names
from engine.domain.operations.assembly.raise_on_errors import raise_on_errors
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW

USAGE = {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3}


def read(*parts):
    with open(
        os.path.join(
            str(RESOURCES_VIEW),
            *parts,
        ),
        encoding="utf-8",
    ) as handle:
        return json.load(handle)


def files(folder):
    return sorted(glob.glob(os.path.join(
        str(RESOURCES_VIEW),
        folder,
        "*.json",
    )))


def servers_of_mcps():
    found = {}
    for path in files("mcps"):
        for server in McpServer.many_from_dict(read(
            "mcps",
            os.path.basename(path),
        )):
            found[server.name.value] = server
    return found


def load(folder, make):
    loaded = {}
    for file_path in files(folder):
        file_name = os.path.basename(file_path)
        loaded[file_name[:-5]] = make(
            read(
                folder,
                file_name,
            ),
            file_name[:-5],
        )
    return loaded


@pytest.fixture(scope="module")
def real():
    return dict(
        profiles=load("profiles", Profile.from_dict),
        flows=load("flows", Flow.from_dict),
        steps=load("step_defs", Step.from_dict),
        model_sets=load("model_sets", ModelSet.from_dict),
        servers=servers_of_mcps(),
    )


class TestEveryRealFileLoads:
    @pytest.mark.parametrize(
        "folder, count",
        [("profiles", 9), ("flows", 6), ("step_defs", 16), ("model_sets", 4), ("mcps", 1)],
    )
    def test_the_number_of_files_of_each_folder(self, real, folder, count):
        key = {
            "profiles": "profiles",
            "flows": "flows",
            "step_defs": "steps",
            "model_sets": "model_sets",
            "mcps": "servers",
        }[folder]
        assert len(real[key]) == count == len(files(folder))

    def test_the_prices_of_the_two_files_of_config_load(self):
        gemini, other = PriceList.from_dict(read(
            "config",
            "gemini_models.json",
        )), PriceList.from_dict(read(
            "config",
            "other_models.json",
        ))
        assert len(gemini) > 0 and len(other) > 0 and len(gemini.merged_with(other)) >= len(gemini)
        assert gemini.price_of("gemini-3.5-flash-lite").input_per_million == 0.30

    def test_each_file_is_written_back_as_it_is(self, real):
        for folder, key in (("profiles", "profiles"), ("flows", "flows"), ("step_defs", "steps")):
            for name, declaration in real[key].items():
                raw = read(folder, name + ".json")
                expected = {}
                for field_name, field_value in raw.items():
                    if field_name != "schema_version":
                        expected[field_name] = field_value
                assert declaration.to_dict() == expected, (
                    folder,
                    name,
                )
        for name, model_set in real["model_sets"].items():
            raw = read("model_sets", name + ".json")
            expected = {}
            for field_name, field_value in raw.items():
                if field_name in (
                    "schema_version",
                    "name",
                ):
                    continue
                if not field_name.startswith("_"):
                    expected[field_name] = field_value
            assert model_set.to_dict() == expected, name

    def test_they_make_one_configuration_with_no_problem_at_all(self, real):
        fields = read("config", "state_fields.json")["fields"]
        servers = {name: list(server.allowed_tools) if server.allowed_tools else None for name, server in real["servers"].items()}
        report = check_step_names(
            real["steps"],
            real["flows"],
            real["model_sets"],
            list(fields),
            servers,
        ).merged_with(
            check_profile_references(
                real["profiles"],
                real["flows"],
                real["steps"],
                real["model_sets"],
                fields,
                servers,
            ))
        raise_on_errors(report)
        config = AgentConfiguration(
            profiles=real["profiles"],
            flows=real["flows"],
            steps=real["steps"],
            model_sets=real["model_sets"],
            report=report,
        )
        assert sorted(config.profiles) == sorted(real["profiles"]) and config.disabled() == {}
        for profile in config.profiles.values():
            assert config.flow_of(profile).result_from.value in config.flow_of(profile).step_names


def _first_non_null(kinds):
    for kind in kinds:
        if kind != "null":
            return kind
    return "null"


def example(node, defs, depth=0, everything=False):
    """A value that fits a JSON schema: the first enum value, the smallest number that fits, one item for an array, the required properties of an object
    (all of them when `everything`, down to two levels of a recursive $ref)."""
    if "$ref" in node:
        return example(
            defs[node["$ref"].split("/")[-1]],
            defs,
            depth + 1,
            everything,
        )
    if "enum" in node:
        return node["enum"][0]
    kind = node.get("type")
    if isinstance(kind, list):
        kind = _first_non_null(kind)
    if kind == "object":
        properties = node.get("properties", {})
        if everything and depth < 3:
            names = list(properties)
        else:
            names = node.get("required", [])
        built = {}
        for name in names:
            if name in properties:
                built[name] = example(
                    properties[name],
                    defs,
                    depth,
                    everything,
                )
        return built
    if kind == "array":
        if not (node.get("minItems", 0) or everything):
            return []
        return [
            example(
                node.get("items", {}),
                defs,
                depth,
                everything,
            ),
        ]
    if kind == "string":
        return "x"
    if kind in ("number", "integer"):
        return node.get("minimum", 0)
    if kind == "boolean":
        return True
    return None


class TestAResponseFromTheSchemas:
    @pytest.fixture(scope="class")
    def schema(self):
        return read("schema", "response", "general", "full.schema.json")

    @pytest.mark.parametrize("everything", [False, True])
    def test_an_answer_made_from_the_schema_is_read_into_every_part_of_a_response(self, schema, everything):
        answer = example(
            schema,
            schema.get("$defs", {}),
            everything=everything,
        )
        assert set(answer) == set(schema["required"])
        response = Response.from_model_json(answer, USAGE)
        for part in (
            "intent",
            "user_goal",
            "task_category",
            "actions",
            "missing_information",
            "constraints",
            "safety_and_validation",
            "next_step",
            "mcp_routing",
        ):
            if part == "missing_information" and not everything:
                assert response.missing_information is None                  # the schema allows an empty list, which the domain reads as nothing missing
                continue
            assert getattr(response, part) is not None, part

    def test_every_enum_of_the_schema_is_accepted_by_the_domain(self, schema):
        """Each value of `task_category`, `next_step.status`, `action_type`... that the schema allows must be readable (test_schema.py checks the folders; this the values)."""
        answer = example(
            schema,
            schema.get("$defs", {}),
        )
        for section, field in (
            ("task_category", "domain"),
            ("task_category", "type"),
            ("task_category", "complexity"),
            ("next_step", "status"),
            ("intent", "primary"),
        ):
            node = schema["properties"][section]["properties"][field]
            for enum_value in node["enum"]:
                changed = json.loads(json.dumps(answer))
                changed[section][field] = enum_value
                assert Response.from_model_json(
                    changed,
                    USAGE,
                ) is not None, (
                    section,
                    field,
                    enum_value,
                )

    def test_the_schemas_of_the_movement_and_the_expression_flow_have_the_values_the_domain_knows(self):
        from session_runtime.domain.base_objects.session_objects.movement.value_objects.emotion import Emotion
        from session_runtime.domain.base_objects.session_objects.movement.value_objects.intensity import MAX_INTENSITY, MIN_INTENSITY
        emotion = read("schema", "response", "expression", "emotion.schema.json")
        intensity = read("schema", "response", "expression", "intensity.schema.json")
        found = json.dumps(emotion)
        assert all(member.value in found for member in Emotion)
        assert str(MIN_INTENSITY) in json.dumps(intensity) and str(MAX_INTENSITY) in json.dumps(intensity)
