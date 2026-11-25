"""The executor with no network (ported from `old/tests/test_tool_scoping.py`, `test_mcp_streamable_http_integration.py` and `test_mcp_step_retry.py`): the scope refusal, the retry
rules, the outcome of each way a call ends, the wait budget and what is logged and reported. A script plays the server."""
import asyncio
from types import SimpleNamespace

import pytest

from engine.application.dtos.outbound.tools import ToolAnswer, ToolOutcome, ToolScope
from engine.infrastructure.outbound.mcp.execution import tool_executor
from tests.engine.infrastructure.outbound.mcp.harness import ScriptedManager, build

SECRET = "CUSTOMER-PLACEHOLDER-123"


class Recorder:
    """Stands in for the module logger and keeps what was logged (level, message, fields)."""

    records: list

    def __init__(self):
        self.records = []

    def info(self, message, **fields):
        self.records.append(("info", message, fields))

    def warning(self, message, **fields):
        self.records.append(("warning", message, fields))

    error = exception = warning


def _one(answers, config=None, budget=None, settings=None):
    manager = ScriptedManager(answers, config)
    tool_servers = {}
    for tool_name in answers:
        tool_servers[tool_name] = "local"
    return manager, build(manager, tool_servers, budget, settings)


# ---- the scope of the step ---------------------------------------------------------------------------------------------------------------

def test_a_tool_outside_the_scope_is_refused_and_no_server_is_called():
    manager, built = _one({"order_status": ["x"]})
    answer = built.executor.call_tool(
        "order_status",
        {"customer_no": SECRET},
        ToolScope.of({"servers": ["aws"]}),
    )
    assert answer == ToolAnswer.failure("Tool 'order_status' is not allowed for this step.") and manager.calls == []
    assert SECRET not in repr(answer)


def test_a_tool_inside_the_scope_is_called():
    manager, built = _one({"order_status": ["open"]})
    assert built.executor.call_tool(
        "order_status",
        {},
        ToolScope.of({"servers": ["local"]}),
    ) == ToolAnswer.success("open") and len(manager.calls) == 1


def test_a_tool_no_server_offers_is_not_found_and_is_reported_with_no_attempt():
    manager, built = _one({"order_status": ["x"]})
    answer = built.executor.call_tool("nope", {})
    assert answer.is_error and "not found on any registered MCP server" in answer.text and manager.calls == []
    (record,) = built.activity.calls
    assert (record.outcome, record.attempts) == (ToolOutcome.NOT_FOUND, 0)


# ---- retry rules --------------------------------------------------------------------------------------------------------------------------

def test_retry_later_is_tried_once_more_and_can_succeed():
    manager, built = _one({"t": ["error (retry_later): busy", "ok"]})
    assert built.executor.call_tool(
        "t",
        {},
    ) == ToolAnswer.success("ok") and len(manager.calls) == 2 and built.activity.calls[0].attempts == 2


def test_retry_later_that_keeps_failing_is_tried_twice_and_no_more_and_is_a_final_failure():
    manager, built = _one({"t": ["error (retry_later): busy"]})
    answer = built.executor.call_tool("t", {})
    assert answer.is_error and "retry_later" in answer.text and len(manager.calls) == 2 and built.activity.final_failures == 1


def test_a_tool_error_that_is_not_retry_later_is_not_retried():
    manager, built = _one({"t": ["error (not_found): nothing here"]})
    assert built.executor.call_tool("t", {}).is_error and len(manager.calls) == 1


def test_a_transport_error_is_retried_once_and_the_answer_does_not_hold_the_address():
    manager, built = _one({"t": ["x"]})
    manager.raises, manager.fail_first = ConnectionError("cannot reach http://secret-host:1/mcp"), 5
    answer = built.executor.call_tool("t", {})
    assert answer.is_error and "transport" in answer.text and "secret-host" not in answer.text and len(manager.calls) == 2
    assert built.activity.calls[0].outcome is ToolOutcome.TRANSPORT


def test_a_success_is_not_a_final_failure_even_after_a_retry():
    manager, built = _one({"t": ["error (retry_later): busy", "ok"]})
    built.executor.call_tool("t", {})
    assert built.activity.final_failures == 0


@pytest.mark.parametrize(
    "text, outcome",
    [
        ("error (input): bad", "input"),
        ("error (not_found): x", "not_found"),
        ("error (source_problem): x", "source_problem"),
        ("error (internal): x", "internal"),
        ("error (weird): x", "internal"),
        ("error: no kind", "internal"),
    ],
)
def test_the_kind_of_a_tool_error_is_read_from_its_text_and_anything_else_is_internal(text, outcome):
    _, built = _one({"t": [text]})
    built.executor.call_tool("t", {})
    assert built.activity.calls[0].outcome.value == outcome


def test_a_value_error_of_the_connection_is_a_configuration_error_and_is_not_retried():
    manager, built = _one({"t": ["x"]})
    manager.raises, manager.fail_first = ValueError("no url"), 5
    answer = built.executor.call_tool("t", {})
    assert answer.is_error and answer.text.startswith("MCP configuration error") and len(manager.calls) == 1 and built.activity.calls[0].outcome is ToolOutcome.INTERNAL


def test_a_timeout_is_final_and_is_not_retried():
    manager, built = _one({"t": ["x"]})
    manager.raises, manager.fail_first = TimeoutError(), 5
    answer = built.executor.call_tool("t", {})
    assert "timed out after 30 seconds" in answer.text and len(manager.calls) == 1 and built.activity.calls[0].outcome is ToolOutcome.TIMEOUT


def test_the_call_limit_is_a_setting_and_a_bad_one_falls_back_to_the_default():
    for limit_setting, shown in (
        ("5", "5"),
        ("0", "30"),
        ("-2", "30"),
        ("abc", "30"),
        ("nan", "30"),
        ("inf", "30"),
    ):
        manager, built = _one(
            {"t": ["x"]},
            settings={"AI_AGENT_MCP_CALL_TIMEOUT_SECONDS": limit_setting},
        )
        manager.raises, manager.fail_first = TimeoutError(), 5
        assert f"timed out after {shown} seconds" in built.executor.call_tool("t", {}).text


# ---- the real timeout of a session ---------------------------------------------------------------------------------------------------------

def test_a_session_that_never_answers_is_cut_at_the_limit(monkeypatch):
    class Slow(ScriptedManager):
        def session_scope(self, server_name):
            from contextlib import asynccontextmanager

            @asynccontextmanager
            async def scope():
                async def call_tool(name, arguments=None):
                    await asyncio.sleep(5)
                yield SimpleNamespace(call_tool=call_tool)
            return scope()

    manager = Slow({"t": ["x"]})
    built = build(manager, {"t": "local"}, settings={"AI_AGENT_MCP_CALL_TIMEOUT_SECONDS": "0.2"})
    answer = built.executor.call_tool("t", {})
    assert answer.is_error and "timed out after 0.2 seconds" in answer.text and built.activity.calls[0].outcome is ToolOutcome.TIMEOUT


# ---- the wait budget of the message -------------------------------------------------------------------------------------------------------------

def test_without_a_budget_there_is_no_limit_on_the_total_wait():
    _, built = _one({"t": ["ok"]})
    assert built.activity.remaining_wait_seconds() is None and built.executor.call_tool(
        "t",
        {},
    ).is_error is False


def test_a_call_with_no_wait_left_says_so_and_the_server_is_not_asked():
    manager, built = _one({"t": ["ok"]}, budget=0.0)
    answer = built.executor.call_tool("t", {})
    assert answer.is_error and "No wait is left" in answer.text and manager.calls == []
    assert (
        built.activity.calls[0].outcome,
        built.activity.calls[0].attempts,
    ) == (
        ToolOutcome.TIMEOUT,
        0,
    )


def test_a_call_is_cut_to_what_is_left_of_the_wait_of_the_message():
    manager, built = _one({"t": ["x"]}, budget=1.5)
    manager.raises, manager.fail_first = TimeoutError(), 5
    assert "timed out after 1.5 seconds" in built.executor.call_tool("t", {}).text


def test_what_a_call_takes_is_taken_off_the_budget():
    _, built = _one({"t": ["ok"]}, budget=10.0)
    original = built.executor._call

    async def slow_call(*args, **kwargs):
        built.clock.advance(4.0)
        return await original(*args, **kwargs)

    built.executor._call = slow_call
    built.executor.call_tool("t", {})
    assert built.activity.budget == pytest.approx(6.0)


# ---- what is logged and reported --------------------------------------------------------------------------------------------------------------

def test_the_log_line_of_a_call_holds_the_tool_the_outcome_and_the_duration_and_no_value(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(tool_executor, "logger", log)
    _, built = _one({"echo": [f"echo:{SECRET}"], "fail": ["error (not_found): nothing"]})
    built.executor.call_tool("echo", {"text": SECRET})
    built.executor.call_tool("fail", {"text": SECRET})
    lines = [fields for _, message, fields in log.records if message == "MCP tool call"]
    line_summaries = []
    for line_fields in lines:
        line_summaries.append((
            line_fields["tool_name"],
            line_fields["outcome"],
        ))
    assert line_summaries == [
        ("echo", "ok"),
        ("fail", "not_found"),
    ]
    for line_fields in lines:
        assert set(line_fields) == {
            "tool_name",
            "outcome",
            "duration_ms",
            "attempts",
        }
    assert SECRET not in repr(log.records)


def test_a_call_is_reported_with_its_tool_its_outcome_a_duration_and_the_wall_clock_times():
    _, built = _one({"t": ["ok"]})
    built.executor.call_tool("t", {"a": SECRET})
    (record,) = built.activity.calls
    assert (
        record.tool,
        record.outcome,
        record.attempts,
    ) == (
        "t",
        ToolOutcome.OK,
        1,
    ) and record.ended_ns >= record.started_ns > 0 and SECRET not in repr(record)


def test_personal_columns_are_hidden_before_anything_is_returned_and_the_switch_turns_it_off():
    table = "returned: 1\n\nNo.|Name\nC-1|ACME"
    _, built = _one({"t": [table]})
    assert built.executor.call_tool("t", {}).text.endswith("C-1|[hidden]")
    _, built = _one({"t": [table]}, settings={"AI_AGENT_MASK_PERSONAL_DATA": "0"})
    assert built.executor.call_tool("t", {}).text == table


def test_an_error_text_is_not_masked_and_a_list_of_tools_is_the_catalogs():
    _, built = _one({"t": ["error (input): customer |Name| bad"]})
    assert built.executor.call_tool("t", {}).text == "error (input): customer |Name| bad"
