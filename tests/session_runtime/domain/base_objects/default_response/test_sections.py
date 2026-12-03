"""T-09.4: the sections of the response, one object per property of the schema (user_goal, task_category, missing_information, constraints,
safety_and_validation, next_step, mcp_routing). Each is made from plain values, read from the object the schema describes, and written back."""
import dataclasses

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.default_response.constraints import Constraints
from session_runtime.domain.base_objects.default_response.mcp_routing import MCPRouting
from session_runtime.domain.base_objects.default_response.missing_information import MissingInformation
from session_runtime.domain.base_objects.default_response.next_step import NextStep
from session_runtime.domain.base_objects.default_response.next_step.value_objects.next_step_status import NextStepStatus
from session_runtime.domain.base_objects.default_response.safety_and_validation import SafetyAndValidation
from session_runtime.domain.base_objects.default_response.task_category import TaskCategory
from session_runtime.domain.base_objects.default_response.task_category.value_objects.task_domain import TaskDomain
from session_runtime.domain.base_objects.default_response.user_goal import UserGoal


class TestUserGoal:
    def test_it_is_made_read_and_written(self):
        goal = UserGoal.of(
            "Know the orders",
            "The user hears how many orders are open.",
            "You have 3 open orders.",
        )
        assert goal.summary.value == "Know the orders"
        assert goal.expected_outcome.value == "The user hears how many orders are open."
        assert goal.agent_response.value == "You have 3 open orders."
        assert UserGoal.from_dict(goal.to_dict()) == goal and goal.to_dict() == {
            "summary": "Know the orders",
            "expected_outcome": "The user hears how many orders are open.",
            "agent_response": "You have 3 open orders.",
        }

    def test_the_agent_response_is_blank_until_a_step_writes_it(self):
        goal = UserGoal.of("s", "o")
        assert goal.agent_response.value == "" and goal.to_dict()["agent_response"] == ""

    def test_an_answer_without_the_agent_response_still_loads_with_it_blank(self):
        goal = UserGoal.from_dict({"summary": "s", "expected_outcome": "o"})
        assert goal.agent_response.value == "" and goal.expected_outcome.value == "o"

    def test_the_agent_response_is_not_the_expected_outcome(self):
        goal = UserGoal.of("s", "the outcome", "the reply")
        assert goal.agent_response.value == "the reply" and goal.expected_outcome.value == "the outcome"

    @pytest.mark.parametrize(
        "goal_dictionary",
        [
            {},
            {"summary": "s"},
            {"expected_outcome": "o"},
            {"summary": "", "expected_outcome": "o"},
            {"summary": "s", "expected_outcome": " "},
        ],
    )
    def test_a_missing_or_blank_part_is_refused(self, goal_dictionary):
        with pytest.raises(InvalidValue):
            UserGoal.from_dict(goal_dictionary)

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            UserGoal.of("s", "o").summary = None


class TestTaskCategory:
    def test_it_is_made_read_and_written(self):
        category = TaskCategory.of("communication", "analysis", "low")
        assert category.domain is TaskDomain.COMMUNICATION and category.type.value == "analysis" and category.complexity.value == "low"
        assert TaskCategory.from_dict(category.to_dict()) == category

    @pytest.mark.parametrize(
        "category_dictionary",
        [
            {},
            {"domain": "system", "type": "analysis"},
            {"domain": "weather", "type": "analysis", "complexity": "low"},
            {"domain": "system", "type": "chat", "complexity": "low"},
            {"domain": "system", "type": "analysis", "complexity": "extreme"},
        ],
    )
    def test_a_missing_or_unknown_part_is_refused(self, category_dictionary):
        with pytest.raises(InvalidValue):
            TaskCategory.from_dict(category_dictionary)


class TestMissingInformation:
    def test_it_is_made_read_and_written(self):
        missing_entry = MissingInformation.of("arm", "which arm moves", True)
        assert missing_entry.field.value == "arm" and missing_entry.why_needed.value == "which arm moves" and missing_entry.blocking.value is True
        assert MissingInformation.from_dict(missing_entry.to_dict()) == missing_entry

    @pytest.mark.parametrize(
        "missing_dictionary",
        [
            {},
            {"field": "f", "why_needed": "w"},
            {"field": "f", "why_needed": "w", "blocking": "yes"},
            {"field": "", "why_needed": "w", "blocking": True},
            {"field": "f", "why_needed": " ", "blocking": False},
        ],
    )
    def test_a_missing_blank_or_wrong_part_is_refused(self, missing_dictionary):
        with pytest.raises(InvalidValue):
            MissingInformation.from_dict(missing_dictionary)


class TestConstraints:
    FULL = {"format": "markdown", "language": "english", "tone": "casual", "length": "medium"}

    def test_it_is_made_read_and_written(self):
        constraints = Constraints.from_dict(self.FULL)
        assert constraints.output_format.value == "markdown" and constraints.language.value == "english"
        assert constraints.tone.value == "casual" and constraints.length.value == "medium"
        assert constraints.to_dict() == self.FULL

    def test_the_language_is_free_text_not_a_list_of_five(self):
        assert Constraints.of(
            "plain_text",
            "Catalan",
            "formal",
            "short",
        ).language.value == "Catalan"

    @pytest.mark.parametrize("key", ["format", "language", "tone", "length"])
    def test_every_part_is_required_the_old_code_let_an_empty_text_through(self, key):
        constraints_dictionary = {**self.FULL}
        del constraints_dictionary[key]
        with pytest.raises(InvalidValue):
            Constraints.from_dict(constraints_dictionary)
        with pytest.raises(InvalidValue):
            Constraints.from_dict({**self.FULL, key: ""})

    @pytest.mark.parametrize(
        "key, refused_part",
        [("format", "pdf"), ("tone", "informal"), ("length", "extra long")],
    )
    def test_a_value_outside_the_schema_is_refused_informal_is_not_a_tone_of_the_schema(self, key, refused_part):
        with pytest.raises(InvalidValue):
            Constraints.from_dict({**self.FULL, key: refused_part})


class TestSafetyAndValidation:
    def test_it_is_made_read_and_written(self):
        safety = SafetyAndValidation.of(True, False)
        assert safety.sensitive.value is True and safety.requires_confirmation.value is False
        assert SafetyAndValidation.from_dict(safety.to_dict()) == safety

    def test_a_part_the_answer_leaves_out_is_false(self):
        assert SafetyAndValidation.from_dict({}).to_dict() == {
            "sensitive": False,
            "requires_confirmation": False,
        }
        assert SafetyAndValidation.from_dict({"sensitive": True}).requires_confirmation.value is False

    @pytest.mark.parametrize("not_a_bool", ["true", 1, None])
    def test_a_part_that_is_not_a_bool_is_refused(self, not_a_bool):
        with pytest.raises(InvalidValue):
            SafetyAndValidation.from_dict({"sensitive": not_a_bool})


class TestNextStep:
    def test_only_the_status_is_needed(self):
        step = NextStep.of("proceed")
        assert step.status is NextStepStatus.PROCEED
        assert step.ready_to_execute is None and step.recommended_action is None and step.blocking_reason is None
        assert step.requested_user_input is None and step.retry_action_id is None

    def test_every_part_can_be_given(self):
        step = NextStep.of("awaiting_user_input", True, "ask", "needs a city", ["what city?"], "a2")
        assert step.ready_to_execute.value is True and step.recommended_action.value == "ask" and step.blocking_reason.value == "needs a city"
        assert step.requested_user_input.values == ("what city?",) and step.retry_action_id.value == "a2"

    def test_a_text_or_a_list_that_is_empty_is_none_and_a_false_is_kept(self):
        step = NextStep.of("proceed", False, "", "", [], "")
        assert step.ready_to_execute.value is False
        assert step.recommended_action is None and step.blocking_reason is None and step.requested_user_input is None and step.retry_action_id is None

    def test_the_state_a_confirmation_leaves_a_flow_in(self):
        """What the flow builds when the user says yes: proceed, ready, nothing recommended, nothing blocking, nothing asked."""
        step = NextStep.of("proceed", True, "", "", [])
        assert step.status.value == "proceed" and step.ready_to_execute.value is True and step.requested_user_input is None

    @pytest.mark.parametrize("status", ["", "go", "PROCEED", None])
    def test_a_status_outside_the_schema_is_refused(self, status):
        with pytest.raises(
            InvalidValue,
            match="proceed, awaiting_user_input, awaiting_confirmation, retry, error, complete",
        ):
            NextStep.of(status)

    def test_the_requested_user_input_is_a_list_a_text_is_not_split_into_letters(self):
        with pytest.raises(InvalidValue, match="requested_user_input must be a list of texts"):
            NextStep.of("awaiting_user_input", requested_user_input="city")
        with pytest.raises(InvalidValue, match="requested_user_input must be a list of texts"):
            NextStep.from_dict({"status": "awaiting_user_input", "requested_user_input": "city"})

    def test_a_ready_to_execute_that_is_not_a_bool_is_refused(self):
        with pytest.raises(InvalidValue):
            NextStep.of("proceed", "yes")

    def test_a_ready_to_execute_the_answer_leaves_out_is_false(self):
        assert NextStep.from_dict({"status": "proceed"}).ready_to_execute.value is False

    def test_it_keeps_the_retry_action_id_or_has_none(self):
        assert NextStep.from_dict({
            "ready_to_execute": False,
            "status": "retry",
            "recommended_action": "retry",
            "retry_action_id": "a2",
        }).retry_action_id.value == "a2"
        assert NextStep.from_dict({
            "ready_to_execute": True,
            "status": "proceed",
            "recommended_action": "go",
        }).retry_action_id is None

    def test_the_requested_user_input_is_read(self):
        assert NextStep.from_dict({
            "status": "awaiting_user_input",
            "requested_user_input": ["what city?"],
        }).requested_user_input.values == ("what city?",)

    def test_it_writes_only_what_it_has_and_reads_it_back(self):
        full = NextStep.of("retry", False, "run it again", "it failed", ["why?"], "a2")
        assert NextStep.from_dict(full.to_dict()) == full
        assert NextStep.of("complete").to_dict() == {"status": "complete"}

    def test_the_retry_action_id_is_not_in_the_repr(self):
        step = NextStep.of("retry", False, "again", retry_action_id="a2-secret-id")
        assert "a2-secret-id" not in repr(step) and "again" in repr(step)

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            NextStep.of("proceed").status = NextStepStatus.ERROR


class TestMCPRouting:
    def test_it_is_made_from_a_list_or_from_one_name(self):
        assert MCPRouting.of(["a", "b"]).required_servers.values == ("a", "b")
        assert MCPRouting.of("dynamics_microservice").required_servers.values == ("dynamics_microservice",)
        assert MCPRouting.of().required_servers.values == ()

    def test_it_says_whether_it_routes_anywhere(self):
        assert MCPRouting.of(["a"]).requires_routing() and not MCPRouting.of([]).requires_routing()

    def test_it_is_read_and_written(self):
        assert MCPRouting.from_dict({"required_servers": ["a"]}).to_dict() == {"required_servers": ["a"]}
        assert MCPRouting.of().to_dict() == {"required_servers": []}

    def test_the_required_servers_key_is_needed(self):
        with pytest.raises(KeyError):
            MCPRouting.from_dict({})

    def test_a_blank_name_is_refused(self):
        with pytest.raises(InvalidValue):
            MCPRouting.of(["a", ""])
