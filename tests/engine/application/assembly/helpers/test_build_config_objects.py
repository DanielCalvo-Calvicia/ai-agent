"""T-10.9: each file into its domain object; a file the domain refuses disables only what uses it (the key checks of the old `assemble.py` are the objects' own now)."""
import copy

import pytest

from engine.application.services.files.config_loader import ConfigLoader
from engine.application.assembly.helpers.build_config_objects import build_config_objects
from tests.support.assembly import real_items
from tests.support.fakes import FakeConfigSource, RepositoryConfigSource


def _add_surprise(profile):
    profile.update(surprise=1)


def _drop_token(profile):
    profile.pop("token_sha256")
    profile.pop("token", None)


def _default_return_everything(profile):
    profile.update(default_return="everything")


def _empty_steps(flow):
    flow.update(steps=[])


def _result_from_nobody(flow):
    flow.update(result_from="nobody")


def _kind_wizard(step):
    step.update(kind="wizard")


def _drop_prompt(step):
    step.pop("prompt")


def _empty_default(model_set):
    model_set.update(default=[])


def _unknown_model(model_set):
    model_set.update(project_manager=["gpt-from-the-future"])


def _build(change=None, errors=None):
    items = real_items()
    if change:
        change(items)
    return build_config_objects(ConfigLoader(FakeConfigSource(items, errors)).load())


def test_every_real_file_becomes_its_object_with_no_problem():
    objects, report = build_config_objects(ConfigLoader(RepositoryConfigSource()).load())
    assert (
        len(objects.profiles),
        len(objects.flows),
        len(objects.steps),
        len(objects.model_sets),
    ) == (
        9,
        6,
        16,
        11,
    ) and not report.has_problems


def test_each_object_is_kept_under_the_name_of_its_file():
    objects, _ = build_config_objects(ConfigLoader(RepositoryConfigSource()).load())
    assert all(profile.name.value == name for name, profile in objects.profiles.items()) and "motion_planner" in objects.steps and "special" in objects.flows


@pytest.mark.parametrize(
    "kind, name, change, expected",
    [
        ("profiles", "special", _add_surprise, "surprise"),
        ("profiles", "chat", _drop_token, "token"),
        ("profiles", "movement", _default_return_everything, "DefaultReturn"),
        ("flows", "fast", _empty_steps, "steps"),
        ("flows", "special", _result_from_nobody, "result_from"),
        ("step_defs", "draft_writer", _kind_wizard, "StepKind"),
        ("step_defs", "triage_specialist", _drop_prompt, "prompt"),
        ("model_sets", "proven", _empty_default, "model"),
        (
            "model_sets",
            "claude_mixed",
            _unknown_model,
            "catalog",
        ),
    ],
)
def test_a_file_the_domain_refuses_goes_to_the_report_under_its_name_and_the_others_are_built(kind, name, change, expected):
    def change_declaration(items):
        change(items[kind][name])
    objects, report = _build(change_declaration)
    from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
    messages = report.problems_of(ProblemKey.of(f"{kind}/{name}"))
    assert len(messages) == 1 and messages[0].startswith(f"{kind}/{name}.json: ") and expected in messages[0], messages
    built = getattr(objects, "steps" if kind == "step_defs" else kind)
    assert name not in built and len(built) == len(real_items()[kind]) - 1


def test_a_profile_whose_name_inside_disagrees_with_its_file_is_refused():
    def rename_inside(items):
        items["profiles"]["chat"].update(name="other")
    objects, report = _build(rename_inside)
    assert "chat" not in objects.profiles and report.has_problems


def test_the_problems_of_the_loader_are_in_the_report_too():
    objects, report = _build(errors={"flows": {"broken": "flows/broken.json: not JSON"}})
    assert report.all_problems() == ["flows/broken.json: not JSON"]


def test_the_catalog_of_fields_has_its_own_kind_of_problem():
    from engine.application.dtos.outbound.config import Loaded

    class _Source(FakeConfigSource):
        def load_state_fields(self):
            return Loaded(errors={"state_fields": "config/state_fields.json is broken"})

    objects, report = build_config_objects(ConfigLoader(_Source(real_items())).load())
    assert report.all_problems() == ["config/state_fields.json is broken"]


def test_the_message_never_holds_the_whole_file():
    def long_token(items):
        items["profiles"]["special"].update(token_sha256="not-a-hash-" + "x" * 3000)
    objects, report = _build(long_token)
    assert all(len(message) < 600 for message in report.all_problems())
