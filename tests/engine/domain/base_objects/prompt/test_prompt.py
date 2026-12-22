"""T-09.3: the prompt (base_objects/prompt). The four cases of `TestPromptOverride` of old/tests/test_prompt_overrides.py are ported first."""
import dataclasses
import glob
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.prompt import Prompt
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.base_objects.prompt.value_objects.prompt_ref import SOURCE_KEYS, PromptRef
from engine.domain.base_objects.prompt.value_objects.schema_ref import SchemaRef
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT
from tests.support.flat_resources import RESOURCES_VIEW


class TestApplyOverride:
    """Ported from old/tests/test_prompt_overrides.py (TestPromptOverride): the same inputs give the same texts."""

    def test_no_override_leaves_the_prompt_as_it_is(self):
        assert PromptOverride().apply("the step prompt") == "the step prompt"

    def test_append_goes_after_the_prompt_after_a_blank_line(self):
        assert PromptOverride(append="more").apply("the step prompt") == "the step prompt\n\nmore"

    def test_replace_takes_the_place_of_the_prompt(self):
        assert PromptOverride(replace="new").apply("the step prompt") == "new"

    def test_replace_and_append_together_replace_first_then_append(self):
        assert PromptOverride(replace="new", append="more").apply("old") == "new\n\nmore"

    # --- new: the cases the old class left to its callers
    def test_appending_to_a_step_with_no_text_gives_the_appended_text(self):
        assert PromptOverride(append="only this").apply(None) == "only this"
        assert PromptOverride(append="only this").apply("") == "only this"

    def test_replacing_a_step_with_no_text_gives_the_replacement(self):
        assert PromptOverride(replace="new").apply(None) == "new"

    def test_an_empty_override_on_a_step_with_no_text_gives_nothing(self):
        assert PromptOverride().apply(None) is None


class TestPromptOverride:
    def test_both_parts_are_optional(self):
        override = PromptOverride()
        assert override.replace is None and override.append is None

    @pytest.mark.parametrize("field", ["replace", "append"])
    @pytest.mark.parametrize("refused_text", ["", "   ", 3, ["x"]])
    def test_a_part_that_is_blank_or_not_text_is_refused(self, field, refused_text):
        with pytest.raises(InvalidValue, match=field):
            PromptOverride(**{field: refused_text})

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            PromptOverride(append="x").append = "y"


class TestPromptRef:
    def test_a_file_under_prompts_is_accepted(self):
        assert PromptRef(file="prompts/profiles/tools/draft_writer.txt").file == "prompts/profiles/tools/draft_writer.txt"

    def test_a_windows_path_is_judged_like_a_unix_one(self):
        assert PromptRef(file="prompts\\profiles\\x.txt").file == "prompts\\profiles\\x.txt"

    @pytest.mark.parametrize(
        "file",
        [
            "other/x.txt",
            "x.txt",
            "../prompts/x.txt",
            "prompts/../x.txt",
            "prompts\\..\\x.txt",
            "/prompts/x.txt",
        ],
    )
    def test_a_file_outside_prompts_or_that_climbs_out_is_refused(self, file):
        with pytest.raises(InvalidValue, match="under prompts/"):
            PromptRef(file=file)

    def test_text_written_in_the_profile_is_accepted(self):
        assert PromptRef(text="Answer in one sentence.").text == "Answer in one sentence."

    @pytest.mark.parametrize("kwargs", [{}, {"file": "prompts/x.txt", "text": "also this"}])
    def test_exactly_one_of_file_and_text_is_needed(self, kwargs):
        with pytest.raises(InvalidValue, match="not both and not neither"):
            PromptRef(**kwargs)

    @pytest.mark.parametrize(
        "kwargs",
        [{"text": ""}, {"text": "   "}, {"file": ""}, {"file": "  "}, {"text": 5}],
    )
    def test_a_blank_reference_is_refused(self, kwargs):
        with pytest.raises(InvalidValue, match="non-empty"):
            PromptRef(**kwargs)

    def test_the_source_keys_are_file_and_text(self):
        assert SOURCE_KEYS == ("file", "text")

    def test_it_is_read_from_the_object_a_profile_writes(self):
        assert PromptRef.from_dict({"file": "prompts/x.txt"}) == PromptRef(file="prompts/x.txt")
        assert PromptRef.from_dict({"text": "hello"}) == PromptRef(text="hello")

    @pytest.mark.parametrize(
        "refused_reference",
        [
            {},
            {"file": "prompts/x.txt", "text": "y"},
            {"other": "x"},
            {"file": "prompts/x.txt", "other": 1},
            "prompts/x.txt",
            None,
            ["file"],
        ],
    )
    def test_an_object_that_is_not_one_key_of_file_or_text_is_refused(self, refused_reference):
        with pytest.raises(InvalidValue, match="file.*text"):
            PromptRef.from_dict(refused_reference)

    def test_the_content_of_the_object_is_checked_like_the_constructor_does(self):
        with pytest.raises(InvalidValue):
            PromptRef.from_dict({"file": "elsewhere/x.txt"})


class TestPromptRefsOfTheProfilesOfTheRepository:
    """The data folders are a contract (Q12-13): every prompt reference a profile writes today is a valid PromptRef."""

    def _references(self):
        found = []
        for path in sorted(glob.glob(os.path.join(
            str(RESOURCES_VIEW),
            "profiles",
            "*.json",
        ))):
            with open(path, encoding="utf-8") as handle:
                profile = json.load(handle)
            for step, override in (profile.get("overrides") or {}).items():
                for which in ("prompt_replace", "prompt_append"):
                    if which in override:
                        found.append((os.path.basename(path), step, which, override[which]))
        return found

    def test_there_are_references_to_check(self):
        assert len(self._references()) >= 4

    def test_every_one_parses_and_its_file_exists(self):
        for profile, step, which, reference_dictionary in self._references():
            ref = PromptRef.from_dict(reference_dictionary)
            assert ref.file is None or os.path.isfile(os.path.join(
                str(RESOURCES_VIEW),
                ref.file,
            )), (
                profile,
                step,
                which,
                reference_dictionary,
            )

    def test_every_one_is_a_valid_override_once_its_text_is_read(self):
        for profile, step, which, reference_dictionary in self._references():
            ref = PromptRef.from_dict(reference_dictionary)
            text = ref.text
            if text is None:
                with open(
                    os.path.join(
                        str(RESOURCES_VIEW),
                        ref.file,
                    ),
                    encoding="utf-8",
                ) as handle:
                    text = handle.read()
            assert PromptOverride(**{which.replace(
                "prompt_",
                "",
            ): text}).append or which == "prompt_replace"


class TestSchemaRef:
    def test_a_file_and_a_key(self):
        ref = SchemaRef(file="general/intent/intent.schema.json", key="intent")
        assert (ref.file, ref.key) == ("general/intent/intent.schema.json", "intent")

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"file": "", "key": "k"},
            {"file": "f", "key": " "},
            {"file": None, "key": "k"},
            {"file": "f", "key": 3},
        ],
    )
    def test_a_blank_or_not_text_part_is_refused(self, kwargs):
        with pytest.raises(InvalidValue):
            SchemaRef(**kwargs)

    def test_it_compares_by_value(self):
        assert SchemaRef(
            "f",
            "k",
        ) == SchemaRef(
            "f",
            "k",
        ) and hash(SchemaRef(
            "f",
            "k",
        )) == hash(SchemaRef(
            "f",
            "k",
        ))


class TestPrompt:
    def test_a_text_with_no_known_source(self):
        prompt = Prompt("You are the triage specialist.")
        assert prompt.text == "You are the triage specialist." and prompt.source is None

    def test_it_keeps_where_it_came_from(self):
        ref = PromptRef(file="prompts/1_triage_specialist.txt")
        assert Prompt("text", ref).source == ref

    @pytest.mark.parametrize("text", ["", "  \n", None, 3])
    def test_a_blank_text_is_refused(self, text):
        with pytest.raises(InvalidValue):
            Prompt(text)

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            Prompt("x").text = "y"


class TestPromptRefWrittenBack:
    def test_it_is_written_as_a_profile_writes_it(self):
        assert PromptRef(file="prompts/x.txt").to_dict() == {"file": "prompts/x.txt"} and PromptRef(text="Be short.").to_dict() == {"text": "Be short."}
        for ref in (PromptRef(file="prompts/x.txt"), PromptRef(text="Be short.")):
            assert PromptRef.from_dict(ref.to_dict()) == ref
