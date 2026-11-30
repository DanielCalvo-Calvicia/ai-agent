"""T-09.5: the model sets and the prices (base_objects/model_set). Ported from `TestMistakes` and `TestShippedModelSets` of
old/tests/test_model_config.py (what concerns a set alone; the cases about steps and profiles are operations/, T-09.9), plus the real files of
`model_sets/` and `config/`, which are a contract: every one of them loads."""
import dataclasses
import glob
import json
import os

import pytest

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from engine.domain.base_objects.model_set import ModelSet
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from engine.domain.base_objects.model_set.value_objects.model_choice import ModelChoice
from engine.domain.base_objects.model_set.value_objects.model_price import ModelPrice
from engine.domain.base_objects.model_set.value_objects.model_set_name import DEFAULT_MODEL_SET, ModelSetName
from tests.architecture.domain_guard.layout_rules import PROJECT_ROOT

LITE, FLASH = "gemini-3.1-flash-lite", "gemini-3.6-flash"


class TestFallbackList:
    def test_the_first_model_answers_and_the_rest_are_the_fallback(self):
        models = FallbackList.of([LITE, "gemini-3.5-flash-lite", "gemini-3-flash-preview"])
        assert models.first.id == LITE
        assert [model.id for model in models.fallbacks] == [
            "gemini-3.5-flash-lite",
            "gemini-3-flash-preview",
        ]
        assert models.ids() == [
            LITE,
            "gemini-3.5-flash-lite",
            "gemini-3-flash-preview",
        ] and len(models) == 3
        assert [model.id for model in models] == models.ids()

    def test_one_model_has_no_fallback(self):
        assert FallbackList.of(["claude-haiku-4-5"]).fallbacks == ()

    @pytest.mark.parametrize(
        "model_list_value",
        [
            [],
            (),
            None,
            "gemini-3.6-flash",
            {"default": [FLASH]},
            3,
        ],
    )
    def test_it_must_be_a_list_with_something_in_it(self, model_list_value):
        # ported: "a list must not be empty and must be a list" (a string is the name of a set, and a table is not a list)
        with pytest.raises(InvalidValue, match="must be a list of model ids"):
            FallbackList.of(model_list_value)

    def test_an_unknown_model_is_refused_and_named(self):
        with pytest.raises(InvalidValue, match="'gemini-9-ultra' is not a model of the catalog"):
            FallbackList.of([LITE, "gemini-9-ultra"])

    def test_a_model_listed_twice_is_refused(self):
        with pytest.raises(InvalidValue, match="listed twice"):
            FallbackList.of([LITE, FLASH, LITE])

    def test_a_model_of_another_provider_can_be_the_fallback(self):
        assert FallbackList.of([LITE, "claude-haiku-4-5"]).fallbacks[0].is_anthropic()

    def test_it_is_immutable_and_compares_by_value(self):
        assert FallbackList.of([LITE]) == FallbackList.of([LITE]) and hash(FallbackList.of([LITE])) == hash(FallbackList.of([LITE]))
        with pytest.raises(dataclasses.FrozenInstanceError):
            FallbackList.of([LITE]).models = ()

    def test_it_can_be_built_from_models_but_not_from_anything_else(self):
        assert FallbackList((get_selected_model(LITE),)).first.id == LITE
        with pytest.raises(InvalidValue):
            FallbackList((LITE,))
        with pytest.raises(InvalidValue):
            FallbackList(())


class TestModelSet:
    def test_it_is_read_from_the_object_of_a_file(self):
        model_set = ModelSet.from_dict({
            "schema_version": 1,
            "name": "mixed",
            "default": [LITE],
            "project_manager": [FLASH, LITE],
        })
        assert model_set.name == ModelSetName("mixed") and model_set.default.ids() == [LITE]
        assert model_set.steps["project_manager"].ids() == [FLASH, LITE]

    def test_keys_that_start_with_an_underscore_are_ignored(self):
        # ported: "keys that start with an underscore are ignored in a set"
        model_set = ModelSet.from_dict({
            "schema_version": 1,
            "name": "ok",
            "_about": "text",
            "_note": 3,
            "default": [FLASH],
        })
        assert model_set.default.ids() == [FLASH] and model_set.steps == {}

    def test_a_step_without_an_entry_gets_the_default_and_a_step_with_one_gets_its_own(self):
        model_set = ModelSet.from_dict({"name": "s", "default": [LITE], "project_manager": [FLASH]})
        assert model_set.models_for("project_manager").ids() == [FLASH] and model_set.models_for("draft_writer").ids() == [LITE]

    def test_a_set_with_no_default_says_nothing_about_the_steps_it_does_not_name(self):
        model_set = ModelSet.from_dict({"name": "s", "project_manager": [FLASH]})
        assert model_set.default is None and model_set.models_for("draft_writer") is None

    def test_it_needs_a_default_or_at_least_one_step(self):
        # ported: "needs `default` or at least one step"
        with pytest.raises(InvalidValue, match="needs `default` or at least one step"):
            ModelSet.from_dict({"schema_version": 1, "name": "bad", "_about": "no entries"})

    def test_a_bad_list_names_the_key_it_is_in(self):
        with pytest.raises(
            InvalidValue,
            match="project_manager: 'nope' is not a model of the catalog",
        ):
            ModelSet.from_dict({"name": "bad", "default": [LITE], "project_manager": ["nope"]})
        with pytest.raises(InvalidValue, match="default: must be a list of model ids"):
            ModelSet.from_dict({"name": "bad", "default": []})

    def test_it_writes_its_entries_as_a_file_has_them_and_reads_them_back(self):
        entries = {"default": [LITE, FLASH], "project_manager": [FLASH]}
        model_set = ModelSet.from_dict({"name": "s", **entries})
        assert model_set.to_dict() == entries and ModelSet.from_dict({
            "name": "s",
            **model_set.to_dict(),
        }) == model_set

    def test_the_name_can_be_given_apart_from_the_object(self):
        assert ModelSet.from_dict(
            {"default": [LITE]},
            "from-the-file-name",
        ).name.value == "from-the-file-name"

    def test_a_set_with_no_name_is_refused(self):
        with pytest.raises(InvalidValue, match="Model set name"):
            ModelSet.from_dict({"default": [LITE]})

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            ModelSet.from_dict({"name": "s", "default": [LITE]}).default = None


class TestCheckModelSet:
    def test_it_gives_the_model_set_of_a_good_file(self):
        assert ModelSet.from_file(
            "ok",
            {"schema_version": 1, "name": "ok", "default": [FLASH]},
        ).default.ids() == [FLASH]

    def test_a_mistake_is_a_config_error_that_names_the_file(self):
        # ported: "a model set with an unknown model is refused" and "needs `default` or at least one step"
        with pytest.raises(ConfigError, match="model_sets/bad.json: default: 'nope'"):
            ModelSet.from_file("bad", {"default": ["nope"]})
        with pytest.raises(
            ConfigError,
            match="model_sets/bad.json: A model set needs `default` or at least one step",
        ):
            ModelSet.from_file("bad", {"schema_version": 1, "name": "bad", "_about": "no entries"})

    def test_a_config_error_is_still_a_value_error(self):
        with pytest.raises(ValueError, match="model_sets/bad.json"):
            ModelSet.from_file("bad", {"default": []})

    def test_an_unknown_step_is_not_its_business(self):
        """The steps are above the model sets: a key that is not a step is found by operations/assembly (T-09.9), with the profiles."""
        assert ModelSet.from_file(
            "typo",
            {"project_manger": [FLASH]},
        ).steps["project_manger"].ids() == [FLASH]


class TestModelSetName:
    def test_the_service_runs_on_proven_unless_a_profile_says_otherwise(self):
        assert DEFAULT_MODEL_SET == "proven" and ModelSetName(DEFAULT_MODEL_SET).value == "proven"

    @pytest.mark.parametrize("name_value", ["", "  ", None, 3])
    def test_a_blank_name_is_refused(self, name_value):
        with pytest.raises(InvalidValue, match="Model set name cannot be empty"):
            ModelSetName(name_value)


class TestPrices:
    def test_a_price_is_per_million_tokens_and_zero_or_more(self):
        price = ModelPrice(0.25, 1.5)
        assert (
            price.input_per_million,
            price.output_per_million,
        ) == (
            0.25,
            1.5,
        ) and ModelPrice(
            0,
            0,
        ).input_per_million == 0

    @pytest.mark.parametrize(
        "args",
        [(-1, 1), (1, -0.1), (float("nan"), 1), (1, float("inf")), ("1", 1), (None, 1), (True, 1)],
    )
    def test_a_negative_or_not_finite_or_not_number_price_is_refused(self, args):
        with pytest.raises(InvalidValue):
            ModelPrice(*args)

    def test_an_entry_of_a_file_gives_its_price_and_a_text_of_a_number_is_a_number(self):
        assert ModelPrice.from_entry({
            "id": "m",
            "input": 0.25,
            "output": "1.5",
            "note": "ignored",
        }) == ModelPrice(
            0.25,
            1.5,
        )

    @pytest.mark.parametrize(
        "entry",
        [
            {},
            {"input": 1},
            {"output": 1},
            {"input": "cheap", "output": 1},
            {"input": None, "output": 1},
        ],
    )
    def test_an_entry_without_two_numbers_is_refused(self, entry):
        with pytest.raises(InvalidValue, match="a price needs"):
            ModelPrice.from_entry(entry)

    def test_a_list_is_read_from_a_file_and_a_model_with_no_price_has_none(self):
        prices = PriceList.from_dict({"models": [
            {"id": "a", "input": 1, "output": 2},
            {"id": "b", "input": 3, "output": 4},
        ]})
        assert prices.price_of("a") == ModelPrice(1, 2) and prices.price_of("nope") is None
        assert "a" in prices and "nope" not in prices and len(prices) == 2

    def test_an_entry_without_an_id_is_refused(self):
        with pytest.raises(InvalidValue, match="needs an id"):
            PriceList.from_dict({"models": [{"input": 1, "output": 2}]})

    def test_a_file_with_no_models_is_an_empty_list(self):
        assert len(PriceList.from_dict({})) == 0

    def test_two_lists_merge_and_the_other_one_wins_for_a_model_in_both(self):
        merged = PriceList({"a": ModelPrice(
            1,
            1,
        )}).merged_with(PriceList({
            "a": ModelPrice(2, 2),
            "b": ModelPrice(3, 3),
        }))
        assert merged.price_of("a") == ModelPrice(2, 2) and merged.price_of("b") == ModelPrice(3, 3)

    def test_it_keeps_its_own_copy(self):
        source = {"a": ModelPrice(1, 1)}
        prices = PriceList(source)
        source["b"] = ModelPrice(2, 2)
        assert "b" not in prices


# ---------------------------------------------------------------------------------------------------------------------
# The real files: a contract
# ---------------------------------------------------------------------------------------------------------------------
def _read(*parts):
    with open(
        os.path.join(PROJECT_ROOT, "resources", *parts),
        encoding="utf-8",
    ) as handle:
        return json.load(handle)


@pytest.fixture(scope="module")
def shipped():
    sets = {}
    for path in sorted(glob.glob(os.path.join(PROJECT_ROOT, "resources", "model_sets", "*.json"))):
        name = os.path.basename(path)[:-5]
        sets[name] = ModelSet.from_file(
            name,
            _read(
                "model_sets",
                os.path.basename(path),
            ),
        )
    return sets


@pytest.fixture(scope="module")
def prices():
    return PriceList.from_dict(_read(
        "config",
        "gemini_models.json",
    )).merged_with(PriceList.from_dict(_read(
        "config",
        "other_models.json",
    )))


class TestTheModelSetsOfTheRepository:
    def test_every_file_loads(self, shipped):
        # ported: "every file loads and is right"
        assert set(shipped) >= {
            "proven",
            "budget",
            "balanced",
            "quality",
            "budget50",
            "claude_sonnet",
            "budget50_groq",
            "google_free",
            "claude_haiku",
            "claude_mixed",
        }
        assert all(model_set.name.value == name for name, model_set in shipped.items())

    def test_the_set_the_service_runs_on_exists(self, shipped):
        assert DEFAULT_MODEL_SET in shipped and shipped[DEFAULT_MODEL_SET].default is not None

    def test_proven_is_every_step_on_the_lite_model_with_the_fallbacks_of_adr_014(self, shipped):
        proven = shipped["proven"]
        assert proven.steps == {} and proven.default.ids() == [
            LITE,
            "gemini-3.5-flash-lite",
            "gemini-3-flash-preview",
        ]
        assert proven.models_for("any_step").first.id == LITE

    def test_google_free_uses_the_two_free_tier_models(self, shipped):
        google_free = shipped["google_free"]
        used = {models.first.id for models in [google_free.default, *google_free.steps.values()]}
        gemini_models = _read(
            "config",
            "gemini_models.json",
        )["models"]
        free = set()
        for entry in gemini_models:
            if entry["free_tier"]:
                free.add(entry["id"])
        assert used == {LITE, FLASH} and used <= free
        assert all(get_selected_model(model).is_google() for model in used)
        assert google_free.steps["project_manager"].first.id == FLASH and google_free.default.first.id == LITE

    def test_claude_mixed_puts_sonnet_on_the_planner_the_writer_and_the_editor(self, shipped):
        assert shipped["claude_mixed"].to_dict() == {
            "default": ["claude-haiku-4-5"],
            "project_manager": ["claude-sonnet-5-5"],
            "draft_writer": ["claude-sonnet-5-5"],
            "editor_in_chief": ["claude-sonnet-5-5"],
        }
        assert DEFAULT_MODEL_SET != "claude_mixed"

    @pytest.mark.parametrize(
        "name",
        ["claude_sonnet", "claude_haiku", "claude_mixed", "claude_fast"],
    )
    def test_a_claude_set_has_no_fallback_so_customer_data_stays_with_one_provider(self, shipped, name):
        # ported; claude_fast is the one that exists besides the three of the old test
        for models in [shipped[name].default, *shipped[name].steps.values()]:
            assert len(models) == 1 and models.first.is_anthropic(), name

    def test_every_model_a_set_uses_has_a_price(self, shipped, prices):
        used = set()
        for model_set in shipped.values():
            all_models = [
                model_set.default,
                *model_set.steps.values(),
            ]
            for models in all_models:
                if models:
                    used.update(models.ids())
        assert used and not [model_id for model_id in used if model_id not in prices]


class TestThePricesOfTheRepository:
    def test_both_files_load(self, prices):
        assert len(PriceList.from_dict(_read("config", "gemini_models.json"))) == 7
        assert len(PriceList.from_dict(_read(
            "config",
            "other_models.json",
        ))) == 13 and len(prices) == 20

    def test_every_priced_model_is_a_model_of_the_catalog(self, prices):
        for model_id in prices.prices:
            assert get_selected_model(model_id).id == model_id

    def test_the_models_of_the_google_table_are_google(self):
        for entry in _read("config", "gemini_models.json")["models"]:
            assert get_selected_model(entry["id"]).is_google(), entry["id"]

    def test_the_price_of_a_known_model_is_the_one_of_the_file(self, prices):
        assert prices.price_of(LITE) == ModelPrice(0.25, 1.5)


class TestModelChoice:
    """A flow or a step names its models as a list of ids or as the name of a model set (T-09.6)."""

    def test_a_list_is_a_fallback_list_and_a_text_is_the_name_of_a_set(self):
        assert ModelChoice.from_value([LITE, FLASH]).models.ids() == [LITE, FLASH]
        choice = ModelChoice.from_value("claude_haiku")
        assert choice.models is None and choice.set_name.value == "claude_haiku"

    def test_it_is_written_back_as_it_was_read(self):
        for choice_value in ([LITE, FLASH], "claude_haiku"):
            assert ModelChoice.from_value(choice_value).to_value() == choice_value

    @pytest.mark.parametrize("choice_value", [None, 3, {"default": [LITE]}, True])
    def test_anything_else_is_refused(self, choice_value):
        with pytest.raises(
            InvalidValue,
            match="must be a list of model ids or the name of a model set",
        ):
            ModelChoice.from_value(choice_value)

    def test_it_is_one_of_the_two_never_both_or_none(self):
        with pytest.raises(InvalidValue):
            ModelChoice(None, None)
        with pytest.raises(InvalidValue):
            ModelChoice(
                FallbackList.of([LITE]),
                ModelSetName("claude_haiku"),
            )
