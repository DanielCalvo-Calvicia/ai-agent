"""T-10.4: the records of one message (the cases of `old/tests/test_metrics_and_hash.py`, `test_usage_report.py` and `test_duration_ms.py` about the records)."""
import threading

import pytest

from engine.application.dtos.outbound.tools import ToolCallRecord
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from engine.application.services.usage.usage_report import UsageReport
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from engine.domain.base_objects.model_set.value_objects.model_price import ModelPrice
from tests.application.fakes import FakeIds, RecordingUsageReporter

PRICES = PriceList({"priced": ModelPrice(1.0, 2.0), "cheap": ModelPrice(0.5, 1.0)})


class _Log:
    lines: list

    def __init__(self):
        self.lines = []

    def __call__(self, record):
        self.lines.append(record)


def _metrics(reporter=None, prices=PRICES, ids=None):
    log = _Log()
    metrics = MessageMetrics(
        ids or FakeIds(),
        prices,
        log,
        UsageReport(reporter),
    )
    return metrics, log


def _record(metrics, step="project_manager", model="priced", prompt=10, completion=5, total=15, phase_id=2, **extra):
    return metrics.record(phase_id, step, model, prompt, completion, total, **extra)


def test_a_record_carries_what_the_message_runs():
    metrics, _ = _metrics()
    metrics.begin_message(
        "trace-x",
        "session-1",
        "hello",
        profile="special",
        flow="special",
        client="brain",
        profile_hash="ab" * 32,
    )
    request_id = _record(metrics, action_id="a1", duration_ms=120)
    (record,) = metrics.request_log
    assert request_id == record.request_id == "req-1"
    assert (
        record.profile,
        record.flow,
        record.client,
        record.profile_hash,
    ) == (
        "special",
        "special",
        "brain",
        "ab" * 32,
    )
    assert (
        record.phase_id,
        record.phase_name,
        record.model,
        record.action_id,
        record.duration_ms,
    ) == (
        2,
        "project_manager",
        "priced",
        "a1",
        120,
    )
    assert (record.prompt_tokens, record.completion_tokens, record.total_tokens) == (10, 5, 15)


def test_a_message_with_no_trace_id_gets_one_from_the_ids_port_and_a_given_one_is_kept():
    metrics, _ = _metrics()
    metrics.begin_message(None, "s")
    assert metrics.trace_id == "trace-1"
    metrics.begin_message("given", "s")
    assert metrics.trace_id == "given"


def test_the_cost_is_from_the_price_of_the_model_and_none_when_it_has_none():
    metrics, _ = _metrics()
    _record(
        metrics,
        model="priced",
        prompt=1_000_000,
        completion=500_000,
        total=1_700_000,
    )       # the thinking is billed as output: 700,000 tokens
    _record(metrics, model="unknown")
    first, second = metrics.request_log
    assert float(first.cost_usd) == pytest.approx(1.0 + 0.7 * 2.0) and second.cost_usd is None


def test_the_cost_of_the_message_is_the_sum_of_the_calls_that_have_a_price_and_none_when_none_has():
    metrics, _ = _metrics()
    assert metrics.message_cost() is None
    _record(metrics, model="unknown")
    assert metrics.message_cost() is None
    _record(metrics, model="priced", prompt=1_000_000, completion=1_000_000, total=2_000_000)
    _record(metrics, model="cheap", prompt=2_000_000, completion=0, total=2_000_000)
    assert float(metrics.message_cost()) == pytest.approx(3.0 + 1.0)


def test_the_totals_of_the_message():
    metrics, _ = _metrics()
    metrics.begin_message("t", "s", profile="p", flow="f", client="c")
    _record(metrics, step="a", model="priced", prompt=10, completion=5, total=15)
    _record(metrics, step="a", model="cheap", prompt=20, completion=5, total=25)
    _record(metrics, step="b", model="priced", prompt=1, completion=1, total=2)
    assert (
        metrics.totals().prompt,
        metrics.totals().completion,
        metrics.totals().total,
        metrics.totals().requests,
    ) == (
        31,
        11,
        42,
        3,
    )


def test_the_totals_of_an_empty_message_are_zero():
    metrics, _ = _metrics()
    assert metrics.totals().total == 0 and metrics.totals().requests == 0 and metrics.request_log == [] and metrics.tool_calls == []


def test_every_call_is_logged_once_and_a_tool_call_is_recorded_with_its_report():
    reporter = RecordingUsageReporter()
    metrics, log = _metrics(reporter)
    metrics.begin_message("t", "s", "the user said this")
    _record(metrics)
    metrics.record_tool_call(ToolCallRecord.of("customer_card", "ok", 12, started_ns=5, ended_ns=9))
    assert len(log.lines) == 1 and [tool_call.tool for tool_call in metrics.tool_calls] == ["customer_card"]
    call, trace, session, details = reporter.tool_reports[0]
    assert (
        trace,
        session,
        details.started_ns,
        details.ended_ns,
        details.input_text,
        details.output_text,
    ) == (
        "t",
        "s",
        5,
        9,
        None,
        None,
    )


def test_the_usage_report_gets_the_texts_and_what_the_message_runs():
    reporter = RecordingUsageReporter()
    metrics, _ = _metrics(reporter)
    metrics.begin_message("t", "s", "hello", profile="p", flow="f", client="c", profile_hash="h")
    _record(metrics, input_text="sent", output_text="answered", started_ns=1, ended_ns=2)
    record, trace, session, details = reporter.reports[0]
    assert (trace, session, record.model) == ("t", "s", "priced")
    assert (
        details.message,
        details.input_text,
        details.output_text,
        details.started_ns,
        details.ended_ns,
    ) == (
        "hello",
        "sent",
        "answered",
        1,
        2,
    )
    assert (
        details.profile,
        details.flow,
        details.client,
        details.profile_hash,
    ) == (
        "p",
        "f",
        "c",
        "h",
    )


def test_a_reporter_that_fails_never_breaks_a_call():
    metrics, _ = _metrics(RecordingUsageReporter(fail=True))
    _record(metrics)
    metrics.record_tool_call(ToolCallRecord.of("t", "ok", 1))
    assert len(metrics.request_log) == 1 and len(metrics.tool_calls) == 1


def test_without_a_reporter_nothing_is_reported_and_nothing_fails():
    metrics, _ = _metrics(None)
    _record(metrics)
    assert len(metrics.request_log) == 1


def test_the_records_returned_are_copies():
    metrics, _ = _metrics()
    _record(metrics)
    metrics.request_log.clear()
    metrics.tool_calls.clear()
    assert len(metrics.request_log) == 1


def test_the_actions_of_a_step_may_record_from_many_threads_and_none_is_lost():
    metrics, _ = _metrics()
    def work():
        for _ in range(25):
            _record(metrics)
    threads = [threading.Thread(target=work) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    records = metrics.request_log
    assert len(records) == 200 and len({record.request_id for record in records}) == 200 and metrics.totals().requests == 200
