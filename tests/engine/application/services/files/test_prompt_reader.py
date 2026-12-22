"""T-10.9: the prompt texts read at start (`step_prompts` and `_prompt_overrides` of the old assembly)."""
from engine.application.services.files.prompt_reader import PromptReader
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.step.step import Step
from tests.support.assembly import ROOT, real_items, real_prompts
from tests.support.fakes import FakeConfigSource, RepositoryConfigSource
from tests.support.flat_resources import RESOURCES_VIEW


def _steps():
    return {name: Step.from_dict(
        declaration,
        name,
    ) for name, declaration in real_items()["step_defs"].items()}


def _profiles(**more):
    items = real_items()["profiles"]
    items.update(more)
    return {name: Profile.from_dict(declaration, name) for name, declaration in items.items()}


def test_every_step_that_calls_a_model_gets_its_prompt_text_and_a_code_step_gets_none():
    prompts, report = PromptReader(RepositoryConfigSource()).of_steps(_steps())
    assert not report.has_problems and len(prompts) == 12 and "action_executor" not in prompts and "tool_caller" not in prompts
    assert prompts["project_manager"].text == (RESOURCES_VIEW / "prompts" / "2_project_manager.txt").read_text(encoding="utf-8")
    assert prompts["project_manager"].source.file == "prompts/2_project_manager.txt"


def test_a_prompt_file_that_is_missing_is_a_problem_of_the_step_that_names_it_and_the_others_are_read():
    prompts = real_prompts()
    del prompts["prompts/2_project_manager.txt"]
    reader = PromptReader(FakeConfigSource({}, None, prompts))
    found, report = reader.of_steps(_steps())
    assert "project_manager" not in found and len(found) == 11
    (message,) = report.all_problems()
    assert message.startswith("prompt.file: prompts/2_project_manager.txt: the prompt cannot be read") and list(report.problems)[0].value == "step_defs/project_manager"


def test_what_a_profile_appends_is_the_text_of_its_file_and_a_profile_that_changes_nothing_has_an_empty_entry():
    found, report = PromptReader(RepositoryConfigSource()).of_profiles(_profiles())
    assert not report.has_problems and set(found) >= {
        "special",
        "dynamics",
        "dynamics_fast",
        "chat",
    }
    assert found["chat"] == {} and set(found["special"]) == {"draft_writer", "project_manager"}
    assert found["special"]["draft_writer"].append == (RESOURCES_VIEW / "prompts" / "profiles" / "tools" / "draft_writer.txt").read_text(encoding="utf-8")
    assert found["special"]["draft_writer"].replace is None


def test_a_text_written_in_the_profile_is_used_as_it_is_and_a_replacement_too():
    profile = {
        "flow": "special",
        "models": "proven",
        "token_sha256": "a" * 64,
        "overrides": {"draft_writer": {
            "prompt_replace": {"text": "REPLACED"},
            "prompt_append": {"text": "APPENDED"},
        }},
    }
    found, _ = PromptReader(RepositoryConfigSource()).of_profiles(_profiles(mine=profile))
    assert found["mine"]["draft_writer"].replace == "REPLACED" and found["mine"]["draft_writer"].append == "APPENDED"


def test_an_override_file_that_cannot_be_read_is_a_problem_of_the_profile_that_names_it():
    profile = {
        "flow": "special",
        "models": "proven",
        "token_sha256": "a" * 64,
        "overrides": {"draft_writer": {"prompt_append": {"file": "prompts/profiles/mine/draft_writer.txt"}}},
    }
    found, report = PromptReader(RepositoryConfigSource()).of_profiles(_profiles(mine=profile))
    (message,) = report.all_problems()
    assert message.startswith("overrides.draft_writer: the file 'prompts/profiles/mine/draft_writer.txt'") and list(report.problems)[0].value == "profiles/mine"
    assert "draft_writer" not in found["mine"]
