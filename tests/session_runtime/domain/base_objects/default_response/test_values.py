"""T-09.4: the value objects of the response (base_objects/llm/response/*/value_objects) and the three bases they share
(`_shared`: ValueEnum, NonBlankText, Flag, TextList). The enums are compared with the real schema: they are its values, no more and no fewer."""
import dataclasses
import json

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum
from engine.domain.base_objects.llm._shared.intent.value_objects.primary_intent import PrimaryIntent
from session_runtime.domain.base_objects.default_response.action.value_objects.action_description import ActionDescription
from session_runtime.domain.base_objects.default_response.action.value_objects.action_error import ActionError
from session_runtime.domain.base_objects.default_response.action.value_objects.action_id import ActionId
from session_runtime.domain.base_objects.default_response.action.value_objects.action_output import ActionOutput
from session_runtime.domain.base_objects.default_response.action.value_objects.action_type import MCP_ACTION_TYPE, ActionType
from session_runtime.domain.base_objects.default_response.action.value_objects.dependencies import Dependencies
from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_server_id import McpServerId
from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_tool_name import McpToolName
from session_runtime.domain.base_objects.default_response.action.value_objects.required_inputs import RequiredInputs
from session_runtime.domain.base_objects.default_response.constraints.value_objects.language import Language
from session_runtime.domain.base_objects.default_response.constraints.value_objects.length import Length
from session_runtime.domain.base_objects.default_response.constraints.value_objects.output_format import OutputFormat
from session_runtime.domain.base_objects.default_response.constraints.value_objects.tone import Tone
from session_runtime.domain.base_objects.default_response.mcp_routing.value_objects.required_servers import RequiredServers
from session_runtime.domain.base_objects.default_response.missing_information.value_objects.blocking import Blocking
from session_runtime.domain.base_objects.default_response.missing_information.value_objects.missing_field import MissingField
from session_runtime.domain.base_objects.default_response.missing_information.value_objects.why_needed import WhyNeeded
from session_runtime.domain.base_objects.default_response.next_step.value_objects.blocking_reason import BlockingReason
from session_runtime.domain.base_objects.default_response.next_step.value_objects.next_step_status import NextStepStatus
from session_runtime.domain.base_objects.default_response.next_step.value_objects.ready_to_execute import ReadyToExecute
from session_runtime.domain.base_objects.default_response.next_step.value_objects.recommended_action import RecommendedAction
from session_runtime.domain.base_objects.default_response.next_step.value_objects.requested_user_input import RequestedUserInput
from session_runtime.domain.base_objects.default_response.next_step.value_objects.retry_action_id import RetryActionId
from session_runtime.domain.base_objects.default_response.safety_and_validation.value_objects.requires_confirmation import RequiresConfirmation
from session_runtime.domain.base_objects.default_response.safety_and_validation.value_objects.sensitive import Sensitive
from session_runtime.domain.base_objects.default_response.task_category.value_objects.task_complexity import TaskComplexity
from session_runtime.domain.base_objects.default_response.task_category.value_objects.task_domain import TaskDomain
from session_runtime.domain.base_objects.default_response.task_category.value_objects.task_type import TaskType
from session_runtime.domain.base_objects.default_response.user_goal.value_objects.expected_outcome import ExpectedOutcome
from session_runtime.domain.base_objects.default_response.user_goal.value_objects.summary import Summary
from tests.architecture.domain_guard.layout_rules import SCHEMA_FILE

# the enum of each schema property, and where the schema has it
ENUMS = [
    (PrimaryIntent, ("properties", "intent", "properties", "primary")),
    (TaskDomain, ("properties", "task_category", "properties", "domain")),
    (TaskType, ("properties", "task_category", "properties", "type")),
    (TaskComplexity, ("properties", "task_category", "properties", "complexity")),
    (ActionType, ("$defs", "action", "properties", "action_type")),
    (OutputFormat, ("properties", "constraints", "properties", "format")),
    (Tone, ("properties", "constraints", "properties", "tone")),
    (Length, ("properties", "constraints", "properties", "length")),
    (NextStepStatus, ("properties", "next_step", "properties", "status")),
]
NON_BLANK_TEXTS = [
    Summary,
    ExpectedOutcome,
    ActionId,
    ActionDescription,
    ActionOutput,
    ActionError,
    McpServerId,
    McpToolName,
    MissingField,
    WhyNeeded,
    Language,
    RecommendedAction,
    BlockingReason,
    RetryActionId,
]
FLAGS = [Sensitive, RequiresConfirmation, Blocking, ReadyToExecute]


@pytest.fixture(scope="module")
def schema():
    with open(SCHEMA_FILE, encoding="utf-8") as handle:
        return json.load(handle)


def _at(schema, path):
    node = schema
    for key in path:
        node = node[key]
    return node


class TestEnumsAreTheValuesOfTheSchema:
    @pytest.mark.parametrize("enum, path", ENUMS, ids=[enum.__name__ for enum, _ in ENUMS])
    def test_the_members_are_exactly_the_enum_of_the_schema(self, schema, enum, path):
        assert [member.value for member in enum] == _at(schema, path)["enum"]

    @pytest.mark.parametrize("enum, path", ENUMS, ids=[enum.__name__ for enum, _ in ENUMS])
    def test_each_value_is_made_into_its_member_and_compares_with_its_text(self, enum, path):
        for member in enum:
            assert enum.of(member.value) is member and member == member.value

    @pytest.mark.parametrize("enum, path", ENUMS, ids=[enum.__name__ for enum, _ in ENUMS])
    @pytest.mark.parametrize("refused_value_text", ["", "nonsense", None, 3, ["a"]])
    def test_anything_else_is_refused_and_names_the_valid_values(self, enum, path, refused_value_text):
        with pytest.raises(InvalidValue) as error:
            enum.of(refused_value_text)
        assert enum.__name__ in str(error.value) and all(member.value in str(error.value) for member in enum)

    def test_they_all_share_one_base(self):
        assert all(issubclass(enum, ValueEnum) for enum, _ in ENUMS)

    def test_the_domain_communication_has_the_right_spelling(self):
        assert TaskDomain.COMMUNICATION.value == "communication" and not hasattr(
            TaskDomain,
            "COMUNICATION",
        )

    def test_the_text_of_the_tool_call_type_has_one_copy(self):
        assert MCP_ACTION_TYPE == "mcp_tool_call" == ActionType.MCP_TOOL_CALL.value

    def test_the_tone_is_the_schemas_not_the_old_codes(self):
        assert {tone.value for tone in Tone} == {"formal", "neutral", "casual", "technical"}


class TestNonBlankTexts:
    @pytest.mark.parametrize("cls", NON_BLANK_TEXTS, ids=[cls.__name__ for cls in NON_BLANK_TEXTS])
    def test_a_text_is_kept_as_it_was_given(self, cls):
        assert cls("some text").value == "some text"

    @pytest.mark.parametrize("cls", NON_BLANK_TEXTS, ids=[cls.__name__ for cls in NON_BLANK_TEXTS])
    @pytest.mark.parametrize("blank_text", ["", "   ", "\n", None, 3, ["x"]])
    def test_a_blank_or_not_text_is_refused_and_the_message_names_the_value(self, cls, blank_text):
        with pytest.raises(InvalidValue, match=f"{cls.label} cannot be empty"):
            cls(blank_text)

    @pytest.mark.parametrize("cls", NON_BLANK_TEXTS, ids=[cls.__name__ for cls in NON_BLANK_TEXTS])
    def test_it_is_immutable_hashable_and_compares_by_value(self, cls):
        assert cls("a") == cls("a") and hash(cls("a")) == hash(cls("a")) and cls("a") != cls("b")
        with pytest.raises(dataclasses.FrozenInstanceError):
            cls("a").value = "b"

    def test_two_different_values_with_the_same_text_are_not_equal(self):
        assert Summary("a") != ExpectedOutcome("a") and ActionId("a") != RetryActionId("a")

    def test_the_repr_names_the_class(self):
        assert repr(Summary("a")).startswith("Summary(")

    def test_every_label_is_its_own(self):
        assert len({cls.label for cls in NON_BLANK_TEXTS}) == len(NON_BLANK_TEXTS)


class TestFlags:
    @pytest.mark.parametrize("cls", FLAGS, ids=[cls.__name__ for cls in FLAGS])
    @pytest.mark.parametrize("flag_value", [True, False])
    def test_a_bool_is_accepted(self, cls, flag_value):
        assert cls(flag_value).value is flag_value

    @pytest.mark.parametrize("cls", FLAGS, ids=[cls.__name__ for cls in FLAGS])
    @pytest.mark.parametrize("not_a_flag", ["true", "yes", 1, 0, None, []])
    def test_anything_that_is_not_a_bool_is_refused(self, cls, not_a_flag):
        with pytest.raises(InvalidValue, match=f"{cls.label} must be true or false"):
            cls(not_a_flag)

    def test_it_is_immutable_and_compares_by_value(self):
        assert Sensitive(True) == Sensitive(True) and Sensitive(True) != Sensitive(False) and Sensitive(True) != Blocking(True)
        with pytest.raises(dataclasses.FrozenInstanceError):
            Sensitive(True).value = False


class TestTextLists:
    def test_dependencies_may_be_empty_and_a_list_becomes_a_tuple(self):
        assert Dependencies().values == () and Dependencies(["a", "b"]).values == ("a", "b")

    def test_a_repeated_dependency_is_kept_when_the_list_is_made(self):
        assert Dependencies(("a", "a")).values == ("a", "a")

    @pytest.mark.parametrize("values", ["a", None, 3, {"a": 1}])
    def test_something_that_is_not_a_list_is_refused(self, values):
        with pytest.raises(InvalidValue, match="must be a list of texts"):
            Dependencies(values)

    @pytest.mark.parametrize("values", [("a", ""), ("a", "  "), ("a", 3), (None,)])
    def test_an_item_that_is_blank_or_not_text_is_refused(self, values):
        with pytest.raises(InvalidValue, match="cannot hold an empty or not text item"):
            Dependencies(values)

    def test_adding_a_dependency_gives_a_new_list_and_leaves_the_old_one(self):
        before = Dependencies(("a",))
        after = before.with_dependency("b")
        assert before.values == ("a",) and after.values == (
            "a",
            "b",
        ) and isinstance(
            after,
            Dependencies,
        )

    def test_a_dependency_already_there_or_blank_is_refused(self):
        with pytest.raises(InvalidValue, match="already has"):
            Dependencies(("a",)).with_dependency("a")
        with pytest.raises(InvalidValue):
            Dependencies(("a",)).with_dependency(" ")

    def test_required_inputs_need_one_item_and_keep_a_repeated_one(self):
        with pytest.raises(InvalidValue, match="at least 1"):
            RequiredInputs(())
        assert RequiredInputs(("city",)).with_input("city").values == ("city", "city")
        with pytest.raises(InvalidValue):
            RequiredInputs(("city",)).with_input("")

    def test_requested_user_input_needs_one_item_and_refuses_a_repeated_one(self):
        with pytest.raises(InvalidValue, match="at least 1"):
            RequestedUserInput(())
        assert RequestedUserInput(("what city?",)).with_input("which day?").values == (
            "what city?",
            "which day?",
        )
        with pytest.raises(InvalidValue, match="already has"):
            RequestedUserInput(("what city?",)).with_input("what city?")

    def test_required_servers_may_be_empty_and_take_any_name_the_configuration_has(self):
        assert RequiredServers().values == () and RequiredServers(("dynamics_microservice",)).values == ("dynamics_microservice",)

    def test_it_has_a_length_and_is_immutable(self):
        assert len(Dependencies(("a", "b"))) == 2 and len(Dependencies()) == 0
        with pytest.raises(dataclasses.FrozenInstanceError):
            Dependencies(("a",)).values = ("b",)

    def test_lists_of_different_kinds_with_the_same_items_are_not_equal(self):
        assert Dependencies(("a",)) != RequiredInputs(("a",))
