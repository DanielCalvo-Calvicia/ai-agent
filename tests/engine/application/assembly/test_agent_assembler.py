"""T-10.9: the whole agent from the files (the cases of `old/tests/test_assemble.py`): the real repository assembles with no problem, and each class of mistake is reported
against the right file and disables only what uses it."""
from composition_root.dependencies.session_runtime.known_names_dependencies import new_known_names
import pytest

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.operations.assembly.raise_on_errors import raise_on_errors
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from tests.support.assembly import assembler, broken, problems_of, real_items


def _result(change, errors=None):
    return broken(change, errors).assemble()


def _disabled(assembly_result):
    return sorted(assembly_result.configuration.disabled())


# ---- the real repository -----------------------------------------------------------------------------------------------------------------

def test_the_real_repository_assembles_with_no_problem_in_strict_mode():
    assembly_result = assembler().assemble()
    config = assembly_result.configuration
    raise_on_errors(config.report)
    assert isinstance(assembly_result, AssemblyResult) and not config.report.has_problems
    assert (
        len(config.profiles),
        len(config.flows),
        len(config.steps),
        len(config.model_sets),
    ) == (
        9,
        6,
        16,
        11,
    )
    assert assembly_result.default_usable() and assembly_result.mcp_errors == {} and "dynamics_microservice" in assembly_result.server_names


def test_every_step_that_calls_a_model_has_its_prompt_and_every_profile_its_overrides_and_its_hash():
    assembly_result = assembler().assemble()
    assert len(assembly_result.configuration.step_prompts) == 12 and set(assembly_result.configuration.step_prompts) <= set(assembly_result.configuration.steps)
    assert set(assembly_result.prompt_overrides) == set(assembly_result.configuration.profiles) and set(assembly_result.prompt_overrides["special"]) == {
        "draft_writer",
        "project_manager",
    }
    assert all(len(assembly_result.hashes.hash_of(name)) == 64 for name in assembly_result.configuration.profiles)


def test_the_flow_of_every_profile_is_found_and_every_profile_has_its_token_hash_except_default():
    config = assembler().assemble().configuration
    assert all(config.flow_of(profile) is not None for profile in config.profiles.values())
    assert [name for name, profile in config.profiles.items() if profile.token_hash is None] == ["default"]


# ---- mistakes: each disables only what uses it ------------------------------------------------------------------------------------------

def test_a_profile_with_an_unknown_key_is_disabled_and_the_others_serve():
    def change(items, prompts):
        items["profiles"]["special"].update(colour="red")
    assembly_result = _result(change)
    assert _disabled(assembly_result) == ["special"] and "colour" in assembly_result.configuration.disabled()["special"]
    assert len(assembly_result.configuration.profiles) == 8 and assembly_result.default_usable()


def test_a_non_default_profile_with_no_token_is_disabled():
    def change(items, prompts):
        items["profiles"]["chat"].pop("token_sha256")
        items["profiles"]["chat"].pop("token", None)
    assembly_result = _result(change)
    assert _disabled(assembly_result) == ["chat"]


def test_a_flow_that_names_an_unknown_step_disables_the_profiles_that_run_it():
    def change(items, prompts):
        items["flows"]["conversation"]["steps"].append("nobody_knows")
    assembly_result = _result(change)
    assert problems_of(
        assembly_result,
        "flows/conversation",
    )[0].startswith("steps[2]: unknown step 'nobody_knows'")
    assert _disabled(assembly_result) == ["chat"] and "the flow 'conversation' cannot be used" in assembly_result.configuration.disabled()["chat"]
    assert "conversation" not in assembly_result.configuration.flows


def test_a_flow_that_lists_a_step_run_once_per_action_is_refused():
    def change(items, prompts):
        items["flows"]["conversation"]["steps"].append("mcp_operator")
    assembly_result = _result(change)
    assert "runs once per action" in problems_of(assembly_result, "flows/conversation")[0]


def test_a_step_that_reads_what_nobody_writes_disables_the_profiles_that_run_it():
    def change(items, prompts):
        items["step_defs"]["draft_writer"].update(reads=["user_goal", "reply"])
    assembly_result = _result(change)
    assert any("reads 'reply' but no step before it writes it" in message for message in assembly_result.configuration.disabled().values())
    assert "chat" in _disabled(assembly_result) and "movement" not in _disabled(assembly_result)


def test_a_flow_whose_result_step_does_not_write_the_goal_is_refused_for_the_profile():
    def change(items, prompts):
        items["step_defs"]["editor_in_chief"].update(writes=["next_step"])
    assembly_result = _result(change)
    assert any("does not write user_goal" in message for message in assembly_result.configuration.disabled().values())


def test_a_step_with_a_field_that_is_not_in_the_catalog_is_not_used():
    def change(items, prompts):
        items["step_defs"]["draft_writer"].update(writes=["user_goal", "mood"])
    assembly_result = _result(change)
    assert "mood" in problems_of(
        assembly_result,
        "step_defs/draft_writer",
    )[0] and "draft_writer" not in assembly_result.configuration.steps and "chat" in _disabled(assembly_result)


def test_a_prompt_file_that_is_missing_disables_the_step_its_flows_and_its_profiles():
    def change(items, prompts):
        del prompts["prompts/2_project_manager.txt"]
    assembly_result = _result(change)
    assert problems_of(
        assembly_result,
        "step_defs/project_manager",
    )[0].startswith("prompt.file: prompts/2_project_manager.txt")
    assert {
        "special",
        "dynamics",
        "default",
    } <= set(_disabled(assembly_result)) and "project_manager" not in assembly_result.configuration.step_prompts


def test_a_schema_file_that_is_missing_disables_the_step_that_names_it():
    def change(items, prompts):
        items["step_defs"]["draft_writer"]["answer"]["pieces"][0].update(file="general/nothing.schema.json")
    assembly_result = _result(change)
    assert "does not exist in schema/response/" in problems_of(
        assembly_result,
        "step_defs/draft_writer",
    )[0]


def test_a_function_that_does_not_exist_disables_the_step():
    def change(items, prompts):
        items["step_defs"]["project_manager"]["functions"].update(input="planer_input")
    assembly_result = _result(change)
    assert "planer_input" in problems_of(
        assembly_result,
        "step_defs/project_manager",
    )[0] and "special" in _disabled(assembly_result)


def test_a_code_step_that_does_not_exist_disables_the_step():
    def change(items, prompts):
        items["step_defs"]["motion_validator"].update(function="motion_checker")
    assembly_result = _result(change)
    assert "motion_checker" in problems_of(
        assembly_result,
        "step_defs/motion_validator",
    )[0] and _disabled(assembly_result) == ["movement"]


def test_a_model_set_that_names_a_step_that_does_not_exist_is_refused_and_so_are_the_profiles_that_name_it():
    def change(items, prompts):
        items["model_sets"]["claude_mixed"].update(project_planner=["claude-sonnet-5-5"])
    assembly_result = _result(change)
    assert "unknown step 'project_planner'" in problems_of(
        assembly_result,
        "model_sets/claude_mixed",
    )[0] and _disabled(assembly_result) == [
        "dynamics",
        "special",
    ]


def test_a_model_set_that_gives_a_model_to_a_code_step_is_refused():
    def change(items, prompts):
        items["model_sets"]["proven"].update(motion_validator=["gemini-3.1-flash-lite"])
    assembly_result = _result(change)
    assert "plain code" in problems_of(assembly_result, "model_sets/proven")[0]


def test_a_profile_that_names_a_model_set_that_does_not_exist_is_disabled():
    def change(items, prompts):
        items["profiles"]["special"].update(models="missing")
    assembly_result = _result(change)
    assert "unknown model set 'missing'" in assembly_result.configuration.disabled()["special"]


def test_a_profile_that_names_an_unknown_flow_is_disabled():
    def change(items, prompts):
        items["profiles"]["special"].update(flow="specialist")
    assembly_result = _result(change)
    assert "unknown flow 'specialist'" in assembly_result.configuration.disabled()["special"]


def test_a_tool_that_does_not_exist_disables_the_profile_that_names_it():
    def change(items, prompts):
        items["profiles"]["dynamics"]["tools"].update(tools=["dynamics_microservice.run_everything"])
    assembly_result = _result(change)
    assert "has no tool 'run_everything'" in assembly_result.configuration.disabled()["dynamics"] and _disabled(assembly_result) == ["dynamics"]


def test_a_server_that_does_not_exist_disables_the_profile_that_names_it():
    def change(items, prompts):
        items["profiles"]["dynamics"]["tools"].update(servers=["nowhere"])
    assembly_result = _result(change)
    assert "unknown MCP server 'nowhere'" in assembly_result.configuration.disabled()["dynamics"]


def test_the_tool_names_are_not_checked_when_asked_not_to():
    def change(items, prompts):
        items["profiles"]["dynamics"]["tools"].update(servers=["nowhere"])
    assembly_result = broken(change).assemble(check_tools=False)
    assert "dynamics" in assembly_result.configuration.profiles


def test_a_prompt_override_that_names_a_step_the_flow_does_not_run_is_refused():
    def change(items, prompts):
        items["profiles"]["chat"].update(overrides={"project_manager": {"prompt_append": {"text": "more"}}})
    assembly_result = _result(change)
    assert "is not a step of the flow this profile runs" in assembly_result.configuration.disabled()["chat"]


def test_an_override_file_that_does_not_exist_disables_the_profile():
    def change(items, prompts):
        items["profiles"]["chat"].update(overrides={"draft_writer": {"prompt_append": {"file": "prompts/profiles/chat/none.txt"}}})
    assembly_result = _result(change)
    assert "prompts/profiles/chat/none.txt" in assembly_result.configuration.disabled()["chat"]


def test_an_input_that_is_not_a_field_disables_the_profile():
    def change(items, prompts):
        items["profiles"]["chat"]["inputs"].update(accepts=["mood"])
    assembly_result = _result(change)
    assert "inputs.accepts: 'mood' is not a field" in assembly_result.configuration.disabled()["chat"]


def test_a_file_that_cannot_be_read_or_has_a_bad_version_is_reported_and_left_out():
    def change(items, prompts):
        items["flows"]["fast"].update(schema_version=3)
    assembly_result = _result(change, {"profiles": {"oops": "profiles/oops.json: not JSON"}})
    assert problems_of(
        assembly_result,
        "profiles/oops",
    ) == ("profiles/oops.json: not JSON",) and "not supported" in problems_of(
        assembly_result,
        "flows/fast",
    )[0]
    assert "dynamics_fast" in _disabled(assembly_result) and "oops" in _disabled(assembly_result)


def test_the_catalog_of_fields_that_cannot_be_read_is_reported_and_nothing_can_be_checked_against_it():
    from engine.application.dtos.outbound.config import Loaded
    from tests.support.fakes import FakeConfigSource

    class _Source(FakeConfigSource):
        def load_state_fields(self):
            return Loaded(errors={"state_fields": "config/state_fields.json is broken"})

    from engine.application.assembly.agent_assembler import AgentAssembler
    from engine.application.services.files.config_loader import ConfigLoader
    from engine.application.services.files.file_existence_check import FileExistenceCheck
    from engine.application.services.files.prompt_reader import PromptReader
    from tests.support.assembly import real_prompts
    from tests.support.fakes import RepositoryResources
    source = _Source(
        real_items(),
        None,
        real_prompts(),
    )
    assembly_result = AgentAssembler(
        ConfigLoader(source),
        PromptReader(source),
        FileExistenceCheck(RepositoryResources()),
        new_known_names(),
    ).assemble()
    assert problems_of(
        assembly_result,
        "state_fields/state_fields",
    ) == ("config/state_fields.json is broken",) and len(assembly_result.configuration.profiles) < 9


def test_strict_mode_stops_on_the_first_problem_and_the_service_mode_serves_what_works():
    def change(items, prompts):
        items["profiles"]["special"].update(colour="red")
    assembly_result = _result(change)
    with pytest.raises(ConfigError, match="colour"):
        raise_on_errors(assembly_result.configuration.report)
    assert assembly_result.configuration.profiles and assembly_result.default_usable()


def test_a_broken_default_profile_makes_the_service_unusable_for_a_request_with_no_profile():
    def change(items, prompts):
        items["profiles"]["default"].update(colour="red")
    assembly_result = _result(change)
    assert not assembly_result.default_usable() and "default" in assembly_result.configuration.disabled() and len(assembly_result.configuration.profiles) == 8


def test_a_server_the_domain_refuses_is_left_out_and_a_profile_that_names_it_is_disabled():
    def change(items, prompts):
        items["mcp_servers"].pop("dynamics_microservice")
        items["mcp_servers"].update(dynamics_microservice={"type": "streamable_http"})
    assembly_result = _result(change)
    assert "dynamics_microservice" in assembly_result.mcp_errors and "dynamics_microservice" not in assembly_result.server_names and "dynamics" in _disabled(assembly_result)


def test_assembling_twice_gives_the_same_hashes():
    first, second = assembler().assemble(), assembler().assemble()
    assert all(first.hashes.hash_of(name) == second.hashes.hash_of(name) for name in first.configuration.profiles)
