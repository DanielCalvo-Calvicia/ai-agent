"""T-09.5: the tools and their calls (base_objects/mcp): the limits of a level and the scope of a step, how a call ended, the budget of waiting, what a step
learned about its calls, the call code can make. `TestTheScope` of old/tests/test_tool_scoping.py is ported first."""
import dataclasses
import math

import pytest

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.mcp.entities.tool_failures import ToolFailures
from session_runtime.domain.base_objects.session_objects.tool_call.value_objects.direct_call import DirectCall
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord
from engine.domain.base_objects.mcp.value_objects.tool_limit import ToolLimit
from engine.domain.base_objects.mcp.value_objects.tool_outcome import ToolOutcome
from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope
from engine.domain.base_objects.mcp.value_objects.tool_wait_budget import ToolWaitBudget

DYN, AWS = "dynamics_microservice", "aws_microservice"


class TestTheScope:
    """Ported from old/tests/test_tool_scoping.py, class TestTheScope."""

    def test_nothing_set_is_no_limit(self):
        assert ToolScope.of(None, None).unlimited and ToolScope.of().allows(DYN, "anything")

    def test_a_whole_server(self):
        scope = ToolScope.of({"servers": [DYN]})
        assert scope.allows(DYN, "customer_orders") and not scope.allows(AWS, "count_emails")

    def test_one_tool_written_as_server_dot_tool(self):
        scope = ToolScope.of({"tools": [f"{DYN}.customer_orders"]})
        assert scope.allows(
            DYN,
            "customer_orders",
        ) and not scope.allows(
            DYN,
            "order_status",
        ) and not scope.allows(
            AWS,
            "customer_orders",
        )

    def test_a_bare_name_is_the_tool_of_whichever_server_has_it(self):
        scope = ToolScope.of({"tools": ["count_emails"]})
        assert scope.allows(AWS, "count_emails") and not scope.allows(AWS, "shared")

    def test_a_server_and_a_tool_of_another_server_add_up_inside_one_level(self):
        scope = ToolScope.of({"servers": [DYN], "tools": [f"{AWS}.count_emails"]})
        assert scope.allows(
            DYN,
            "order_status",
        ) and scope.allows(
            AWS,
            "count_emails",
        ) and not scope.allows(
            AWS,
            "shared",
        )

    def test_an_empty_level_is_no_tool_at_all(self):
        scope = ToolScope.of({"servers": []})
        assert not scope.allows(DYN, "customer_orders") and not scope.may_use(DYN)

    def test_the_levels_are_intersected_and_the_narrowest_wins(self):
        profile, flow, step = {"servers": [
            DYN,
            AWS,
        ]}, {"servers": [DYN]}, {"tools": [f"{DYN}.order_status"]}
        scope = ToolScope.of(profile, flow, step)
        allowed_flags = []
        for tool_name in ("customer_orders", "order_status"):
            allowed_flags.append(scope.allows(DYN, tool_name))
        assert allowed_flags == [False, True]
        assert not scope.allows(AWS, "count_emails")

    def test_a_level_that_names_a_tool_the_level_above_does_not_allow_gets_nothing_extra(self):
        scope = ToolScope.of(
            {"tools": [f"{DYN}.customer_orders"]},
            {"tools": [f"{DYN}.order_status", f"{DYN}.customer_orders"]},
        )
        assert scope.allows(DYN, "customer_orders") and not scope.allows(DYN, "order_status")


class TestToolLimit:
    def test_it_is_read_from_the_tools_object_of_a_level(self):
        limit = ToolLimit.of({"servers": [DYN], "tools": ["a", f"{AWS}.b"]})
        assert limit.servers == frozenset({DYN}) and limit.tools == frozenset({"a", f"{AWS}.b"})

    def test_a_level_with_neither_part_allows_nothing(self):
        assert not ToolLimit.of({}).allows(DYN, "customer_orders")

    def test_may_use_a_server_when_it_is_named_or_a_tool_could_be_its_own(self):
        assert ToolLimit.of({"servers": [DYN]}).may_use(DYN) and not ToolLimit.of({"servers": [DYN]}).may_use(AWS)
        assert ToolLimit.of({"tools": [f"{DYN}.a"]}).may_use(DYN) and not ToolLimit.of({"tools": [f"{DYN}.a"]}).may_use(AWS)
        assert ToolLimit.of({"tools": ["bare_name"]}).may_use(AWS)             # a bare name may belong to any server

    @pytest.mark.parametrize(
        "definition",
        [{"servers": DYN}, {"tools": "a"}, {"servers": 3}, {"tools": {"a": 1}}],
    )
    def test_a_part_that_is_not_a_list_of_names_is_refused(self, definition):
        with pytest.raises(InvalidValue, match="must be a list of names"):
            ToolLimit.of(definition)

    @pytest.mark.parametrize(
        "definition",
        [{"servers": [""]}, {"tools": ["a", " "]}, {"servers": [3]}],
    )
    def test_a_name_that_is_blank_or_not_text_is_refused(self, definition):
        with pytest.raises(InvalidValue, match="not blank"):
            ToolLimit.of(definition)

    def test_a_key_other_than_servers_and_tools_is_refused(self):
        with pytest.raises(InvalidValue, match="'server'"):
            ToolLimit.of({"server": [DYN]})

    @pytest.mark.parametrize("tool_limit_value", ["dynamics", ["a"], 3, True])
    def test_what_a_file_writes_under_tools_must_be_an_object(self, tool_limit_value):
        with pytest.raises(InvalidValue, match="must be an object"):
            ToolLimit.from_value(tool_limit_value)
        assert ToolLimit.from_value({"servers": [DYN]}) == ToolLimit.of({"servers": [DYN]})

    def test_it_is_written_as_a_file_writes_it(self):
        assert ToolLimit.of({"servers": [DYN]}).to_dict() == {"servers": [DYN]}
        assert ToolLimit.of({"tools": ["a"]}).to_dict() == {"tools": ["a"]}
        assert ToolLimit.of({
            "servers": [DYN, AWS],
            "tools": ["b", "a"],
        }).to_dict() == {
            "servers": sorted([DYN, AWS]),
            "tools": ["a", "b"],
        }
        assert ToolLimit.of({}).to_dict() == {"servers": []}                          # no tool at all stays written
        for limit in (
            ToolLimit.of({"servers": [DYN]}),
            ToolLimit.of({"tools": ["a"]}),
            ToolLimit(),
            ToolLimit.of({"servers": ["s"], "tools": ["a"]}),
        ):
            assert ToolLimit.of(limit.to_dict()) == limit

    def test_it_is_immutable_and_compares_by_value(self):
        assert ToolLimit.of({"servers": [DYN]}) == ToolLimit.of({"servers": [DYN]})
        with pytest.raises(dataclasses.FrozenInstanceError):
            ToolLimit().servers = frozenset()

    def test_a_scope_is_made_of_limits_only(self):
        with pytest.raises(InvalidValue, match="made of tool limits"):
            ToolScope(({"servers": [DYN]},))
        assert ToolScope((ToolLimit.of({"servers": [DYN]}),)).allows(DYN, "x")


class TestToolOutcome:
    def test_the_outcomes_are_the_ones_the_old_code_listed_in_the_same_order(self):
        assert [outcome.value for outcome in ToolOutcome] == [
            "ok",
            "timeout",
            "input",
            "not_found",
            "retry_later",
            "source_problem",
            "internal",
            "transport",
            "job_done",
            "job_running",
            "job_cancelled",
            "job_unknown_shape",
        ]

    def test_anything_else_is_refused(self):
        with pytest.raises(InvalidValue, match="job_unknown_shape"):
            ToolOutcome.of("exploded")


class TestToolCallRecord:
    def test_it_is_made_from_plain_values(self):
        record = ToolCallRecord.of("customer_card", "ok", 120, 1, 10, 130)
        assert record.tool == "customer_card" and record.outcome is ToolOutcome.OK and (
            record.duration_ms,
            record.attempts,
        ) == (
            120,
            1,
        )

    def test_it_gives_the_dictionary_of_the_old_record_and_never_the_arguments_or_the_answer(self):
        assert ToolCallRecord.of("customer_card", "timeout", 30000, 2, 1, 2).to_dict() == {
            "tool": "customer_card",
            "outcome": "timeout",
            "duration_ms": 30000,
            "attempts": 2,
        }

    def test_no_attempt_means_no_call_was_made(self):
        assert ToolCallRecord.of("ghost", "not_found", 0, attempts=0).attempts == 0

    @pytest.mark.parametrize("tool", ["", "  ", None, 3])
    def test_a_blank_tool_is_refused(self, tool):
        with pytest.raises(InvalidValue, match="name of the tool"):
            ToolCallRecord.of(tool, "ok", 1)

    def test_an_outcome_that_is_not_one_is_refused(self):
        with pytest.raises(InvalidValue):
            ToolCallRecord.of("t", "exploded", 1)
        with pytest.raises(InvalidValue, match="must be a ToolOutcome"):
            ToolCallRecord("t", "ok", 1)

    @pytest.mark.parametrize("name", ["duration_ms", "attempts", "started_ns", "ended_ns"])
    @pytest.mark.parametrize("number_value", [-1, 1.5, True, "1", None])
    def test_a_number_that_is_negative_or_not_whole_is_refused(self, name, number_value):
        numbers = {"duration_ms": 1, "attempts": 1, "started_ns": 0, "ended_ns": 0}
        numbers[name] = number_value
        with pytest.raises(InvalidValue, match=name):
            ToolCallRecord.of("t", "ok", **numbers)

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            ToolCallRecord.of("t", "ok", 1).tool = "other"


class TestToolWaitBudget:
    def test_it_starts_with_all_its_seconds(self):
        assert ToolWaitBudget(60).remaining() == 60 and ToolWaitBudget(60).spent == 0

    def test_spending_gives_a_new_budget_and_leaves_the_old_one(self):
        budget = ToolWaitBudget(60)
        after = budget.after_spending(25).after_spending(10)
        assert after.remaining() == 25 and after.spent == 35 and budget.remaining() == 60

    def test_it_never_goes_below_zero(self):
        assert ToolWaitBudget(10).after_spending(99).remaining() == 0.0

    @pytest.mark.parametrize(
        "seconds",
        [-5, float("nan"), float("inf"), float("-inf"), True, "3", None],
    )
    def test_a_time_that_is_negative_or_not_a_finite_number_spends_nothing(self, seconds):
        assert ToolWaitBudget(10).after_spending(seconds).remaining() == 10

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"seconds": -1},
            {"seconds": float("nan")},
            {"seconds": float("inf")},
            {"seconds": True},
            {"seconds": "9"},
            {"seconds": 5, "spent": -1},
        ],
    )
    def test_a_wrong_number_is_refused(self, kwargs):
        with pytest.raises(InvalidValue):
            ToolWaitBudget(**kwargs)

    def test_a_budget_of_zero_has_nothing_to_wait(self):
        assert ToolWaitBudget(0).remaining() == 0 and math.isclose(
            ToolWaitBudget(0.5).after_spending(0.25).remaining(),
            0.25,
        )

    def test_it_is_immutable(self):
        with pytest.raises(dataclasses.FrozenInstanceError):
            ToolWaitBudget(10).spent = 5


class TestToolFailures:
    def test_it_starts_with_no_failure_and_no_call(self):
        failures = ToolFailures()
        assert failures.final is False and failures.calls == []

    def test_it_learns_that_a_call_failed_for_good_and_which_calls_were_made(self):
        failures = ToolFailures()
        first, second = ToolCallRecord.of("a", "ok", 5), ToolCallRecord.of("b", "timeout", 30000, 2)
        failures.add_call(first)
        failures.add_call(second)
        failures.report_final()
        assert failures.final is True and failures.calls == [first, second]

    def test_two_of_them_do_not_share_their_calls(self):
        first, second = ToolFailures(), ToolFailures()
        first.add_call(ToolCallRecord.of("a", "ok", 1))
        assert second.calls == []


class TestDirectCall:
    def test_it_is_a_tool_and_its_arguments(self):
        call = DirectCall.of("customer_card", {"customer": "CL-1001"})
        assert call.tool.value == "customer_card" and call.arguments == {"customer": "CL-1001"}

    def test_it_keeps_its_own_copy_of_the_arguments(self):
        source = {"a": 1}
        call = DirectCall.of("t", source)
        source["a"] = 2
        assert call.arguments == {"a": 1}

    def test_two_calls_with_the_same_tool_and_arguments_are_equal(self):
        assert DirectCall.of(
            "t",
            {"a": 1},
        ) == DirectCall.of(
            "t",
            {"a": 1},
        ) and DirectCall.of(
            "t",
            {"a": 1},
        ) != DirectCall.of(
            "t",
            {"a": 2},
        )

    @pytest.mark.parametrize("tool", ["", "  ", None])
    def test_a_blank_tool_is_refused(self, tool):
        with pytest.raises(InvalidValue, match="tool name"):
            DirectCall.of(tool, {"a": 1})

    @pytest.mark.parametrize("arguments", [None, "a=1", ["a"]])
    def test_arguments_that_are_not_an_object_are_refused(self, arguments):
        with pytest.raises(InvalidValue, match="must be an object"):
            DirectCall.of("t", arguments)
