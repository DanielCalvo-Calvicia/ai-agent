"""T-09.4: the Response made from what a model answered (llm/response/helpers). Ported from `TestResponseMapper` and `TestMapperSubactions` of
old/tests/test_units.py and from old/tests/test_strip_markup.py. Where a case changed, the line says why."""
import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.llm._shared.value_objects.tokens_usage import TokensUsage
from session_runtime.domain.base_objects.default_response import Response
from session_runtime.domain.base_objects.default_response.helpers.strip_markup import strip_markup

USAGE = {"prompt_tokens": 1, "completion_tokens": 2, "total_tokens": 3}


class TestFromModelJson:
    def test_plain_text(self):
        response = Response.from_model_json("hello", USAGE)
        assert response.text == "hello" and response.raw is None
        assert response.user_goal is None and response.actions is None
        assert response.tokens_usage == TokensUsage(1, 2, 3)

    def test_an_empty_object_has_no_sections(self):
        response = Response.from_model_json({}, USAGE)
        assert response.text is None and response.raw == {}
        assert response.intent is None and response.next_step is None and response.actions is None

    def test_sections_are_mapped(self):
        response = Response.from_model_json(
            {
                "intent": {"primary": "information_request", "secondary": ["a"], "confidence": 0.5},
                "user_goal": {"summary": "s", "expected_outcome": "o"},
                "task_category": {"domain": "system", "type": "analysis", "complexity": "low"},
                "safety_and_validation": {"sensitive": True, "requires_confirmation": False},
                "next_step": {"status": "awaiting_user_input", "requested_user_input": ["q"]},
                "constraints": {
                    "format": "json",
                    "language": "english",
                    "tone": "formal",
                    "length": "short",
                },
            },
            USAGE,
        )
        assert response.intent.primary == "information_request"
        assert response.user_goal.expected_outcome.value == "o"
        assert response.task_category.complexity.value == "low"
        assert response.safety_and_validation.sensitive.value is True
        assert response.next_step.status.value == "awaiting_user_input"
        assert response.next_step.requested_user_input.values == ("q",)
        assert response.constraints is not None

    def test_actions_with_and_without_an_mcp_context(self):
        # changed: the second type of the old test was "cognitive_task", which is not a value of the schema; it is "analysis" here
        response = Response.from_model_json(
            {"actions": [
                {"id": "a1", "description": "d", "action_type": "analysis"},
                {
                    "id": "a2",
                    "description": "d",
                    "action_type": "mcp_tool_call",
                    "dependencies": ["a1"],
                    "mcp_context": {"server_id": "s", "tool_name": "t", "parameters": {"x": 1}},
                },
            ]},
            USAGE,
        )
        first, second = response.actions
        assert first.id.value == "a1" and first.mcp_context is None
        assert second.dependencies.values == ("a1",) and second.mcp_context.tool_name.value == "t"

    def test_a_null_mcp_context_is_accepted(self):
        response = Response.from_model_json(
            {"actions": [{
                "id": "a1",
                "description": "d",
                "action_type": "analysis",
                "mcp_context": None,
            }]},
            USAGE,
        )
        assert len(response.actions) == 1

    def test_an_empty_missing_information_is_ignored(self):
        for missing_information_input in ({}, None, []):
            assert Response.from_model_json(
                {"missing_information": missing_information_input},
                USAGE,
            ).missing_information is None

    def test_missing_information_is_a_list_with_one_entry_per_item(self):
        response = Response.from_model_json(
            {"missing_information": [
                {"field": "arm", "why_needed": "which arm moves", "blocking": True},
                {"field": "degrees", "why_needed": "how far", "blocking": False},
            ]},
            USAGE,
        )
        assert [missing_entry.field.value for missing_entry in response.missing_information] == [
            "arm",
            "degrees",
        ]
        assert response.missing_information[0].blocking.value is True and response.missing_information[1].why_needed.value == "how far"

    def test_a_single_missing_information_object_is_a_list_of_one(self):
        response = Response.from_model_json(
            {"missing_information": {"field": "f", "why_needed": "w", "blocking": True}},
            USAGE,
        )
        assert [missing_entry.field.value for missing_entry in response.missing_information] == ["f"]

    def test_next_step_keeps_the_retry_action_id(self):
        step = {
            "ready_to_execute": False,
            "status": "retry",
            "recommended_action": "retry",
            "retry_action_id": "a2",
        }
        assert Response.from_model_json(
            {"next_step": step},
            USAGE,
        ).next_step.retry_action_id.value == "a2"

    def test_next_step_without_a_retry_action_id_has_none(self):
        step = {"ready_to_execute": True, "status": "proceed", "recommended_action": "go"}
        assert Response.from_model_json(
            {"next_step": step},
            USAGE,
        ).next_step.retry_action_id is None

    def test_missing_token_counts_are_an_error(self):
        with pytest.raises(KeyError):
            Response.from_model_json("x", {})

    # --- the cases of the old mapper that were not in its tests
    def test_the_json_object_is_kept_as_raw(self):
        answer = {"user_goal": {"summary": "s", "expected_outcome": "o"}}
        assert Response.from_model_json(answer, USAGE).raw == answer

    def test_a_null_constraints_is_none_and_a_routing_without_servers_is_none(self):
        assert Response.from_model_json({"constraints": None}, USAGE).constraints is None
        assert Response.from_model_json({"mcp_routing": {}}, USAGE).mcp_routing is None
        assert Response.from_model_json(
            {"mcp_routing": {"required_servers": ["a"]}},
            USAGE,
        ).mcp_routing.required_servers.values == ("a",)

    @pytest.mark.parametrize(
        "section",
        [
            {"intent": {"primary": "chat", "secondary": [], "confidence": 0.5}},
            {"intent": {"primary": "information_request", "secondary": [], "confidence": 1.5}},
            {"user_goal": {"summary": "", "expected_outcome": "o"}},
            {"task_category": {"domain": "weather", "type": "analysis", "complexity": "low"}},
            {"next_step": {"status": "go"}},
            {"actions": [{"id": "", "description": "d"}]},
            {"safety_and_validation": {"sensitive": "yes"}},
            {"constraints": {
                "format": "pdf",
                "language": "english",
                "tone": "formal",
                "length": "short",
            }},
        ],
    )
    def test_an_answer_that_breaks_the_schema_is_refused_not_half_read(self, section):
        with pytest.raises(InvalidValue):
            Response.from_model_json(section, USAGE)

    def test_the_response_is_immutable(self):
        import dataclasses
        with pytest.raises(dataclasses.FrozenInstanceError):
            Response.from_model_json("x", USAGE).text = "y"


class TestFromSections:
    def test_it_reads_the_parts_a_client_sent_back_with_no_usage_and_no_raw_text(self):
        response = Response.from_sections({"user_goal": {"summary": "s", "expected_outcome": "o"}})
        assert response.user_goal.summary.value == "s" and response.tokens_usage is None and response.raw is None and response.text is None

    def test_it_refuses_what_a_model_answer_would_refuse(self):
        with pytest.raises(InvalidValue):
            Response.from_sections({"next_step": {"status": "go"}})


class TestResponseToDict:
    def test_it_writes_only_the_parts_it_has(self):
        assert Response().to_dict() == {}
        response = Response.from_model_json(
            {"user_goal": {"summary": "s", "expected_outcome": "o"}},
            USAGE,
        )
        assert response.to_dict() == {"user_goal": {
            "summary": "s",
            "expected_outcome": "o",
            "agent_response": "",
        }}

    def test_the_usage_the_text_and_the_raw_answer_are_not_part_of_it(self):
        assert Response.from_model_json("hello", USAGE).to_dict() == {}


# Stray model markup (a closing parameter tag seen once on Claude) must never reach the reply, which is spoken aloud. The tags are built from
# pieces so that this file holds no literal markup. Ported from old/tests/test_strip_markup.py.
OPEN, CLOSE = "<", "</"
END_PARAMETER = CLOSE + "parameter>"
INVOKE = OPEN + 'invoke name="count_stock">'
NAMESPACED = CLOSE + "antml:parameter>"


@pytest.mark.parametrize(
    "text, clean",
    [
        ("There are 17 orders." + END_PARAMETER, "There are 17 orders."),
        (END_PARAMETER + "There are 17 orders.", "There are 17 orders."),
        ("Done." + INVOKE, "Done."),
        ("Two  " + NAMESPACED + "  words", "Two words"),
        ("Plain text stays.", "Plain text stays."),
        ("Is 3 < 5 and 7 > 4? Yes.", "Is 3 < 5 and 7 > 4? Yes."),
        ("I <3 clear answers.", "I <3 clear answers."),
        ("", ""),
    ],
)
def test_strip_markup(text, clean):
    assert strip_markup(text) == clean
