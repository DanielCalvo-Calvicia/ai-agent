"""T-09.7: the hash of a profile (`Profile.compute_hash`). The old code cannot run now, so the check is the algorithm of
`AssembledProfile.profile_hash` of old/application/assembly/assemble.py written out again here (`old_algorithm`), compared over the nine real profiles, plus
one value worked out by hand for a tiny profile. The old fixtures print no hash (`docs/models/profiles.md` has none), so there is no recorded value to copy."""
import glob
import hashlib
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.profile import Profile
from engine.domain.base_objects.profile.value_objects.profile_hash import ProfileHash
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW


def _read(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def old_algorithm(profile_fields, flow_file, model_set_file, prompts):
    """What `_profile_hash` of the old assembly did, line by line: `profile_fields` is the profile file as read, `flow_file` the file of the flow it names."""
    models = profile_fields.get("models")
    profile_without_token = {}
    for key, field_value in profile_fields.items():
        if key not in ("token_sha256", "token", "tested"):
            profile_without_token[key] = field_value
    prompt_texts = {}
    for step, override in sorted(prompts.items()):
        prompt_texts[step] = {
            "replace": override.replace,
            "append": override.append,
        }
    content = {
        "profile": profile_without_token,
        "flow": flow_file,
        "model_set": model_set_file if isinstance(models, str) else None,
        "prompts": prompt_texts,
    }
    return hashlib.sha256(json.dumps(
        content,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")).hexdigest()


FLOWS = {"f": {"schema_version": 1, "name": "f", "steps": [{"step": "a"}], "result_from": "a"}}
SETS = {"m": {"schema_version": 1, "name": "m", "default": ["x"]}}
TINY = {
    "schema_version": 1,
    "name": "mine",
    "flow": "f",
    "models": "m",
    "tools": {"servers": []},
    "token_sha256": "1" * 64,
    "tested": "2026-11-17",
}


def _hash(profile_fields=TINY, flows=FLOWS, sets=SETS, prompts=None):
    return Profile.from_dict(
        profile_fields,
        profile_fields["name"],
    ).compute_hash(
        flows,
        sets,
        prompts or {},
    ).value


class TestTheHash:
    def test_it_is_a_profile_hash_of_64_hex_characters(self):
        field_value = Profile.from_dict(TINY, "mine").compute_hash(FLOWS, SETS, {})
        assert isinstance(field_value, ProfileHash) and len(field_value.value) == 64
        with pytest.raises(InvalidValue):
            ProfileHash("not a hash")

    def test_a_tiny_profile_has_the_value_worked_out_by_hand(self):
        expected = "d419025325e5e95c43a016970d5e492853bc69901a5b311abbdccee7839e8223"
        assert _hash(prompts={"a": PromptOverride(append="T")}) == expected

    def test_it_is_the_same_twice(self):
        assert _hash() == _hash()

    def test_the_token_and_the_tested_note_do_not_change_it(self):
        assert _hash({
            **TINY,
            "token_sha256": "2" * 64,
        }) == _hash({
            **TINY,
            "token_sha256": "3" * 64,
        }) == _hash({
            **TINY,
            "tested": None,
        })

    @pytest.mark.parametrize(
        "changes",
        [
            {"models": "other"},
            {"models": ["claude-haiku-4-5"]},
            {"tools": {"servers": ["s"]}},
            {"tools": None},
            {"overrides": {"a": {"prompt_append": {"text": "x"}}}},
            {"about": "changed"},
            {"default_return": "full"},
            {"inputs": {"requires": ["reply"], "accepts": []}},
        ],
    )
    def test_anything_else_in_the_file_changes_it(self, changes):
        changed = {}
        for key, field_value in {**TINY, **changes}.items():
            if field_value is not None:
                changed[key] = field_value
        assert _hash(changed) != _hash()

    def test_the_flow_file_the_model_set_file_and_the_prompts_change_it(self):
        assert _hash(flows={"f": {**FLOWS["f"], "result_from": "b"}}) != _hash()
        assert _hash(sets={"m": {**SETS["m"], "default": ["y"]}}) != _hash()
        assert _hash(prompts={"a": PromptOverride(append="T")}) != _hash(prompts={"a": PromptOverride(append="U")}) != _hash()
        assert _hash(prompts={"a": PromptOverride(replace="T")}) != _hash(prompts={"a": PromptOverride(append="T")})

    def test_the_order_of_the_prompts_does_not_matter(self):
        one = {"a": PromptOverride(append="1"), "b": PromptOverride(append="2")}
        assert _hash(prompts=one) == _hash(prompts=dict(reversed(list(one.items()))))

    def test_a_model_list_has_no_model_set_in_it_and_own_steps_have_no_flow_file(self):
        listed = {**TINY, "models": ["gemini-3.1-flash-lite"]}
        assert _hash(listed, sets={}) == _hash(listed, sets=SETS)
        own = {
            "schema_version": 1,
            "name": "mine",
            "steps": ["a"],
            "result_from": "a",
            "models": "m",
            "token_sha256": "1" * 64,
        }
        assert _hash(own, flows={}) == _hash(own, flows=FLOWS)


class TestTheHashOfTheRealProfiles:
    @pytest.fixture(scope="class")
    def files(self):
        def read(kind):
            pattern = os.path.join(
                str(RESOURCES_VIEW),
                kind,
                "*.json",
            )
            read_files = {}
            for file_path in sorted(glob.glob(pattern)):
                read_files[os.path.basename(file_path)[:-5]] = _read(file_path)
            return read_files

        return {
            "profiles": read("profiles"),
            "flows": read("flows"),
            "model_sets": read("model_sets"),
        }

    @staticmethod
    def _prompts(profile):
        def text(ref):
            if ref is None:
                return None
            if ref.text is not None:
                return ref.text
            with open(
                os.path.join(
                    str(RESOURCES_VIEW),
                    ref.file,
                ),
                encoding="utf-8",
            ) as handle:
                return handle.read()
        prompt_overrides = {}
        for step, override in profile.overrides.items():
            if override.changes_prompt:
                prompt_overrides[step] = PromptOverride(
                    text(override.prompt_replace),
                    text(override.prompt_append),
                )
        return prompt_overrides

    def test_each_has_the_hash_the_old_algorithm_gives_for_the_same_files(self, files):
        for name, profile_fields in files["profiles"].items():
            profile = Profile.from_dict(profile_fields, name)
            prompts = self._prompts(profile)
            expected = old_algorithm(
                profile_fields,
                files["flows"].get(profile_fields.get("flow")),
                files["model_sets"].get(profile_fields.get("models")),
                prompts,
            )
            assert profile.compute_hash(
                files["flows"],
                files["model_sets"],
                prompts,
            ).value == expected, name

    def test_two_profiles_have_two_hashes_even_when_they_run_the_same_flow(self, files):
        values = {}
        for name, profile_fields in files["profiles"].items():
            profile = Profile.from_dict(profile_fields, name)
            values[name] = profile.compute_hash(
                files["flows"],
                files["model_sets"],
                self._prompts(profile),
            ).value
        assert len(set(values.values())) == len(values)
        assert values["special"] != values["dynamics"]

    def test_a_prompt_that_changes_changes_the_hash_of_the_profile_that_uses_it(self, files):
        profile = Profile.from_dict(files["profiles"]["special"], "special")
        prompts = self._prompts(profile)
        before = profile.compute_hash(files["flows"], files["model_sets"], prompts).value
        prompts["draft_writer"] = PromptOverride(append=prompts["draft_writer"].append + " Be short.")
        assert profile.compute_hash(files["flows"], files["model_sets"], prompts).value != before
