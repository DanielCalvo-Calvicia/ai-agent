"""T-09.4: the request of an LLM call (base_objects/llm/request): the messages, the tool, the reasoning, the format of the answer, the
sampling and the Request that holds them. The expected dictionaries are the ones the old `Payload.to_dict` and `ToolDefinition.to_openai_dict` gave."""
import dataclasses

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.intent import Intent
from engine.domain.base_objects.llm._shared.value_objects.selected_model import get_selected_model
from engine.domain.base_objects.llm.request import Request
from engine.domain.base_objects.llm.request.max_tokens import MaxTokens
from engine.domain.base_objects.llm.request.message import Message
from engine.domain.base_objects.llm.request.message.value_objects.content import Content
from engine.domain.base_objects.llm.request.message.value_objects.role import Role
from engine.domain.base_objects.llm.request.reasoning import ReasoningConfig
from engine.domain.base_objects.llm.request.reasoning.value_objects.reasoning_effort import ReasoningEffort
from engine.domain.base_objects.llm.request.response_format import ResponseFormat
from engine.domain.base_objects.llm.request.temperature import Temperature
from engine.domain.base_objects.llm.request.tool import ToolDefinition
from engine.domain.base_objects.llm.request.top_p import TopP


class TestRoleAndMessage:
    def test_a_role_is_one_of_the_four_the_providers_know(self):
        assert [role.value for role in Role] == ["system", "user", "assistant", "tool"]

    def test_a_role_is_made_from_its_text_or_from_itself(self):
        assert Role.of("user") is Role.USER and Role.of(Role.TOOL) is Role.TOOL

    @pytest.mark.parametrize("role_text", ["", "admin", "USER", None])
    def test_another_role_is_refused_and_the_valid_ones_are_listed(self, role_text):
        with pytest.raises(InvalidValue, match="system, user, assistant, tool"):
            Role.of(role_text)

    @pytest.mark.parametrize("text", ["", " ", "\n\t", None, 3])
    def test_a_blank_content_is_refused(self, text):
        with pytest.raises(InvalidValue, match="Message content cannot be empty"):
            Content(text)

    def test_a_message_is_made_from_plain_values(self):
        message = Message.of("user", "How are my orders?")
        assert message.role is Role.USER and message.content == Content("How are my orders?")
        assert message.to_dict() == {"role": "user", "content": "How are my orders?"}

    def test_a_message_with_a_blank_content_or_a_wrong_role_is_refused(self):
        with pytest.raises(InvalidValue):
            Message.of("user", "  ")
        with pytest.raises(InvalidValue):
            Message.of("boss", "hello")

    def test_it_is_immutable_and_compares_by_value(self):
        assert Message.of(
            "user",
            "a",
        ) == Message.of(
            "user",
            "a",
        ) and Message.of(
            "user",
            "a",
        ) != Message.of(
            "assistant",
            "a",
        )
        with pytest.raises(dataclasses.FrozenInstanceError):
            Message.of("user", "a").role = Role.SYSTEM


class TestToolDefinition:
    SCHEMA = {"type": "object", "properties": {"customer": {"type": "string"}}}

    def test_it_is_made_from_plain_values_and_is_not_read_only_unless_it_says_so(self):
        tool = ToolDefinition.of("customer_card", "The card of a customer", self.SCHEMA)
        assert tool.name.value == "customer_card" and tool.read_only.value is False
        assert ToolDefinition.of(
            "customer_card",
            "d",
            self.SCHEMA,
            read_only=True,
        ).read_only.value is True

    def test_the_openai_shape_is_the_one_the_old_class_gave(self):
        assert ToolDefinition.of(
            "count_emails",
            "Counts emails",
            {"type": "object"},
        ).to_openai_dict() == {
            "type": "function",
            "function": {
                "name": "count_emails",
                "description": "Counts emails",
                "parameters": {"type": "object"},
            },
        }

    def test_a_server_may_describe_nothing(self):
        assert ToolDefinition.of("ping", "", {}).to_openai_dict()["function"]["description"] == ""

    @pytest.mark.parametrize("name", ["", "  ", None])
    def test_a_blank_name_is_refused(self, name):
        with pytest.raises(InvalidValue, match="tool name"):
            ToolDefinition.of(name, "d", {})

    @pytest.mark.parametrize("parameters", [None, "object", ["a"], 3])
    def test_parameters_that_are_not_an_object_are_refused(self, parameters):
        with pytest.raises(InvalidValue, match="JSON schema object"):
            ToolDefinition.of("t", "d", parameters)

    def test_a_description_that_is_not_text_and_a_read_only_that_is_not_a_bool_are_refused(self):
        with pytest.raises(InvalidValue):
            ToolDefinition.of("t", None, {})
        with pytest.raises(InvalidValue, match="read_only"):
            ToolDefinition.of("t", "d", {}, read_only="yes")

    def test_it_keeps_its_own_copy_of_the_schema(self):
        source = {"type": "object"}
        tool = ToolDefinition.of("t", "d", source)
        source["type"] = "changed"
        assert tool.parameters.value == {"type": "object"}


class TestReasoning:
    def test_the_effort_is_low_medium_or_high(self):
        assert [effort.value for effort in ReasoningEffort] == ["low", "medium", "high"]

    def test_it_is_made_from_a_text_and_gives_its_dictionary(self):
        assert ReasoningConfig.of("high").to_dict() == {"effort": "high"}
        assert ReasoningConfig.of(ReasoningEffort.LOW).effort is ReasoningEffort.LOW

    def test_another_effort_is_refused(self):
        with pytest.raises(InvalidValue, match="low, medium, high"):
            ReasoningConfig.of("extreme")


class TestResponseFormat:
    def test_it_gives_the_dictionary_the_old_class_gave(self):
        assert ResponseFormat.of("triage", {"type": "object"}).to_dict() == {
            "type": "json_schema",
            "json_schema": {"name": "triage", "schema": {"type": "object"}},
        }

    @pytest.mark.parametrize("name", ["", "  ", None])
    def test_a_blank_name_is_refused(self, name):
        with pytest.raises(InvalidValue, match="Schema name cannot be empty"):
            ResponseFormat.of(name, {})

    @pytest.mark.parametrize("schema", [None, "{}", ["a"]])
    def test_a_schema_that_is_not_an_object_is_refused(self, schema):
        with pytest.raises(InvalidValue):
            ResponseFormat.of("n", schema)


class TestSampling:
    @pytest.mark.parametrize("cls", [Temperature, TopP])
    @pytest.mark.parametrize("temperature_number", [0, 0.0, 0.5, 1, 1.0])
    def test_a_number_from_zero_to_one_is_accepted(self, cls, temperature_number):
        assert cls(temperature_number).value == temperature_number

    @pytest.mark.parametrize("cls", [Temperature, TopP])
    @pytest.mark.parametrize(
        "number_outside_range",
        [-0.01, 1.01, 2, float("nan"), float("inf")],
    )
    def test_a_number_outside_the_range_is_refused(self, cls, number_outside_range):
        with pytest.raises(InvalidValue, match="between"):
            cls(number_outside_range)

    @pytest.mark.parametrize("cls", [Temperature, TopP])
    @pytest.mark.parametrize("not_a_number", ["0.5", None, True])
    def test_something_that_is_not_a_number_is_refused(self, cls, not_a_number):
        with pytest.raises(InvalidValue, match="number"):
            cls(not_a_number)

    def test_top_p_is_one_by_default_which_means_no_limit(self):
        assert TopP().value == 1.0

    @pytest.mark.parametrize("token_limit", [1, 1024, 200_000])
    def test_max_tokens_is_a_whole_number_of_one_or_more(self, token_limit):
        assert MaxTokens(token_limit).value == token_limit

    @pytest.mark.parametrize("wrong_token_limit", [0, -1, 1.5, True, None, "100"])
    def test_anything_else_is_refused(self, wrong_token_limit):
        with pytest.raises(InvalidValue, match="one or more"):
            MaxTokens(wrong_token_limit)


def _request(**changes):
    values = dict(
        intent=Intent.of("information_request", [], 0.9),
        model=get_selected_model("gemini-3.1-flash-lite"),
        system_prompt=Message.of("system", "You are the triage specialist."),
        message=Message.of("user", "How are my orders?"),
    )
    values.update(changes)
    return Request(**values)


class TestRequest:
    def test_the_defaults_are_the_ones_of_the_old_payload(self):
        request = _request()
        assert request.temperature == Temperature(1.0) and request.top_p == TopP(1.0) and request.max_tokens == MaxTokens(1024)
        assert request.reasoning is None and request.seed is None and request.response_format is None
        assert request.tools == () and request.metadata == {}

    def test_a_minimal_request_gives_the_dictionary_of_the_old_payload(self):
        assert _request().to_dict() == {
            "model": "gemini-3.1-flash-lite",
            "messages": [{"role": "user", "content": "How are my orders?"}],
            "temperature": 1.0,
            "max_tokens": 1024,
        }

    def test_with_tools_and_a_format_the_dictionary_has_them(self):
        tool = ToolDefinition.of("customer_card", "The card of a customer", {"type": "object"})
        request_dictionary = _request(
            tools=[tool],
            response_format=ResponseFormat.of("triage", {"type": "object"}),
            temperature=Temperature(0.2),
            max_tokens=MaxTokens(500),
        ).to_dict()
        assert request_dictionary["tools"] == [tool.to_openai_dict()]
        assert request_dictionary["response_format"] == {
            "type": "json_schema",
            "json_schema": {"name": "triage", "schema": {"type": "object"}},
        }
        assert request_dictionary["temperature"] == 0.2 and request_dictionary["max_tokens"] == 500

    def test_the_dictionary_leaves_out_what_the_adapter_of_each_provider_adds(self):
        request_dictionary = _request(
            reasoning=ReasoningConfig.of("low"),
            seed=7,
            metadata={"k": "v"},
            top_p=TopP(0.5),
        ).to_dict()
        assert set(request_dictionary) == {"model", "messages", "temperature", "max_tokens"}

    def test_the_tools_become_a_tuple(self):
        tool = ToolDefinition.of("t", "d", {})
        assert _request(tools=[tool]).tools == (tool,)

    def test_the_system_prompt_may_be_missing(self):
        assert _request(system_prompt=None).system_prompt is None

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            _request().seed = 1

    def test_two_requests_do_not_share_their_metadata(self):
        first, second = _request(), _request()
        first.metadata["k"] = "v"
        assert second.metadata == {}
