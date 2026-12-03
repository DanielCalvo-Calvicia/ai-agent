"""T-09.12: every rule that the new domain applies and the old code did not, one test each, in the order of the tasks that added them (T-09.3 to T-09.9).

The objects have their own tests with more cases; this file is the LIST: it says in one place what the domain refuses that the old service accepted (or what it
accepted, a wrong flow, and said nothing about), so the `application/` redesign knows which model answers and which files can now be rejected. What the service does
with a rejected answer (fail the call, clamp the value, retry) is not decided here: it is the open point of the epic (T-10).
"""
import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.sha256_hex import Sha256Hex
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.flow import Flow
from engine.domain.base_objects.flow.value_objects.step_ref import StepRef
from engine.domain.base_objects.llm._shared.value_objects.tokens_usage import TokensUsage
from engine.domain.base_objects.llm._shared.intent.value_objects.confidence import Confidence
from engine.domain.base_objects.llm._shared.intent.value_objects.primary_intent import PrimaryIntent
from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.domain.base_objects.llm.request.max_tokens.max_tokens import MaxTokens
from engine.domain.base_objects.llm.request.response_format.value_objects.json_schema import JsonSchema
from engine.domain.base_objects.llm.request.temperature.temperature import Temperature
from engine.domain.base_objects.llm.request.tool.value_objects.read_only import ReadOnly
from engine.domain.base_objects.llm.request.tool.value_objects.tool_name import ToolName
from engine.domain.base_objects.llm.request.tool.value_objects.tool_parameters import ToolParameters
from engine.domain.base_objects.llm.request.top_p.top_p import TopP
from session_runtime.domain.base_objects.default_response.action.action import Action
from session_runtime.domain.base_objects.default_response.action.value_objects.action_type import ActionType
from session_runtime.domain.base_objects.default_response.action.value_objects.dependencies import Dependencies
from session_runtime.domain.base_objects.default_response.constraints.constraints import Constraints
from session_runtime.domain.base_objects.default_response.mcp_routing.value_objects.required_servers import RequiredServers
from session_runtime.domain.base_objects.default_response.missing_information.value_objects.blocking import Blocking
from session_runtime.domain.base_objects.default_response.next_step.value_objects.requested_user_input import RequestedUserInput
from session_runtime.domain.base_objects.default_response.user_goal.value_objects.summary import Summary
from engine.domain.base_objects.mcp.mcp import McpServer
from engine.domain.base_objects.mcp.value_objects.job_settings import JobSettings
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.model_set.value_objects.fallback_list import FallbackList
from session_runtime.domain.base_objects.session_objects.movement.value_objects.gesture import Gesture
from session_runtime.domain.base_objects.session_objects.movement.movement import Movement
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import MovementLimits
from engine.domain.base_objects.settings.value_objects.speech_rate import SpeechRate
from engine.domain.base_objects.profile import Profile
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from engine.domain.base_objects.profile.value_objects.profile_settings import ProfileSettings
from engine.domain.base_objects.profile.value_objects.tested_on import TestedOn
from engine.domain.base_objects.prompt.prompt import Prompt
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.base_objects.prompt.value_objects.prompt_ref import PromptRef
from engine.domain.base_objects.prompt.value_objects.schema_ref import SchemaRef
from session_runtime.domain.base_objects.session_objects.session.value_objects.history_entry import HistoryEntry
from engine.domain.base_objects.settings.value_objects.history_limit import HistoryLimit
from session_runtime.domain.base_objects.session_objects.session.value_objects.session_id import SessionId
from engine.domain.base_objects.step import Step
from session_runtime.domain.base_objects.session_objects.user.value_objects.email import Email
from session_runtime.domain.base_objects.session_objects.user.value_objects.username import Username
from engine.domain.operations.assembly.check_step_names import check_step_names
from engine.domain.operations.metrics.total_by import total_by
from engine.domain.base_objects.model_set import ModelSet
from session_runtime.domain.operations.models.resolve_models import resolve_models
from engine.domain.base_objects._shared.errors.config_error import ConfigError

LITE = "gemini-3.1-flash-lite"
TOKEN = "ab" * 32


def refused(make, *args, **kwargs):
    with pytest.raises(InvalidValue):
        make(*args, **kwargs)


# ---------------------------------------------------------------------------------------------------------------------
# T-09.3: foundation layers
# ---------------------------------------------------------------------------------------------------------------------
class TestT0903:
    def test_01_a_primary_intent_is_one_of_the_six_of_the_schema(self):
        refused(
            PrimaryIntent.of,
            "x",
        )                       # the old Intent took any non-empty text

    def test_02_a_username_is_not_blank(self):
        refused(Username, "  ")

    def test_03_an_email_is_one_at_sign_with_something_on_each_side_and_no_blanks(self):
        for bad in ("nobody", "a@@b.com", "@b.com", "a@", "a b@c.com", " a@b.com"):
            refused(Email, bad)

    def test_04_tokens_are_whole_numbers_of_zero_or_more_and_a_cost_is_not_negative(self):
        refused(TokensUsage, -1, 0, 0)
        refused(TokensUsage, 1.5, 0, 0)
        refused(CostUsd, -0.01)
        refused(
            CostUsd,
            float("inf"),
        )

    def test_05_a_speech_rate_and_the_movement_limits_are_above_zero(self):
        refused(SpeechRate, 0)
        refused(MovementLimits, max_movements=0)
        refused(MovementLimits, max_total_rotation=-1)

    def test_06_the_pause_before_a_movement_of_a_gesture_is_not_negative(self):
        refused(
            Gesture,
            (Movement("left", 10, "forward", -0.5),),
        )

    def test_07_a_prompt_reference_override_prompt_and_schema_reference_are_not_blank(self):
        refused(PromptRef, text="  ")
        refused(PromptOverride, append=" ")
        refused(Prompt, " ")
        refused(SchemaRef, " ", "key")

    def test_08_a_confidence_and_a_token_count_do_not_take_a_bool(self):
        refused(Confidence, True)
        refused(TokensUsage, True, 0, 0)


# ---------------------------------------------------------------------------------------------------------------------
# T-09.4: llm/request and llm/response
# ---------------------------------------------------------------------------------------------------------------------
class TestT0904:
    def test_01_an_action_type_is_one_of_the_seven_of_the_schema(self):
        refused(ActionType.of, "cognitive_task")

    def test_02_constraints_follow_the_schema(self):
        refused(
            Constraints.of,
            "plain_text",
            "en",
            "informal",
            "short",
        )        # the old code took `informal`, refused `technical`, took any length
        refused(Constraints.of, "plain_text", "en", "formal", "huge")
        refused(Constraints.of, "plain_text", "", "formal", "short")
        assert Constraints.of(
            "plain_text",
            "any language at all",
            "technical",
            "long",
        ).tone.value == "technical"

    def test_03_a_text_that_is_only_blanks_is_refused_where_the_old_code_let_it_through(self):
        refused(Summary, "   ")
        refused(Action.of, "  ", "description")
        refused(Action.of, "1", "  ")

    def test_04_a_true_or_false_must_be_a_real_bool(self):
        refused(Blocking, "yes")
        refused(Blocking, 1)

    def test_05_the_items_of_the_lists_are_non_blank_texts(self):
        refused(Dependencies, ("1", " "))
        refused(RequestedUserInput, ("",))
        refused(RequiredServers, ("a", ""))
        refused(
            Action.of,
            "1",
            "d",
            dependencies="abc",
        )                  # a text is not split into letters

    def test_06_max_tokens_is_one_or_more_and_temperature_and_top_p_refuse_what_is_not_a_number(self):
        refused(MaxTokens, 0)
        for bad in (float("nan"), float("inf"), True, "0.5"):
            refused(Temperature, bad)
            refused(TopP, bad)

    def test_07_a_tool_has_a_name_and_its_parameters_are_an_object(self):
        refused(ToolName, " ")
        refused(ToolParameters, "x")
        refused(JsonSchema, ["a"])
        refused(ReadOnly, "yes")

    def test_08_an_action_has_at_most_ten_subactions(self):
        parent = Action.of("1", "d")
        ten = {f"1.{position}": Action.of(f"1.{position}", "d") for position in range(10)}
        assert len(Action(
            id=parent.id,
            description=parent.description,
            subactions=ten,
        ).subactions) == 10
        refused(
            Action,
            id=parent.id,
            description=parent.description,
            subactions={**ten, "1.10": Action.of("1.10", "d")},
        )


# ---------------------------------------------------------------------------------------------------------------------
# T-09.5: model_set and mcp
# ---------------------------------------------------------------------------------------------------------------------
class TestT0905:
    def test_01_a_fallback_list_does_not_name_a_model_twice(self):
        refused(FallbackList.of, [LITE, LITE])

    def test_02_a_server_has_only_known_keys_and_a_network_server_needs_its_address(self):
        refused(
            McpServer.from_dict,
            "s",
            {"type": "streamable_http", "url": "http://x", "allowed_tool": ["a"]},
        )      # a typo used to do nothing
        refused(McpServer.from_dict, "s", {"type": "streamable_http"})
        refused(McpServer.from_dict, "s", {"type": "stdio"})
        refused(
            McpServer.from_dict,
            "s",
            {"type": "streamable_http", "url": "http://x", "allowed_tools": "customer_orders"},
        )

    def test_03_a_price_list_entry_needs_an_id_and_two_numbers_of_zero_or_more(self):
        refused(PriceList.from_dict, {"models": [{"id": "m", "input": "1"}]})
        refused(PriceList.from_dict, {"models": [{"id": "m", "input": -1, "output": 1}]})
        refused(PriceList.from_dict, {"models": [{"input": 1, "output": 1}]})

    def test_04_the_parts_of_a_tool_limit_are_lists_of_non_blank_names(self):
        refused(ToolLimit.of, {"servers": "dynamics"})
        refused(ToolLimit.of, {"tools": ["a", " "]})
        refused(ToolScope, ({"servers": ["a"]},))

    def test_05_the_types_of_the_job_settings_are_checked_even_when_the_server_has_no_jobs(self):
        refused(JobSettings, protocol="none", read_tool=3)
        refused(JobSettings, protocol="none", recall_tools="read")


# ---------------------------------------------------------------------------------------------------------------------
# T-09.6: step and flow
# ---------------------------------------------------------------------------------------------------------------------
LLM_STEP = {
    "name": "writer",
    "kind": "llm",
    "legacy_id": 99,
    "group": "common",
    "prompt": {"file": "prompts/x.txt"},
    "default_models": [LITE],
    "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
    "format_name": "f",
    "answer": {
        "required": ["user_goal"],
        "pieces": [{
            "name": "user_goal",
            "file": "general/user_goal/user_goal.schema.json",
            "key": "user_goal",
        }],
    },
    "reads": ["message"],
    "writes": ["user_goal"],
}


class TestT0906:
    def test_01_a_flow_with_a_step_that_can_ask_needs_both_hooks(self):
        refused(
            Flow.from_dict,
            {
                "name": "f",
                "steps": [{"step": "a", "pause_if": "needs_user_input"}],
                "result_from": "a",
            },
        )

    def test_02_a_flow_does_not_list_a_step_twice_and_has_a_result_that_is_one_of_its_steps(self):
        refused(Flow.from_dict, {"name": "f", "steps": ["a", "a"], "result_from": "a"})
        refused(Flow.from_dict, {"name": "f", "steps": ["a"], "result_from": "b"})
        refused(Flow.from_dict, {"name": "f", "steps": [], "result_from": "a"})

    def test_03_a_code_step_has_no_model_and_no_prompt_and_an_llm_step_has_both(self):
        refused(
            Step.from_dict,
            {
                "name": "c",
                "kind": "code",
                "legacy_id": 1,
                "group": "fast",
                "function": "f",
                "reads": [],
                "writes": [],
                "prompt": {"file": "prompts/x.txt"},
            },
        )
        refused(
            Step.from_dict,
            {
                "name": "c",
                "kind": "code",
                "legacy_id": 1,
                "group": "fast",
                "reads": [],
                "writes": [],
            },
        )
        step_without_prompt = {}
        for key, field_value in LLM_STEP.items():
            if key != "prompt":
                step_without_prompt[key] = field_value
        refused(
            Step.from_dict,
            step_without_prompt,
        )

    def test_04_an_unknown_key_is_refused_in_a_flow_a_step_and_a_step_reference(self):
        refused(Flow.from_dict, {"name": "f", "steps": ["a"], "result_from": "a", "surprise": 1})
        refused(Step.from_dict, {**LLM_STEP, "surprise": 1})
        refused(StepRef.from_entry, {"step": "a", "pause_it": "needs_user_input"})

    def test_05_a_step_does_not_read_a_key_or_write_a_field_twice_and_an_answer_does_not_list_a_piece_twice(self):
        refused(Step.from_dict, {**LLM_STEP, "reads": ["message", "message"]})
        refused(Step.from_dict, {**LLM_STEP, "writes": ["user_goal", "user_goal"]})
        piece = LLM_STEP["answer"]["pieces"][0]
        refused(
            Step.from_dict,
            {**LLM_STEP, "answer": {"required": ["user_goal"], "pieces": [piece, piece]}},
        )

    def test_06_a_legacy_id_is_a_whole_number_of_one_or_more_and_models_are_a_list_or_a_set_name(self):
        refused(Step.from_dict, {**LLM_STEP, "legacy_id": 0})
        refused(Step.from_dict, {**LLM_STEP, "legacy_id": True})
        refused(
            Flow.from_dict,
            {"name": "f", "steps": ["a"], "result_from": "a", "models": {"default": [LITE]}},
        )


# ---------------------------------------------------------------------------------------------------------------------
# T-09.7: profile and agent_configuration
# ---------------------------------------------------------------------------------------------------------------------
class TestT0907:
    def test_01_a_profile_name_is_lower_case_letters_digits_underscore_and_hyphen(self):
        refused(ProfileName, "Special")
        refused(ProfileName, "-hidden")
        refused(ProfileName, "special_v1.0")
        refused(ProfileName, "chat\n")
        refused(
            Profile.from_dict,
            {"name": "other", "flow": "special", "token_sha256": TOKEN},
            "mine",
        )          # the file and the name inside must agree

    def test_02_the_tools_of_a_level_are_an_object_with_only_servers_and_tools(self):
        refused(ToolLimit.from_value, "dynamics")
        refused(ToolLimit.from_value, ["a"])
        refused(
            Flow.from_dict,
            {"name": "f", "steps": ["a"], "result_from": "a", "tools": "dynamics"},
        )       # T-09.6 read these as "no limit"
        refused(Step.from_dict, {**LLM_STEP, "tools": ["a"]})
        refused(StepRef.from_entry, {"step": "a", "tools": "s"})

    def test_03_inputs_settings_overrides_and_flow_changes_have_known_keys_only(self):
        base = {"name": "mine", "flow": "special", "token_sha256": TOKEN}
        refused(Profile.from_dict, {**base, "inputs": {"require": ["reply"]}}, "mine")
        refused(Profile.from_dict, {**base, "inputs": {"requires": ["a", "a"]}}, "mine")
        refused(Profile.from_dict, {**base, "settings": {"history": 3}}, "mine")
        refused(Profile.from_dict, {**base, "overrides": {"w": {"surprise": 1}}}, "mine")
        refused(
            Profile.from_dict,
            {**base, "flows": {"special": {"steps": {"w": {"tools": {}}}}}},
            "mine",
        )

    def test_04_tested_is_a_real_day_and_a_token_hash_is_exactly_64_lower_case_hex_characters(self):
        refused(TestedOn, "2025-02-29")
        refused(TestedOn, "2026-11-17\n")
        refused(Sha256Hex, TOKEN + "\n")
        refused(
            Profile.from_dict,
            {"name": "mine", "flow": "special", "token_sha256": "short"},
            "mine",
        )
        refused(
            Profile.from_dict,
            {"name": "mine", "flow": "special"},
            "mine",
        )                                     # only `default` has no token

    def test_05_settings_are_whole_numbers_of_zero_or_more(self):
        refused(ProfileSettings, history_turns=-1)
        refused(ProfileSettings, max_mcp_calls_per_message=True)


# ---------------------------------------------------------------------------------------------------------------------
# T-09.8: session
# ---------------------------------------------------------------------------------------------------------------------
class TestT0908:
    def test_01_a_history_entry_has_a_message_that_is_not_blank_and_a_reply_that_is_a_text(self):
        refused(HistoryEntry, "  ", "reply")
        refused(HistoryEntry, "message", None)

    def test_02_a_history_limit_is_a_whole_number_of_zero_or_more(self):
        refused(HistoryLimit, -1)
        refused(HistoryLimit, 2.5)

    def test_03_a_session_id_and_a_pause_need_their_parts(self):
        refused(SessionId, " ")

    def test_04_a_session_name_is_trimmed_and_a_blank_one_is_no_name(self):
        from session_runtime.domain.base_objects.session_objects.session.value_objects.session_name import SessionName
        assert SessionName.of("  Chat 1 ").value == "Chat 1" and SessionName.of("   ") is None


# ---------------------------------------------------------------------------------------------------------------------
# T-09.9: operations
# ---------------------------------------------------------------------------------------------------------------------
class TestT0909:
    def test_01_a_flow_cannot_list_a_step_that_runs_once_per_action(self):
        worker = Step.from_dict({
            "name": "worker",
            "kind": "llm_per_action",
            "legacy_id": 98,
            "group": "special",
            "prompt": {"file": "prompts/x.txt"},
            "default_models": [LITE],
            "intent": {"primary": "information_request", "secondary": [], "confidence": 0.9},
            "format_name": "f",
            "for_each": "actions",
            "answer": {"schema_file": "general/actions/actions.schema.json"},
            "reads": ["actions"],
            "writes": ["actions"],
        })
        report = check_step_names(
            {"worker": worker},
            {"main": Flow.from_dict({
                "name": "main",
                "steps": ["worker"],
                "result_from": "worker",
            })},
            {},
            ["actions"],
        )
        assert any("runs once per action" in message for message in report.all_problems())

    def test_02_a_flow_change_of_a_profile_names_a_flow_that_exists(self):
        from engine.domain.operations.assembly.check_profile_references import check_profile_references
        flow = Flow.from_dict({"name": "main", "steps": ["writer"], "result_from": "writer"})
        profile = Profile.from_dict(
            {
                "name": "mine",
                "flow": "main",
                "token_sha256": TOKEN,
                "flows": {"ghost": {"models": [LITE]}},
            },
            "mine",
        )
        report = check_profile_references(
            {"mine": profile},
            {"main": flow},
            {"writer": Step.from_dict(LLM_STEP)},
            {},
            {"message": {"always": True}, "user_goal": {}},
        )
        assert any(message.startswith("flows.ghost: unknown flow") for message in report.problems_of(ProblemKey.of("profiles/mine")))

    def test_03_a_model_set_cannot_name_a_code_step(self):
        code = Step.from_dict({
            "name": "caller",
            "kind": "code",
            "legacy_id": 97,
            "group": "fast",
            "function": "f",
            "reads": [],
            "writes": [],
        })
        report = check_step_names(
            {"caller": code},
            {},
            {"s": ModelSet.from_dict({"default": [LITE], "caller": [LITE]}, "s")},
            [],
        )
        assert any("has no model: it is plain code" in message for message in report.all_problems())

    def test_04_a_model_set_that_does_not_exist_is_a_config_error_that_says_where(self):
        profile = Profile.from_dict(
            {"name": "mine", "flow": "main", "token_sha256": TOKEN, "models": "ghost"},
            "mine",
        )
        with pytest.raises(ConfigError, match="models: unknown model set 'ghost'"):
            resolve_models(profile, "main", "writer", {})

    def test_05_the_totals_refuse_a_key_they_do_not_know(self):
        refused(total_by, [], "tokens")
