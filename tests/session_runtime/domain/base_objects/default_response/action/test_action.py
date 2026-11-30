"""T-09.4: the action (base_objects/llm/response/action). The behaviours of the old `Action` entity and of `create_action`, and the part of the
old mapper that read an action (`TestMapperSubactions` of old/tests/test_units.py)."""
import json

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.default_response.action import Action
from session_runtime.domain.base_objects.default_response.action.action import MAX_SUBACTIONS
from session_runtime.domain.base_objects.default_response.action.value_objects.action_type import ActionType
from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_context import McpContext
from session_runtime.domain.base_objects.default_response.action.value_objects.mcp_parameters import McpParameters
from tests.architecture.domain_guard.layout_rules import SCHEMA_FILE


def _action(id="a1", **changes):
    values = dict(id=id, description="Look up the customer")
    values.update(changes)
    return Action.of(**values)


def _plain(id, subs=None):
    action_dictionary = {"id": id, "description": "d", "action_type": "analysis"}
    if subs is not None:
        action_dictionary["subactions"] = subs
    return action_dictionary


class TestHowItIsMade:
    def test_only_an_id_and_a_description_are_needed(self):
        action = _action()
        assert action.id.value == "a1" and action.description.value == "Look up the customer"
        assert action.action_type is None and action.mcp_context is None and action.dependencies is None
        assert action.required_inputs is None and action.output is None and action.error is None and action.subactions is None

    def test_every_part_can_be_given(self):
        action = _action(
            action_type="mcp_tool_call",
            server_id="dynamics",
            tool_name="customer_card",
            parameters={"customer": "CL-1"},
            dependencies=["a0"],
            required_inputs=["customer"],
            output="done",
            error="failed",
        )
        assert action.action_type is ActionType.MCP_TOOL_CALL
        assert action.mcp_context.tool_name.value == "customer_card" and action.mcp_context.parameters.value == {"customer": "CL-1"}
        assert action.dependencies.values == ("a0",) and action.required_inputs.values == ("customer",)
        assert action.output.value == "done" and action.error.value == "failed"

    @pytest.mark.parametrize(
        "id, description",
        [("", "d"), ("  ", "d"), ("a", ""), ("a", "  "), (None, "d"), ("a", None)],
    )
    def test_a_blank_id_or_description_is_refused(self, id, description):
        with pytest.raises(InvalidValue):
            Action.of(id, description)

    def test_a_type_outside_the_schema_is_refused_the_old_one_let_any_text_through(self):
        with pytest.raises(InvalidValue, match="ActionType"):
            _action(action_type="cognitive_task")

    def test_a_part_that_is_empty_is_none(self):
        action = _action(action_type="", dependencies=[], required_inputs=[], output="", error="")
        assert action.action_type is None and action.dependencies is None and action.required_inputs is None
        assert action.output is None and action.error is None

    @pytest.mark.parametrize(
        "parts",
        [
            {"server_id": "s", "tool_name": "t"},  # no arguments
            {"server_id": "s", "tool_name": "t", "parameters": {}},
            {"server_id": "s", "parameters": {"a": 1}},  # no tool
            {"tool_name": "t", "parameters": {"a": 1}},  # no server
        ],
    )
    def test_the_mcp_context_is_built_only_when_the_server_the_tool_and_the_arguments_are_all_given(self, parts):
        assert _action(**parts).mcp_context is None

    def test_the_names_of_the_mcp_context_lose_the_blanks_at_their_ends(self):
        context = _action(
            server_id=" dynamics ",
            tool_name="\tcustomer_card\n",
            parameters={"a": 1},
        ).mcp_context
        assert (context.server_id.value, context.tool_name.value) == ("dynamics", "customer_card")

    @pytest.mark.parametrize("name", ["dependencies", "required_inputs"])
    def test_a_text_is_not_a_list_it_is_not_split_into_letters(self, name):
        with pytest.raises(InvalidValue, match=f"{name} must be a list of texts"):
            Action.of("a1", "d", **{name: "a1"})
        with pytest.raises(InvalidValue, match=f"{name} must be a list of texts"):
            Action.from_dict({"id": "a1", "description": "d", name: "city"})

    def test_a_bad_dependency_or_input_is_refused_when_the_action_is_made(self):
        with pytest.raises(InvalidValue):
            _action(dependencies=[""])
        with pytest.raises(InvalidValue):
            _action(required_inputs=["  "])


class TestIdentity:
    def test_two_actions_with_the_same_id_are_the_same_action(self):
        assert _action("a1") == Action.of(
            "a1",
            "another description",
        ) and hash(_action("a1")) == hash(_action("a1"))

    def test_two_with_another_id_are_not(self):
        assert _action("a1") != _action("a2") and _action("a1") != "a1"

    def test_it_can_live_in_a_set(self):
        assert len({_action("a1"), _action("a1"), _action("a2")}) == 2


class TestWhatHappensWhileThePlanRuns:
    def test_a_pending_action_succeeds_and_then_is_successful(self):
        action = _action()
        assert action.is_pending() and not action.is_successful() and not action.is_failed()
        action.mark_success("17 orders")
        assert action.output.value == "17 orders" and action.is_successful() and not action.is_pending()

    def test_a_failed_action_is_failed_and_cannot_succeed_until_the_error_is_cleared(self):
        action = _action()
        action.mark_failed("timeout")
        assert action.is_failed() and not action.is_successful() and not action.is_pending()
        with pytest.raises(InvalidValue, match="Cannot mark success when action has error"):
            action.mark_success("late answer")
        action.clear_error()
        action.mark_success("late answer")
        assert action.is_successful()

    @pytest.mark.parametrize("output", ["", "   ", None])
    def test_a_blank_output_is_not_a_success(self, output):
        with pytest.raises(InvalidValue):
            _action().mark_success(output)

    def test_a_blank_error_is_refused(self):
        with pytest.raises(InvalidValue):
            _action().mark_failed(" ")

    def test_an_action_gets_its_first_dependency_and_waits_for_more(self):
        action = _action()
        assert not action.has_dependencies()
        action.add_dependency("a0")
        action.add_dependency("a9")
        assert action.has_dependencies() and action.dependencies.values == ("a0", "a9")

    def test_a_dependency_it_already_has_or_a_blank_one_is_refused(self):
        action = _action(dependencies=["a0"])
        with pytest.raises(InvalidValue):
            action.add_dependency("a0")
        with pytest.raises(InvalidValue):
            action.add_dependency("")

    def test_an_action_gets_its_first_required_input_and_more(self):
        action = _action()
        assert not action.requires_input()
        action.add_required_input("city")
        action.add_required_input("day")
        assert action.requires_input() and action.required_inputs.values == ("city", "day")

    def test_a_blank_required_input_is_refused(self):
        with pytest.raises(InvalidValue):
            _action().add_required_input("  ")


class TestSubactions:
    def test_the_limit_is_the_one_of_the_schema(self):
        with open(SCHEMA_FILE, encoding="utf-8") as handle:
            schema = json.load(handle)
        assert schema["$defs"]["action"]["properties"]["subactions"]["maxItems"] == MAX_SUBACTIONS == 10

    def test_ten_subactions_are_accepted_and_eleven_are_refused(self):
        subs = {f"1.{subaction_number}": _action(f"1.{subaction_number}") for subaction_number in range(
            1,
            12,
        )}
        assert len(Action(
            id=_action().id,
            description=_action().description,
            subactions=dict(list(subs.items())[:10]),
        ).subactions) == 10
        with pytest.raises(InvalidValue, match="at most 10 subactions"):
            Action(
                id=_action().id,
                description=_action().description,
                subactions=subs,
            )

    def test_nested_subactions_are_kept_at_every_level_by_id(self):
        top = Action.from_dict(_plain(
            "1",
            [_plain(
                "1.1",
                [_plain("1.1.1")],
            )],
        ))
        child = top.subactions["1.1"]
        assert list(top.subactions) == ["1.1"] and list(child.subactions) == ["1.1.1"]

    def test_an_action_without_subactions_has_none(self):
        assert Action.from_dict(_plain("1")).subactions is None
        assert Action.from_dict(_plain("1", [])).subactions is None

    def test_at_most_ten_subactions_are_read_the_first_ones(self):
        subs = [_plain(f"1.{subaction_number}") for subaction_number in range(1, 15)]
        top = Action.from_dict(_plain("1", subs))
        assert list(top.subactions) == [f"1.{subaction_number}" for subaction_number in range(
            1,
            11,
        )]

    def test_two_subactions_with_the_same_id_are_one(self):
        top = Action.from_dict(_plain(
            "1",
            [_plain("1.1"), _plain("1.1")],
        ))
        assert list(top.subactions) == ["1.1"]


class TestHowItIsRead:
    def test_actions_with_and_without_an_mcp_context(self):
        first = Action.from_dict({"id": "a1", "description": "d", "action_type": "analysis"})
        second = Action.from_dict({
            "id": "a2",
            "description": "d",
            "action_type": "mcp_tool_call",
            "dependencies": ["a1"],
            "mcp_context": {"server_id": "s", "tool_name": "t", "parameters": {"x": 1}},
        })
        assert first.mcp_context is None
        assert second.dependencies.values == ("a1",) and second.mcp_context.tool_name.value == "t"

    def test_a_null_mcp_context_is_read_as_none(self):
        assert Action.from_dict({
            "id": "a1",
            "description": "d",
            "mcp_context": None,
        }).mcp_context is None

    def test_the_arguments_may_be_an_object_or_a_text_that_holds_one(self):
        base = {"id": "a1", "description": "d", "action_type": "mcp_tool_call"}
        as_object = Action.from_dict({
            **base,
            "mcp_context": {"server_id": "s", "tool_name": "t", "parameters": {"a": 1}},
        })
        as_text = Action.from_dict({
            **base,
            "mcp_context": {"server_id": "s", "tool_name": "t", "parameters": '{"a": 1}'},
        })
        assert as_object.mcp_context == as_text.mcp_context

    @pytest.mark.parametrize("parameters", ["not json", "[1, 2]", "3", "", None, 5])
    def test_arguments_that_are_not_an_object_are_no_arguments_so_there_is_no_context(self, parameters):
        action = Action.from_dict({
            "id": "a1",
            "description": "d",
            "mcp_context": {"server_id": "s", "tool_name": "t", "parameters": parameters},
        })
        assert action.mcp_context is None

    def test_a_missing_id_is_refused(self):
        with pytest.raises(InvalidValue):
            Action.from_dict({"description": "d"})

    def test_the_arguments_of_a_tool_call(self):
        assert McpParameters.arguments_of({"a": 1}) == {"a": 1}
        assert McpParameters.arguments_of('{"a": 1}') == {"a": 1}
        assert McpParameters.arguments_of("   ") == {} and McpParameters.arguments_of("[1]") == {} and McpParameters.arguments_of(None) == {}

    def test_the_arguments_are_a_copy(self):
        source = {"a": 1}
        parameters = McpParameters(source)
        source["a"] = 2
        assert parameters.value == {"a": 1}

    def test_the_context_needs_arguments(self):
        with pytest.raises(InvalidValue, match="parameters cannot be empty"):
            McpContext.of("s", "t", {})


class TestHowItIsWritten:
    FULL = {
        "id": "a1",
        "description": "d",
        "action_type": "mcp_tool_call",
        "dependencies": ["a0"],
        "required_inputs": ["c"],
        "output": "o",
        "error": "e",
        "mcp_context": {"server_id": "s", "tool_name": "t", "parameters": {"x": 1}},
        "subactions": [{
            "id": "a1.1",
            "description": "sub",
            "action_type": "analysis",
            "dependencies": [],
            "required_inputs": [],
            "output": "",
            "error": "",
            "mcp_context": {"server_id": "", "tool_name": "", "parameters": {}},
        }],
    }

    def test_every_key_of_the_schema_is_there_with_an_empty_text_or_list_for_what_it_has_not(self):
        assert _action().to_dict() == {
            "id": "a1",
            "description": "Look up the customer",
            "action_type": "",
            "dependencies": [],
            "mcp_context": {"server_id": "", "tool_name": "", "parameters": {}},
            "required_inputs": [],
            "output": "",
            "error": "",
        }

    def test_what_it_reads_it_writes_back(self):
        assert Action.from_dict(self.FULL).to_dict() == self.FULL

    def test_it_reads_what_it_wrote(self):
        action = Action.from_dict(self.FULL)
        again = Action.from_dict(action.to_dict())
        assert again.to_dict() == action.to_dict() and list(again.subactions) == ["a1.1"]

    def test_subactions_are_written_only_when_there_are_some(self):
        assert "subactions" not in _action().to_dict()
