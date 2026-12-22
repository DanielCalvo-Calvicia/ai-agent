"""T-15.6 and T-15.7 (ADR-025): the REAL packs of the repository, each assembled as the service assembles them. A pack is read through its own folder only, so a file it needs that is
not in its folder is a problem here."""
import json
import pathlib

import pytest

from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
from engine.application.assembly.pack_assembler import PackAssembler
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from tests.support.fakes import FakeSettings

PROJECT = pathlib.Path(__file__).resolve().parents[2]
PACKS = PROJECT / "packs"
EVERY_VARIABLE = {
    "GOOGLE_API_KEY": "set",
    "ANTHROPIC_API_KEY": "set",
    "DYNAMICS_MCP_URL": "http://placeholder.invalid/mcp",
}
PROFILES = {
    "default": ["chat", "default", "identification"],
    "dynamics": ["dynamics", "dynamics_fast", "dynamics_fast_triage", "special"],
    "robot": ["gesture", "movement"],
}


def _packed(settings=None):
    fake_settings = FakeSettings(EVERY_VARIABLE if settings is None else settings)
    return PackAssembler(
        PackConfigSource(
            str(PACKS),
            fake_settings,
        ),
        new_known_names(),
        fake_settings,
    ).assemble()


def test_the_three_real_packs_assemble_with_no_problem():
    packed = _packed()
    assert packed.problems == {} and packed.is_usable()
    assert packed.pack_names == ["default", "dynamics", "robot"]


def test_the_profiles_are_the_nine_the_service_had_under_their_public_names():
    packed = _packed()
    expected = []
    for pack_name, local_names in PROFILES.items():
        for local_name in local_names:
            expected.append(f"{pack_name}-{local_name}")
    assert packed.public_profiles() == sorted(expected)


@pytest.mark.parametrize(
    "pack_name",
    sorted(PROFILES),
)
def test_a_pack_holds_only_the_profiles_it_should(pack_name):
    packed = _packed()
    assert sorted(packed.assemblies[pack_name].configuration.profiles) == PROFILES[pack_name]


def test_special_is_in_the_dynamics_pack_with_the_dynamics_server_and_default_has_no_tools():
    packed = _packed()
    dynamics = packed.assemblies["dynamics"]
    assert "special" in dynamics.configuration.profiles and "dynamics_microservice" in dynamics.server_names
    assert packed.assemblies["default"].server_names == [] and packed.assemblies["robot"].server_names == []


def test_the_servers_nothing_uses_and_the_unverified_profiles_are_not_in_any_pack():
    for pack in PACKS.iterdir():
        for name in ("aws_microservice", "fetch", "filesystem"):
            assert not (pack / "mcps" / f"{name}.json").exists()
        assert not (pack / "profiles" / "_unverified").exists()


def test_every_pack_carries_its_own_generic_prompt_capabilities_and_state_fields():
    for pack in PROFILES:
        for relative in (
            "prompts/0_generic_prompt.txt",
            "prompts/capabilities.txt",
            "prompts/9_answer_checker.txt",
            "config/state_fields.json",
        ):
            assert (PACKS / pack / relative).is_file(), (pack, relative)


def test_each_pack_declares_the_variables_it_needs_by_name_only():
    needs = {}
    for pack in PROFILES:
        declared = json.loads((PACKS / pack / "pack.json").read_text(encoding="utf-8"))
        assert list(declared) == ["requires_env"]
        needs[pack] = declared["requires_env"]
        for variable in declared["requires_env"]:
            assert variable.isupper() and "=" not in variable
    assert "DYNAMICS_MCP_URL" in needs["dynamics"] and "DYNAMICS_MCP_URL" not in needs["default"] + needs["robot"]


def test_a_variable_a_pack_needs_that_is_not_set_stops_it():
    packed = _packed({"GOOGLE_API_KEY": "set", "ANTHROPIC_API_KEY": "set"})
    assert packed.is_usable() is False
    assert "packs/dynamics/env/DYNAMICS_MCP_URL" in packed.problems


def test_nothing_in_resources_is_a_definition_any_more():
    assert sorted(path.name for path in (PROJECT / "resources").iterdir()) == ["config"]
    assert sorted(path.name for path in (PROJECT / "resources" / "config").iterdir()) == [
        "budget.json",
        "gemini_models.json",
        "measured_runs.json",
        "other_models.json",
    ]
