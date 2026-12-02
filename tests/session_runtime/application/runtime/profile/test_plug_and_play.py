"""A new profile, model set, flow or step is FILES and no code (the cases of the old `test_plug_and_play.py` and `test_step_declarations.py` that ran a new file; T-10.16): the files are added to the
real configuration through a configuration source in memory, assembled, and run with a scripted model."""
import copy

from tests.support.assembly import assembler, real_items, real_prompts, problems_of
from tests.support.fakes import FakeConfigSource
from tests.support.flow import EDITED, ok, goal
from tests.support.profile import Harness, goal_and_category

TOKEN_HASH = "ab" * 32


def _assembled(change):
    items, prompts = real_items(), real_prompts()
    change(items, prompts)
    return assembler(FakeConfigSource(items, None, prompts)).assemble()


def _new_chat(name, **changes):
    profile = copy.deepcopy(real_items()["profiles"]["chat"])
    profile.pop("tested", None)
    profile.pop("token", None)      # this copy has another hash
    profile.update({"name": name, "token_sha256": TOKEN_HASH, **changes})
    return profile


def _run(assembly_result, profile):
    harness = Harness(
        ok(**goal("draft")),
        ok(**EDITED),
        config=assembly_result.configuration,
    )
    answer = harness.run(
        profile,
        "hello",
        inputs=goal_and_category(),
    )
    return harness, answer


def test_one_new_profile_file_assembles_and_answers_with_the_models_it_names():
    def add_greeter(items, prompts):
        items["profiles"].update({"greeter": _new_chat(
            "greeter",
            models=["claude-sonnet-5-5", "claude-haiku-4-5"],
        )})

    assembly_result = _assembled(add_greeter)
    assert "greeter" in assembly_result.configuration.profiles and not assembly_result.configuration.report.has_problems
    harness, answer = _run(assembly_result, "greeter")
    assert answer.reply == "The final answer." and {request.model.id for request in harness.llm.requests} == {"claude-sonnet-5-5"}


def test_a_new_model_set_and_a_profile_that_names_it_are_two_files_and_the_set_wins_over_the_step_default():
    def change(items, prompts):
        items["model_sets"]["my_set"] = {
            "schema_version": 1,
            "name": "my_set",
            "default": ["claude-haiku-4-5"],
        }
        items["profiles"]["greeter"] = _new_chat("greeter", models="my_set")

    assembly_result = _assembled(change)
    assert not assembly_result.configuration.report.has_problems
    harness, _ = _run(assembly_result, "greeter")
    assert {request.model.id for request in harness.llm.requests} == {"claude-haiku-4-5"}          # the step default is gemini-3.6-flash


def test_a_profile_that_names_a_model_set_that_does_not_exist_is_disabled_by_its_file():
    def add_greeter(items, prompts):
        items["profiles"].update({"greeter": _new_chat(
            "greeter",
            models="no_such_set",
        )})

    assembly_result = _assembled(add_greeter)
    assert "greeter" not in assembly_result.configuration.profiles and problems_of(
        assembly_result,
        "profiles/greeter",
    ) and "chat" in assembly_result.configuration.profiles


def test_a_new_flow_file_and_a_profile_that_names_it_run_without_any_python():
    def change(items, prompts):
        items["flows"]["short"] = {
            "schema_version": 1,
            "name": "short",
            "about": "The writer alone.",
            "steps": [{"step": "draft_writer"}],
            "result_from": "draft_writer",
        }
        items["profiles"]["greeter"] = _new_chat("greeter", flow="short")

    assembly_result = _assembled(change)
    assert not assembly_result.configuration.report.has_problems
    harness = Harness(
        ok(**goal("a short answer")),
        config=assembly_result.configuration,
    )
    answer = harness.run(
        "greeter",
        "hello",
        inputs=goal_and_category(),
    )
    assert answer.reply == "a short answer" and harness.steps() == ["draft_writer"] and answer.flow == "short"


def test_one_json_file_and_a_prompt_give_a_step_that_runs_and_its_prompt_is_the_text_of_the_configuration():
    def change(items, prompts):
        step = copy.deepcopy(items["step_defs"]["draft_writer"])
        step.update({
            "name": "second_writer",
            "legacy_id": 77,
            "prompt": {"file": "prompts/77_second_writer.txt"},
        })
        items["step_defs"]["second_writer"] = step
        prompts["prompts/77_second_writer.txt"] = "You are the SECOND WRITER of a test. Write the answer."
        items["flows"]["second"] = {
            "schema_version": 1,
            "name": "second",
            "steps": [{"step": "second_writer"}],
            "result_from": "second_writer",
        }
        items["profiles"]["greeter"] = _new_chat("greeter", flow="second")

    assembly_result = _assembled(change)
    assert not assembly_result.configuration.report.has_problems and "second_writer" in assembly_result.configuration.steps
    harness = Harness(
        ok(**goal("written by the new step")),
        config=assembly_result.configuration,
    )
    answer = harness.run(
        "greeter",
        "hello",
        inputs=goal_and_category(),
    )
    request = harness.llm.requests[0]
    assert answer.reply == "written by the new step" and "SECOND WRITER of a test" in request.system_prompt.content.value
    told = request.message.content.value
    assert '"user_message": "hello"' in told and '"user_goal"' in told and '"task_category"' in told            # what the step reads, under the keys it declares


def test_a_step_that_reads_a_field_nobody_writes_disables_the_profile_that_runs_it():
    def change(items, prompts):
        step = copy.deepcopy(items["step_defs"]["draft_writer"])
        step.update({
            "name": "lonely",
            "legacy_id": 78,
            "prompt": {"file": "prompts/78_lonely.txt"},
            "reads": ["user_goal", "emotion"],
        })
        items["step_defs"]["lonely"] = step
        prompts["prompts/78_lonely.txt"] = "A lonely step."
        items["flows"]["lonely_flow"] = {
            "schema_version": 1,
            "name": "lonely_flow",
            "steps": [{"step": "lonely"}],
            "result_from": "lonely",
        }
        items["profiles"]["greeter"] = _new_chat("greeter", flow="lonely_flow")

    assembly_result = _assembled(change)
    assert "greeter" not in assembly_result.configuration.profiles and "chat" in assembly_result.configuration.profiles
