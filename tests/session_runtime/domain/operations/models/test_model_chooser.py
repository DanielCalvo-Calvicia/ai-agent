"""T-10.5: which models answer a step (the cases of `TestResolver` of `old/tests/test_model_config.py`, one per level of the rule of PR-005 section 5)."""
import pytest

from session_runtime.domain.operations.models.model_chooser import ModelChooser
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from engine.domain.base_objects.profile.profile import Profile
from tests.application.engine.llm.helpers import CLAUDE, FAST, SLOW, THIRD

SETS = {
    "proven": ModelSet.from_file(
        "proven",
        {
            "schema_version": 1,
            "name": "proven",
            "default": [FAST, THIRD],
            "project_manager": [SLOW],
        },
    ),
    "claude": ModelSet.from_file(
        "claude",
        {"schema_version": 1, "name": "claude", "default": [CLAUDE]},
    ),
}
DEFAULT = FallbackList.of([THIRD])


def _chooser(**profile_fields):
    return ModelChooser(
        Profile.from_dict({"flow": "special", **profile_fields}, "default"),
        SETS,
    )


def _ids(models):
    return [model.id for model in models.models]


def test_a_profile_that_says_nothing_gives_the_default_of_the_step():
    assert _ids(_chooser().models_for("special", "triage_specialist", DEFAULT)) == [THIRD]


def test_a_list_of_the_profile_is_every_step_and_the_first_answers_and_the_rest_is_the_fallback():
    models = _chooser(models=[FAST, SLOW]).models_for("special", "triage_specialist", DEFAULT)
    assert _ids(models) == [
        FAST,
        SLOW,
    ] and models.first.id == FAST and [model.id for model in models.fallbacks] == [SLOW]


def test_a_model_set_gives_its_entry_for_the_step_else_its_default():
    chooser = _chooser(models="proven")
    assert _ids(chooser.models_for(
        "special",
        "project_manager",
        DEFAULT,
    )) == [SLOW] and _ids(chooser.models_for(
        "special",
        "editor_in_chief",
        DEFAULT,
    )) == [
        FAST,
        THIRD,
    ]


def test_the_more_specific_level_replaces_the_whole_list():
    chooser = _chooser(
        models="proven",
        flows={"special": {"models": [CLAUDE], "steps": {"editor_in_chief": {"models": [SLOW]}}}},
        overrides={"project_manager": {"models": [FAST]}},
    )
    assert _ids(chooser.models_for(
        "special",
        "editor_in_chief",
        DEFAULT,
    )) == [SLOW]               # flows.<flow>.steps.<step>
    assert _ids(chooser.models_for(
        "special",
        "project_manager",
        DEFAULT,
    )) == [FAST]               # overrides.<step>
    assert _ids(chooser.models_for(
        "special",
        "triage_specialist",
        DEFAULT,
    )) == [CLAUDE]           # flows.<flow>.models


def test_a_level_of_another_flow_does_not_apply():
    assert _ids(_chooser(flows={"conversation": {"models": [CLAUDE]}}).models_for(
        "special",
        "triage_specialist",
        DEFAULT,
    )) == [THIRD]


def test_the_source_says_where_the_choice_comes_from():
    chooser = _chooser(models="proven", overrides={"editor_in_chief": {"models": [SLOW]}})
    assert chooser.source_for("special", "editor_in_chief") == "overrides.editor_in_chief"
    assert chooser.source_for("special", "triage_specialist") == "models (set proven)"
    assert _chooser().source_for("special", "triage_specialist") == "step default"


def test_a_step_with_no_choice_and_no_default_is_a_mistake_of_the_configuration():
    with pytest.raises(ConfigError, match="no model is chosen"):
        _chooser().models_for("special", "triage_specialist", None)


def test_a_model_set_that_does_not_exist_is_a_config_error_that_says_where():
    with pytest.raises(ConfigError, match="unknown model set 'missing'"):
        _chooser(models="missing").models_for("special", "triage_specialist", DEFAULT)
