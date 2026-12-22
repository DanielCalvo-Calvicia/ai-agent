"""T-09.7: the declaration of a profile (base_objects/profile). Ported from the rules of `_check_profile`, `_check_inputs`, `_check_settings` and
`_prompt_overrides` of old/application/assembly/assemble.py that need no file and no other object, and from `TestTheProfiles` of old/tests/test_profiles.py;
the nine `profiles/*.json` are a contract: every one loads and is written back exactly as it is."""
import copy
import dataclasses
import glob
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.flow.value_objects.flow_name import FlowName
from engine.domain.base_objects.profile import Profile
from engine.domain.base_objects.profile.profile import KNOWN_KEYS
from engine.domain.base_objects.profile.value_objects.default_return import DefaultReturn
from engine.domain.base_objects.profile.value_objects.flow_override import FlowOverride
from engine.domain.base_objects.profile.value_objects.input_needs import InputNeeds
from engine.domain.base_objects.profile.value_objects.profile_name import DEFAULT_PROFILE, ProfileName
from engine.domain.base_objects.profile.value_objects.profile_settings import ProfileSettings
from engine.domain.base_objects.profile.value_objects.step_override import StepOverride
from engine.domain.base_objects.profile.value_objects.tested_on import TestedOn
from engine.domain.base_objects.profile.value_objects.token_hash import NO_HASH, TokenHash
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW

TOKEN = "ab" * 32


def _profile(**changes):
    profile_fields = {
        "name": "mine",
        "token_sha256": TOKEN,
        "flow": "special",
        "models": "claude_mixed",
    }
    profile_fields.update(changes)
    kept_fields = {}
    for key, field_value in profile_fields.items():
        if field_value is not ...:
            kept_fields[key] = field_value
    return Profile.from_dict(kept_fields)


class TestNamesAndSmallValues:
    @pytest.mark.parametrize(
        "name",
        ["default", "chat", "dynamics_fast", "a1", "0x", "special_v1-0", "my-profile"],
    )
    def test_a_profile_name_is_lower_case_letters_digits_underscore_and_hyphen(self, name):
        assert ProfileName(name).value == name

    @pytest.mark.parametrize(
        "name",
        [
            "",
            "  ",
            "Special",
            "-hidden",
            "_hidden",
            "special_v1.0",
            "with space",
            "ñ",
            3,
            "chat" + chr(10),
        ],
    )
    def test_any_other_name_is_refused(self, name):
        with pytest.raises(InvalidValue):
            ProfileName(name)

    def test_only_default_is_default(self):
        assert ProfileName(DEFAULT_PROFILE).is_default and not ProfileName("special").is_default and DEFAULT_PROFILE == "default"

    def test_a_token_hash_is_64_lower_case_hex_characters(self):
        assert TokenHash(TOKEN).value == TOKEN and TokenHash(NO_HASH).is_placeholder and not TokenHash(TOKEN).is_placeholder
        for bad in ("", "ab" * 31, "AB" * 32, "zz" * 32, None, 5, TOKEN + chr(10)):
            with pytest.raises(InvalidValue, match="64 lower-case hex"):
                TokenHash(bad)

    def test_the_default_return_is_text_or_full(self):
        assert [default_return.value for default_return in DefaultReturn] == ["text", "full"]
        with pytest.raises(InvalidValue, match="text, full"):
            DefaultReturn.of("everything")

    @pytest.mark.parametrize("day", ["2026-11-17", "2024-02-29"])
    def test_tested_is_a_real_day(self, day):
        assert TestedOn(day).value == day

    @pytest.mark.parametrize(
        "day",
        [
            "2026-13-01",
            "2025-02-29",
            "17/11/2026",
            "2026-1-1",
            "",
            20261117,
            "2026-11-17" + chr(10),
            "٢٠٢٦-١١-١٧",
        ],
    )
    def test_any_other_day_is_refused(self, day):
        with pytest.raises(InvalidValue):
            TestedOn(day)


class TestInputNeeds:
    def test_a_profile_with_no_inputs_takes_none(self):
        needs = InputNeeds.from_dict(None)
        assert needs.is_empty and needs.allowed_names == frozenset() and needs.to_dict() == {
            "requires": [],
            "accepts": [],
        }

    def test_required_and_accepted_are_both_allowed(self):
        needs = InputNeeds.from_dict({
            "requires": ["user_goal"],
            "accepts": ["intent", "next_step"],
        })
        assert needs.required_names == ("user_goal",) and needs.accepted_names == (
            "intent",
            "next_step",
        )
        assert needs.allowed_names == {"user_goal", "intent", "next_step"} and not needs.is_empty

    def test_each_part_is_optional_and_it_is_written_back(self):
        assert InputNeeds.from_dict({"accepts": ["reply"]}).required_names == ()
        needs = InputNeeds.from_dict({"requires": ["reply"], "accepts": ["speech_seconds"]})
        assert InputNeeds.from_dict(needs.to_dict()) == needs

    @pytest.mark.parametrize(
        "profile_fields, message",
        [
            ({"require": ["x"]}, "'require'"),
            ({"requires": "reply"}, "must be a list"),
            ({"accepts": {"a": 1}}, "must be a list"),
            ({"requires": ["a", "a"]}, "names a field twice"),
            ({"accepts": [""]}, "State field cannot be empty"),
            (["reply"], "must be an object"),
        ],
    )
    def test_a_wrong_one_is_refused_and_says_what_is_wrong(self, profile_fields, message):
        with pytest.raises(InvalidValue, match=message):
            InputNeeds.from_dict(profile_fields)


class TestSettings:
    def test_nothing_is_nothing(self):
        assert ProfileSettings.from_dict(None).is_empty and ProfileSettings().to_dict() == {}

    def test_whole_numbers_of_zero_or_more(self):
        settings = ProfileSettings.from_dict({"history_turns": 0, "max_mcp_calls_per_message": 5})
        assert settings.history_turns == 0 and settings.max_mcp_calls_per_message == 5 and settings.to_dict() == {
            "history_turns": 0,
            "max_mcp_calls_per_message": 5,
        }

    @pytest.mark.parametrize(
        "profile_fields, message",
        [
            ({"history_turns": -1}, "settings.history_turns must be a whole number"),
            ({"history_turns": True}, "settings.history_turns must be a whole number"),
            (
                {"max_mcp_calls_per_message": 2.5},
                "settings.max_mcp_calls_per_message must be a whole number",
            ),
            ({"max_mcp_calls_per_message": "5"}, "whole number"),
            ({"history": 3}, "'history'"),
            ([1], "must be an object"),
        ],
    )
    def test_anything_else_is_refused(self, profile_fields, message):
        with pytest.raises(InvalidValue, match=message):
            ProfileSettings.from_dict(profile_fields)


class TestOverrides:
    def test_a_step_override_changes_models_tools_and_the_prompt(self):
        override = StepOverride.from_dict({
            "models": ["claude-sonnet-5-5"],
            "tools": {"servers": []},
            "prompt_replace": {"text": "A"},
            "prompt_append": {"file": "prompts/profiles/x.txt"},
        })
        assert override.models.models.ids() == ["claude-sonnet-5-5"] and override.tools.servers == frozenset() and override.changes_prompt
        assert override.prompt_replace.text == "A" and override.prompt_append.file == "prompts/profiles/x.txt"
        assert StepOverride.from_dict(override.to_dict()) == override

    def test_an_override_with_no_prompt_does_not_change_it(self):
        assert not StepOverride.from_dict({"models": "claude_haiku"}).changes_prompt and not StepOverride().changes_prompt

    @pytest.mark.parametrize(
        "profile_fields, message",
        [
            ({"prompt": {"text": "x"}}, "'prompt'"),
            ({"prompt_append": {"text": ""}}, "non-empty text"),
            ({"prompt_append": {"text": "a", "file": "prompts/x"}}, r"\{\"file\""),
            ({"prompt_append": {"file": "other/x.txt"}}, "under prompts/"),
            ({"prompt_append": {"file": "prompts/../x.txt"}}, "under prompts/"),
            ({"prompt_replace": "text"}, r"\{\"file\""),
            ({"tools": ["a"]}, "must be an object"),
            ({"models": {"default": []}}, "must be a list of model ids or the name of a model set"),
            ("text", "must be an object"),
        ],
    )
    def test_a_wrong_override_is_refused(self, profile_fields, message):
        with pytest.raises(InvalidValue, match=message):
            StepOverride.from_dict(profile_fields)

    def test_a_flow_change_has_models_tools_and_the_models_of_steps(self):
        change = FlowOverride.from_dict({
            "models": "claude_haiku",
            "tools": {"servers": ["s"]},
            "steps": {"draft_writer": {"models": ["claude-sonnet-5-5"]}},
        })
        assert change.models.set_name.value == "claude_haiku" and change.tools.servers == frozenset({"s"})
        assert change.step_models["draft_writer"].models.ids() == ["claude-sonnet-5-5"]
        assert FlowOverride.from_dict(change.to_dict()) == change

    @pytest.mark.parametrize(
        "profile_fields, message",
        [
            ({"step": {}}, "'step'"),
            ({"steps": ["a"]}, "must be an object of step names"),
            ({"steps": {"a": {"tools": {}}}}, "steps.a must be an object with only `models`"),
            ({"steps": {"a": {}}}, "steps.a must be an object with only `models`"),
            ({"steps": {"a": "x"}}, "steps.a must be an object with only `models`"),
            ({"steps": {"": {"models": "x"}}}, "Step name cannot be empty"),
            ([], "must be an object"),
        ],
    )
    def test_a_wrong_flow_change_is_refused(self, profile_fields, message):
        with pytest.raises(InvalidValue, match=message):
            FlowOverride.from_dict(profile_fields)


class TestProfile:
    def test_it_is_read_from_its_file(self):
        profile = _profile(
            about="Mine.",
            tools={"servers": ["dynamics_microservice"]},
            inputs={"requires": ["reply"]},
            default_return="full",
        )
        assert profile.name.value == "mine" and profile.flow == FlowName("special") and profile.own_flow is None and profile.about == "Mine."
        assert profile.token_hash.value == TOKEN and profile.models.set_name.value == "claude_mixed" and profile.tools.servers == frozenset({"dynamics_microservice"})
        assert profile.inputs.required_names == ("reply",) and profile.default_return is DefaultReturn.FULL and profile.tested is None
        assert profile.flow_name == FlowName("special") and not profile.has_own_steps and profile.flow_change is None

    def test_default_needs_no_token_and_the_others_do(self):
        assert Profile.from_dict({"name": "default", "flow": "special"}).token_hash is None
        with pytest.raises(
            InvalidValue,
            match="token_sha256 must be the SHA-256 of the token, in 64 hex characters",
        ):
            Profile.from_dict({"name": "mine", "flow": "special"})
        with pytest.raises(InvalidValue, match="64 lower-case hex"):
            _profile(token_sha256="short")

    def test_a_profile_may_hold_the_token_its_hash_was_made_from_and_nothing_else(self):
        token = "a-development-token"
        digest = TokenHash.of_token(token).value
        profile = _profile(token_sha256=digest, token=token)
        assert profile.token == token and profile.token_hash.matches(token)
        assert profile.to_dict()["token"] == token and profile.to_dict()["token_sha256"] == digest
        assert Profile.from_dict(profile.to_dict()).token == token
        for wrong in ("another token", "", 5):
            with pytest.raises(InvalidValue):
                _profile(token_sha256=digest, token=wrong)
        with pytest.raises(InvalidValue):
            Profile.from_dict({"name": "default", "flow": "special", "token": token})

    def test_the_token_it_holds_never_changes_the_hash_of_the_profile(self):
        token = "a-development-token"
        digest = TokenHash.of_token(token).value
        without = _profile(token_sha256=digest)
        with_token = _profile(token_sha256=digest, token=token)
        flows = {"special": {"name": "special"}}
        sets = {"claude_mixed": {"name": "claude_mixed"}}
        assert without.compute_hash(
            flows,
            sets,
            {},
        ).value == with_token.compute_hash(
            flows,
            sets,
            {},
        ).value

    def test_no_tools_key_is_no_limit_and_an_empty_object_is_no_tool(self):
        assert _profile(tools=...).tools is None
        assert _profile(tools={}).tools.servers == frozenset() and _profile(tools={"servers": []}).tools.tools == frozenset()

    def test_its_own_steps_make_a_flow_named_like_the_profile(self):
        profile = _profile(
            flow=...,
            steps=["a", {"step": "b", "pause_if": "needs_user_input"}, "c"],
            on_pause="user_clarification",
            on_resume="answer_checker",
        )
        assert profile.flow is None and profile.has_own_steps and profile.own_flow.name.value == "mine" and profile.flow_name == FlowName("mine")
        assert profile.own_flow.step_names == (
            "a",
            "b",
            "c",
        ) and profile.own_flow.result_from.value == "c"       # the last step unless it says another
        assert _profile(
            flow=...,
            steps=["a", "b"],
            result_from="a",
        ).own_flow.result_from.value == "a"

    def test_a_profile_has_a_flow_or_steps_not_both_and_not_neither(self):
        with pytest.raises(InvalidValue, match="`flow` or `steps`, not both and not neither"):
            _profile(steps=["a"])
        with pytest.raises(InvalidValue, match="`flow` or `steps`, not both and not neither"):
            _profile(flow=...)

    @pytest.mark.parametrize(
        "key, field_value",
        [("result_from", "a"), ("on_pause", "user_clarification"), ("on_resume", "answer_checker")],
    )
    def test_what_belongs_to_a_flow_file_is_refused_with_a_flow_name(self, key, field_value):
        with pytest.raises(
            InvalidValue,
            match=f"{key} belongs to a profile that lists its own `steps`",
        ):
            _profile(**{key: field_value})

    @pytest.mark.parametrize(
        "changes, message",
        [
            ({"steps": []}, "steps must be a list of steps"),
            ({"steps": "a"}, "steps must be a list of steps"),
            ({"steps": ["a", "a"]}, "a step is listed twice"),
            ({"steps": ["a"], "result_from": "z"}, "result_from 'z' is not a step"),
            (
                {"steps": [{"step": "a", "pause_if": "needs_user_input"}]},
                "needs `on_pause` and `on_resume`",
            ),
            ({"steps": [{"step": "a", "optional": True}]}, "'optional'"),
        ],
    )
    def test_the_own_steps_follow_the_rules_of_a_flow(self, changes, message):
        with pytest.raises(InvalidValue, match=message):
            _profile(flow=..., **changes)

    @pytest.mark.parametrize(
        "changes, message",
        [
            ({"surprise": 1}, "unknown key 'surprise'"),
            ({"name": "other"}, "the file is called 'mine' but the name inside is 'other'"),
            ({"about": 3}, "about must be a text"),
            ({"default_return": "all"}, "text, full"),
            ({"overrides": []}, "overrides must be an object"),
            ({"flows": "x"}, "flows must be an object"),
            ({"initial_state": ["a"]}, "initial_state must be an object"),
            ({"overrides": {"w": {"surprise": 1}}}, "'surprise'"),
            ({"flows": {"special": {"surprise": 1}}}, "'surprise'"),
            (
                {"models": {"default": ["x"]}},
                "must be a list of model ids or the name of a model set",
            ),
            ({"tools": "dynamics"}, "must be an object"),
            ({"tools": {"server": ["a"]}}, "'server'"),
            ({"settings": {"history_turns": -1}}, "whole number"),
            ({"inputs": {"requires": "x"}}, "must be a list"),
            ({"tested": "yesterday"}, "YYYY-MM-DD"),
            ({"initial_state": {"": 1}}, "State field cannot be empty"),
        ],
    )
    def test_a_wrong_profile_is_refused_and_says_what_is_wrong(self, changes, message):
        profile_fields = {"name": "mine", "token_sha256": TOKEN, "flow": "special", **changes}
        with pytest.raises(InvalidValue, match=message):
            Profile.from_dict(profile_fields, "mine")

    def test_the_name_is_the_one_of_the_file_when_it_is_given(self):
        assert Profile.from_dict(
            {"flow": "special", "token_sha256": TOKEN},
            "from_the_file",
        ).name.value == "from_the_file"
        with pytest.raises(InvalidValue):
            Profile.from_dict({"flow": "special", "token_sha256": TOKEN})

    def test_it_changes_the_flow_it_runs_by_the_name_of_that_flow(self):
        profile = _profile(flows={
            "special": {"models": "claude_haiku"},
            "other": {"models": "proven"},
        })
        assert profile.flow_change.models.set_name.value == "claude_haiku"
        assert _profile(
            flow=...,
            steps=["a"],
            flows={"mine": {"tools": {"servers": []}}},
        ).flow_change.tools is not None

    def test_it_is_written_as_a_file_has_it_and_read_back(self):
        profile = _profile(
            about="x",
            tools={"servers": ["s"]},
            inputs={"requires": ["reply"], "accepts": []},
            default_return="full",
            settings={"history_turns": 2},
            overrides={"w": {"prompt_append": {"text": "t"}}},
            flows={"special": {"models": "proven"}},
            initial_state={"reply": "hi"},
            tested="2026-11-11",
        )
        assert Profile.from_dict(profile.to_dict()) == profile
        written = profile.to_dict()
        assert written["tested"] == "2026-11-11" and written["default_return"] == "full" and "schema_version" not in written
        assert _profile().to_dict()["tested"] is None and "default_return" not in _profile().to_dict() and "inputs" not in _profile().to_dict()

    def test_a_profile_with_own_steps_is_written_with_the_names_of_the_steps_that_have_no_rules(self):
        written = _profile(flow=..., steps=["a", {"step": "b", "retry_on_status": True}]).to_dict()
        assert written["steps"] == [
            "a",
            {"step": "b", "retry_on_status": True},
        ] and written["result_from"] == "b" and "flow" not in written

    def test_it_is_immutable_and_two_profiles_do_not_share_their_tables(self):
        profile = _profile()
        with pytest.raises(dataclasses.FrozenInstanceError):
            profile.about = "other"
        profile.overrides["x"] = None
        assert _profile().overrides == {}

    def test_the_known_keys_are_those_of_the_old_assembly(self):
        assert set(KNOWN_KEYS) == {
            "schema_version",
            "name",
            "about",
            "token_sha256",
            "token",
            "flow",
            "steps",
            "inputs",
            "default_return",
            "models",
            "tools",
            "settings",
            "overrides",
            "flows",
            "initial_state",
            "tested",
            "result_from",
            "on_pause",
            "on_resume",
        }


# ---------------------------------------------------------------------------------------------------------------------
# The real files: a contract
# ---------------------------------------------------------------------------------------------------------------------
def _read(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


@pytest.fixture(scope="module")
def raws():
    pattern = os.path.join(
        str(RESOURCES_VIEW),
        "profiles",
        "*.json",
    )
    raws_by_name = {}
    for file_path in sorted(glob.glob(pattern)):
        raws_by_name[os.path.basename(file_path)[:-5]] = _read(file_path)
    return raws_by_name


@pytest.fixture(scope="module")
def profiles(raws):
    return {name: Profile.from_dict(raw, name) for name, raw in raws.items()}


class TestTheProfilesOfTheRepository:
    def test_the_repository_has_exactly_these_nine(self, profiles):
        # ported from old/tests/test_profiles.py
        assert sorted(profiles) == [
            "chat",
            "default",
            "dynamics",
            "dynamics_fast",
            "dynamics_fast_triage",
            "gesture",
            "identification",
            "movement",
            "special",
        ]

    def test_each_is_written_back_exactly_as_its_file_has_it(self, profiles, raws):
        for name, profile in profiles.items():
            expected = {}
            for key, field_value in raws[name].items():
                if key != "schema_version":
                    expected[key] = field_value
            assert profile.to_dict() == expected, name
            assert Profile.from_dict(
                profile.to_dict(),
                name,
            ) == profile

    def test_every_profile_but_default_has_a_64_character_token_hash_and_default_has_none(self, profiles):
        # ported from old/tests/test_profiles.py
        assert profiles["default"].token_hash is None
        for name, profile in profiles.items():
            if name != "default":
                assert len(profile.token_hash.value) == 64 and not profile.token_hash.is_placeholder

    def test_each_has_its_own_token_hash(self, profiles):
        hashes = []
        for profile in profiles.values():
            if profile.token_hash is not None:
                hashes.append(profile.token_hash.value)
        assert len(set(hashes)) == len(hashes)

    @pytest.mark.parametrize(
        "name, flow",
        [
            ("identification", "identification"),
            ("chat", "conversation"),
            ("special", "special"),
            ("dynamics", "special"),
            ("default", "special"),
            ("movement", "movement"),
            ("gesture", "expression"),
            ("dynamics_fast", "fast"),
        ],
    )
    def test_each_names_the_flow_it_runs(self, profiles, name, flow):
        assert profiles[name].flow_name.value == flow and not profiles[name].has_own_steps

    def test_one_profile_lists_its_own_steps_and_is_the_only_one(self, profiles):
        names_with_own_steps = []
        for name, profile in profiles.items():
            if profile.has_own_steps:
                names_with_own_steps.append(name)
        assert names_with_own_steps == ["dynamics_fast_triage"]
        own = profiles["dynamics_fast_triage"].own_flow
        assert own.step_names == (
            "triage_specialist",
            "tool_selector",
            "tool_caller",
            "answer_writer",
        ) and own.result_from.value == "answer_writer" and own.can_ask

    def test_the_models_of_each_profile(self, profiles):
        # ported from old/tests/test_profiles.py
        model_set_names = {}
        for name, profile in profiles.items():
            model_set_names[name] = profile.models.set_name.value
        assert model_set_names == {
            "identification": "proven",
            "chat": "claude_haiku",
            "special": "claude_mixed",
            "dynamics": "claude_mixed",
            "default": "proven",
            "movement": "proven",
            "gesture": "proven",
            "dynamics_fast": "claude_fast",
            "dynamics_fast_triage": "claude_fast",
        }

    def test_identification_answers_with_the_whole_response_and_the_others_with_text(self, profiles):
        full_names = set()
        for name, profile in profiles.items():
            if profile.default_return is DefaultReturn.FULL:
                full_names.add(name)
        assert full_names == {"identification"}

    def test_the_inputs_each_profile_declares(self, profiles):
        # ported from old/tests/test_profiles.py
        assert profiles["chat"].inputs.required_names == ("user_goal", "task_category")
        assert profiles["gesture"].inputs.required_names == ("reply",) and profiles["gesture"].inputs.accepted_names == ("speech_seconds",)
        assert profiles["movement"].inputs.required_names == () and "next_step" in profiles["movement"].inputs.accepted_names
        empty_input_names = set()
        for name, profile in profiles.items():
            if profile.inputs.is_empty:
                empty_input_names.add(name)
        assert empty_input_names == {
            "identification",
            "special",
            "dynamics",
            "default",
            "dynamics_fast_triage",
        }

    def test_special_has_every_server_dynamics_has_only_its_own_and_the_others_have_none(self, profiles):
        # ported from old/tests/test_profiles.py `TestTheToolsOfEachProfile`
        assert profiles["special"].tools is None
        for name in ("dynamics", "dynamics_fast", "dynamics_fast_triage"):
            assert profiles[name].tools.servers == frozenset({"dynamics_microservice"}) and not profiles[name].tools.tools
        for name in ("identification", "chat", "default", "movement", "gesture"):
            assert profiles[name].tools.servers == frozenset() and profiles[name].tools.tools == frozenset(), name

    def test_special_and_dynamics_change_the_prompt_of_the_writer_and_the_planner_the_same_way(self, profiles):
        for name in ("special", "dynamics"):
            assert set(profiles[name].overrides) == {"draft_writer", "project_manager"}
            assert profiles[name].overrides["draft_writer"].prompt_append.file == "prompts/profiles/tools/draft_writer.txt"
            assert profiles[name].overrides["project_manager"].prompt_append.file == "prompts/profiles/tools/project_manager.txt"
            assert not profiles[name].overrides["draft_writer"].prompt_replace

    def test_no_real_profile_sets_settings_initial_state_or_flow_changes_yet(self, profiles):
        for profile in profiles.values():
            assert profile.settings.is_empty and not profile.initial_state and not profile.flows

    def test_the_generic_profiles_kept_aside_are_not_a_problem_for_the_object(self):
        # They are not loaded by the service (their folder starts with `_`), but each one is still a valid declaration.
        for path in sorted(glob.glob(os.path.join(
            str(RESOURCES_VIEW),
            "profiles",
            "_unverified",
            "*.json",
        ))):
            name = os.path.basename(path)[:-5]
            assert Profile.from_dict(
                _read(path),
                name,
            ).name.value == name
