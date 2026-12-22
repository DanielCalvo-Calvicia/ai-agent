"""T-09.7: the registry of the configured service (base_objects/agent_configuration): AgentConfiguration, AssemblyReport, ProblemKey. Ported from the `Agent` class
of old/application/runtime/profile/assembled.py (`profile`, `disabled`, `all_problems`) and from the lookup cases of old/tests/test_assemble.py; checking and building
it from the files is operations/assembly (T-09.9)."""
import dataclasses
import glob
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration import AgentConfiguration
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.errors.unknown_profile import UnknownProfile
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.flow import Flow
from engine.domain.base_objects.model_set import ModelSet
from engine.domain.base_objects.profile import Profile
from engine.domain.base_objects.prompt.prompt import Prompt
from engine.domain.base_objects.step import Step
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW

SPECIAL = ProblemKey(ProblemKind.PROFILES, "special")
FLOW_FAST = ProblemKey(ProblemKind.FLOWS, "fast")


class TestProblemKey:
    def test_it_is_a_kind_and_a_name_written_with_a_slash(self):
        assert SPECIAL.value == "profiles/special" and SPECIAL.is_profile and not FLOW_FAST.is_profile
        kind_values = []
        for kind in ProblemKind:
            kind_values.append(kind.value)
        assert kind_values == [
            "profiles",
            "flows",
            "step_defs",
            "model_sets",
            "state_fields",
            "packs",
        ]

    def test_it_is_read_back_from_its_text(self):
        assert ProblemKey.of("profiles/special") == SPECIAL and ProblemKey.of("step_defs/a/b").name == "a/b"
        assert all(ProblemKey.of(key.value) == key for key in (SPECIAL, FLOW_FAST))

    @pytest.mark.parametrize(
        "text",
        ["special", "ghosts/special", "profiles/", "profiles/  ", "", None],
    )
    def test_anything_else_is_refused(self, text):
        with pytest.raises(InvalidValue):
            ProblemKey.of(text)

    def test_the_kind_must_be_a_kind(self):
        with pytest.raises(InvalidValue, match="ProblemKind"):
            ProblemKey("profiles", "special")


class TestAssemblyReport:
    def test_an_empty_report_has_no_problem(self):
        report = AssemblyReport()
        assert not report.has_problems and report.disabled() == {} and report.all_problems() == [] and report.problems_of(SPECIAL) == ()

    def test_adding_a_problem_gives_a_new_report(self):
        empty = AssemblyReport()
        one = empty.with_problem(
            SPECIAL,
            "token_sha256 must be the SHA-256 of the token",
        ).with_problem(
            SPECIAL,
            "unknown model set 'x'",
        )
        assert not empty.has_problems and one.has_problems
        assert one.problems_of(SPECIAL) == (
            "token_sha256 must be the SHA-256 of the token",
            "unknown model set 'x'",
        )

    def test_only_a_profile_with_a_problem_is_disabled_and_the_reasons_are_joined(self):
        empty_report = AssemblyReport()
        one_problem = empty_report.with_problem(
            SPECIAL,
            "one",
        )
        two_problems = one_problem.with_problem(
            SPECIAL,
            "two",
        )
        report = two_problems.with_problem(
            FLOW_FAST,
            "flow problem",
        )
        assert report.disabled() == {"special": "one; two"}
        assert report.all_problems() == ["one", "two", "flow problem"]

    def test_a_report_can_be_made_from_a_table_and_a_key_with_no_message_is_not_a_problem(self):
        report = AssemblyReport({SPECIAL: ["one"], FLOW_FAST: []})
        assert report.problems == {SPECIAL: ("one",)} and report.disabled() == {"special": "one"}

    @pytest.mark.parametrize(
        "problems",
        [{"profiles/special": ["x"]}, {SPECIAL: "one"}, {SPECIAL: [""]}, {SPECIAL: [3]}],
    )
    def test_a_wrong_table_is_refused(self, problems):
        with pytest.raises(InvalidValue):
            AssemblyReport(problems)

    def test_a_problem_needs_a_message(self):
        with pytest.raises(InvalidValue):
            AssemblyReport().with_problem(SPECIAL, " ")

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            AssemblyReport().problems = {}


def _read(*parts):
    with open(
        os.path.join(
            str(RESOURCES_VIEW),
            *parts,
        ),
        encoding="utf-8",
    ) as handle:
        return json.load(handle)


def _all(kind, build):
    pattern = os.path.join(
        str(RESOURCES_VIEW),
        kind,
        "*.json",
    )
    built = {}
    for file_path in sorted(glob.glob(pattern)):
        file_name = os.path.basename(file_path)
        built[file_name[:-5]] = build(
            _read(
                kind,
                file_name,
            ),
            file_name[:-5],
        )
    return built


def _profiles_without_special(real):
    remaining = {}
    for profile_name, profile in real["profiles"].items():
        if profile_name != "special":
            remaining[profile_name] = profile
    return remaining


@pytest.fixture(scope="module")
def real():
    return dict(
        profiles=_all("profiles", Profile.from_dict),
        flows=_all("flows", Flow.from_dict),
        steps=_all("step_defs", Step.from_dict),
        model_sets=_all("model_sets", ModelSet.from_dict),
    )


class TestAgentConfiguration:
    def test_an_empty_one_has_nothing_and_no_problem(self):
        config = AgentConfiguration()
        assert config.profiles == {} and config.flows == {} and config.steps == {} and config.disabled() == {} and config.all_problems() == []

    def test_the_real_files_make_a_configuration_that_answers_every_lookup(self, real):
        config = AgentConfiguration(**real)
        assert config.profile("special").name.value == "special" and config.step("draft_writer").name.value == "draft_writer"
        assert config.flows["special"].name.value == "special" and config.model_sets["claude_mixed"].name.value == "claude_mixed"

    def test_an_unknown_or_disabled_profile_raises_unknown_profile(self, real):
        config = AgentConfiguration(**{
            **real,
            "profiles": _profiles_without_special(real),
        })
        with pytest.raises(UnknownProfile, match="unknown or disabled profile 'special'") as caught:
            config.profile("special")
        assert caught.value.name == "special" and isinstance(caught.value, KeyError)
        with pytest.raises(UnknownProfile):
            config.profile("ghost")

    def test_the_flow_of_a_profile_is_the_file_it_names_or_its_own_steps(self, real):
        config = AgentConfiguration(**real)
        assert config.flow_of(config.profile("chat")).name.value == "conversation"
        assert config.flow_of(config.profile("dynamics")) is config.flow_of(config.profile("special")) is real["flows"]["special"]
        triage = config.profile("dynamics_fast_triage")
        assert config.flow_of(triage) is triage.own_flow and config.flow_of(triage).name.value == "dynamics_fast_triage"

    def test_a_profile_that_names_a_flow_that_does_not_exist_is_a_config_error(self, real):
        config = AgentConfiguration(**{**real, "flows": {}})
        with pytest.raises(ConfigError, match="profile 'chat': unknown flow 'conversation'"):
            config.flow_of(config.profile("chat"))

    def test_an_unknown_step_is_a_config_error_and_a_code_step_has_no_prompt(self, real):
        config = AgentConfiguration(**real)
        with pytest.raises(ConfigError, match="unknown step 'ghost'"):
            config.step("ghost")
        assert config.prompt_of("tool_caller") is None

    def test_the_prompts_are_kept_by_step(self, real):
        config = AgentConfiguration(
            **real,
            step_prompts={"draft_writer": Prompt("Write.")},
        )
        assert config.prompt_of("draft_writer").text == "Write." and config.prompt_of("editor_in_chief") is None

    def test_the_report_gives_the_disabled_profiles_and_the_problems(self, real):
        report = AssemblyReport().with_problem(SPECIAL, "a problem")
        config = AgentConfiguration(
            **{**real, "profiles": _profiles_without_special(real)},
            report=report,
        )
        assert config.disabled() == {"special": "a problem"} and config.all_problems() == ["a problem"]

    def test_each_one_is_kept_under_its_own_name(self, real):
        with pytest.raises(InvalidValue, match="profiles: 'other' holds 'special'"):
            AgentConfiguration(profiles={"other": real["profiles"]["special"]})
        with pytest.raises(InvalidValue, match="flows: 'other' holds 'special'"):
            AgentConfiguration(flows={"other": real["flows"]["special"]})
        with pytest.raises(InvalidValue, match="steps: 'other' holds 'draft_writer'"):
            AgentConfiguration(steps={"other": real["steps"]["draft_writer"]})
        with pytest.raises(InvalidValue, match="model_sets: 'other' holds 'proven'"):
            AgentConfiguration(model_sets={"other": real["model_sets"]["proven"]})

    def test_a_prompt_belongs_to_a_step_that_exists(self, real):
        with pytest.raises(InvalidValue, match="step_prompts: 'ghost' is not one of the steps"):
            AgentConfiguration(
                steps=real["steps"],
                step_prompts={"ghost": Prompt("x")},
            )

    def test_it_does_not_share_its_tables_with_the_caller(self, real):
        profiles = dict(real["profiles"])
        config = AgentConfiguration(profiles=profiles)
        profiles.clear()
        assert "special" in config.profiles

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            AgentConfiguration().profiles = {}
