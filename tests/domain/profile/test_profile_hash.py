"""T-09.7: the hash of a profile (base_objects/profile/helpers/compute_profile_hash). The old code cannot run now, so the check is the algorithm of
`AssembledProfile.profile_hash` of old/application/assembly/assemble.py written out again here (`old_algorithm`), compared over the nine real profiles, plus
one value worked out by hand for a tiny profile. The old fixtures print no hash (`docs/models/profiles.md` has none), so there is no recorded value to copy."""
import glob
import hashlib
import json
import os

import pytest

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.profile import Profile
from domain.base_objects.profile.helpers.compute_profile_hash import compute_profile_hash
from domain.base_objects.profile.value_objects.profile_hash import ProfileHash
from domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from tests.domain.layout_rules import PROJECT_ROOT


def _read(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def old_algorithm(data, flow_file, model_set_file, prompts):
    """What `_profile_hash` of the old assembly did, line by line: `data` is the profile file as read, `flow_file` the file of the flow it names."""
    models = data.get("models")
    content = {
        "profile": {k: v for k, v in data.items() if k not in ("token_sha256", "tested")},
        "flow": flow_file,
        "model_set": model_set_file if isinstance(models, str) else None,
        "prompts": {step: {"replace": p.replace, "append": p.append} for step, p in sorted(prompts.items())},
    }
    return hashlib.sha256(json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


FLOWS = {"f": {"schema_version": 1, "name": "f", "steps": [{"step": "a"}], "result_from": "a"}}
SETS = {"m": {"schema_version": 1, "name": "m", "default": ["x"]}}
TINY = {"schema_version": 1, "name": "mine", "flow": "f", "models": "m", "tools": {"servers": []}, "token_sha256": "1" * 64, "tested": "2026-11-17"}


def _hash(data=TINY, flows=FLOWS, sets=SETS, prompts=None):
    return compute_profile_hash(Profile.from_dict(data, data["name"]), flows, sets, prompts or {}).value


class TestTheHash:
    def test_it_is_a_profile_hash_of_64_hex_characters(self):
        value = compute_profile_hash(Profile.from_dict(TINY, "mine"), FLOWS, SETS, {})
        assert isinstance(value, ProfileHash) and len(value.value) == 64
        with pytest.raises(InvalidValue):
            ProfileHash("not a hash")

    def test_a_tiny_profile_has_the_value_worked_out_by_hand(self):
        expected = "d419025325e5e95c43a016970d5e492853bc69901a5b311abbdccee7839e8223"
        assert _hash(prompts={"a": PromptOverride(append="T")}) == expected

    def test_it_is_the_same_twice(self):
        assert _hash() == _hash()

    def test_the_token_and_the_tested_note_do_not_change_it(self):
        assert _hash({**TINY, "token_sha256": "2" * 64}) == _hash({**TINY, "token_sha256": "3" * 64}) == _hash({**TINY, "tested": None})

    @pytest.mark.parametrize("changes", [{"models": "other"}, {"models": ["claude-haiku-4-5"]}, {"tools": {"servers": ["s"]}}, {"tools": None},
                                         {"overrides": {"a": {"prompt_append": {"text": "x"}}}}, {"about": "changed"}, {"default_return": "full"},
                                         {"inputs": {"requires": ["reply"], "accepts": []}}])
    def test_anything_else_in_the_file_changes_it(self, changes):
        changed = {key: value for key, value in {**TINY, **changes}.items() if value is not None}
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
        own = {"schema_version": 1, "name": "mine", "steps": ["a"], "result_from": "a", "models": "m", "token_sha256": "1" * 64}
        assert _hash(own, flows={}) == _hash(own, flows=FLOWS)


class TestTheHashOfTheRealProfiles:
    @pytest.fixture(scope="class")
    def files(self):
        read = lambda kind: {os.path.basename(p)[:-5]: _read(p) for p in sorted(glob.glob(os.path.join(PROJECT_ROOT, kind, "*.json")))}
        return {"profiles": read("profiles"), "flows": read("flows"), "model_sets": read("model_sets")}

    @staticmethod
    def _prompts(profile):
        def text(ref):
            if ref is None:
                return None
            if ref.text is not None:
                return ref.text
            with open(os.path.join(PROJECT_ROOT, ref.file), encoding="utf-8") as handle:
                return handle.read()
        return {step: PromptOverride(text(o.prompt_replace), text(o.prompt_append)) for step, o in profile.overrides.items() if o.changes_prompt}

    def test_each_has_the_hash_the_old_algorithm_gives_for_the_same_files(self, files):
        for name, data in files["profiles"].items():
            profile = Profile.from_dict(data, name)
            prompts = self._prompts(profile)
            expected = old_algorithm(data, files["flows"].get(data.get("flow")), files["model_sets"].get(data.get("models")), prompts)
            assert compute_profile_hash(profile, files["flows"], files["model_sets"], prompts).value == expected, name

    def test_two_profiles_have_two_hashes_even_when_they_run_the_same_flow(self, files):
        values = {}
        for name, data in files["profiles"].items():
            profile = Profile.from_dict(data, name)
            values[name] = compute_profile_hash(profile, files["flows"], files["model_sets"], self._prompts(profile)).value
        assert len(set(values.values())) == len(values)
        assert values["special"] != values["dynamics"]

    def test_a_prompt_that_changes_changes_the_hash_of_the_profile_that_uses_it(self, files):
        profile = Profile.from_dict(files["profiles"]["special"], "special")
        prompts = self._prompts(profile)
        before = compute_profile_hash(profile, files["flows"], files["model_sets"], prompts).value
        prompts["draft_writer"] = PromptOverride(append=prompts["draft_writer"].append + " Be short.")
        assert compute_profile_hash(profile, files["flows"], files["model_sets"], prompts).value != before
