"""The Langfuse reporter that sends through the vendored `telemetry` library: what reaches the AI sink for a model call and a tool call, with no network."""
import pytest

telemetry = pytest.importorskip("telemetry")

from engine.application.dtos.outbound.tools import ToolCallRecord
from engine.application.dtos.outbound.usage import CallDetails, MessageEnd, RequestRecord
from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.infrastructure.outbound.usage import telemetry_langfuse
from engine.infrastructure.outbound.usage.telemetry_langfuse import TelemetryUsageReporter


class FakeAiSink:
    """An AI sink that keeps every event it receives and accepts all of them."""

    events: list

    def __init__(self):
        self.events = []

    def send(self, events):
        for event in events:
            self.events.append(event)
        accepted_count = len(events)
        return telemetry.SendResult(accepted=accepted_count, dropped=0, failed=0)

    def close(self):
        return None


def _reporter_with_sink():
    sink = FakeAiSink()
    core = telemetry.new(
        telemetry_langfuse.new_config(),
        telemetry.with_ai_telemetry_sink(sink),
    )
    return TelemetryUsageReporter(core), sink


def _record(**changes):
    values = dict(
        request_id="abc123def456",
        phase_id=2,
        phase_name="project_manager",
        model="m",
        prompt_tokens=100,
        completion_tokens=40,
        total_tokens=180,
        profile="special",
        flow="special",
        client="brain",
        profile_hash="0123456789abcdef" * 4,
        cost_usd=CostUsd(0.5),
        duration_ms=10,
    )
    values.update(changes)
    return RequestRecord(**values)


def _details(**changes):
    values = dict(
        message="what is the stock of C1?",
        input_text="sent",
        output_text="answered",
        started_ns=1000,
        ended_ns=2000,
        profile="special",
        flow="special",
        client="brain",
        profile_hash="0123456789abcdef" * 4,
    )
    values.update(changes)
    return CallDetails(**values)


def _report(reporter, trace_id="trace-1", **record_changes):
    record = _record(**record_changes)
    details = _details()
    reporter.report(record, trace_id, "session-1", details)


def _report_tool(reporter, outcome_text="ok"):
    call = ToolCallRecord.of("customer_orders", outcome_text, 5, 1, 7_000, 9_000)
    details = _details()
    reporter.report_tool_call(call, "trace-1", "session-1", details)


def _delivered(reporter, sink):
    reporter.flush(5.0)
    return sink.events


def _types(events):
    return [event.event_type for event in events]


def test_a_call_sends_only_itself_and_never_the_start_of_the_run():
    reporter, sink = _reporter_with_sink()
    _report(reporter, "trace-1")
    _report_tool(reporter)
    events = _delivered(reporter, sink)
    assert _types(events) == ["ai.model.completed", "ai.tool.completed"]
    reporter.close()


def test_the_model_call_carries_the_usage_the_cost_and_the_parent_run():
    reporter, sink = _reporter_with_sink()
    _report(reporter, "trace-1")
    model_event = _delivered(reporter, sink)[-1]
    payload = model_event.data
    assert payload["model"] == "m"
    assert payload["usage"]["input_tokens"] == 100
    assert payload["usage"]["output_tokens"] == 40
    assert payload["usage"]["output_reasoning_tokens"] == 40
    assert payload["usage"]["total_tokens"] == 180
    assert payload["cost"]["total"] == 0.5
    assert payload["parent_execution_id"] == "trace-1"
    reporter.close()


def test_a_call_with_no_cost_sends_no_cost():
    reporter, sink = _reporter_with_sink()
    _report(reporter, cost_usd=None)
    payload = _delivered(reporter, sink)[-1].data
    assert "cost" not in payload or payload["cost"] is None
    reporter.close()


def test_the_session_id_is_the_session_of_the_call_context():
    reporter, sink = _reporter_with_sink()
    _report(reporter, "trace-1")
    events = _delivered(reporter, sink)
    assert {event.context.session_id for event in events} == {"session-1"}
    assert {event.context.execution_id for event in events} == {"trace-1"}
    reporter.close()


def test_a_call_with_no_user_sends_no_user_id():
    reporter, sink = _reporter_with_sink()
    _report(reporter, "trace-1")
    events = _delivered(reporter, sink)
    assert {event.context.user_id for event in events} <= {"", None}
    reporter.close()


def test_a_tool_call_is_an_ai_tool_completed_event_with_its_outcome():
    reporter, sink = _reporter_with_sink()
    _report_tool(reporter)
    events = _delivered(reporter, sink)
    tool_event = events[-1]
    assert tool_event.event_type == "ai.tool.completed"
    assert tool_event.data["tool_name"] == "customer_orders"
    assert tool_event.data["outcome"] == "succeeded"
    reporter.close()


@pytest.mark.parametrize(
    "outcome_text, expected",
    [
        ("ok", "succeeded"),
        ("job_done", "succeeded"),
        ("timeout", "timed_out"),
        ("job_running", "timed_out"),
        ("job_cancelled", "cancelled"),
        ("internal", "failed"),
        ("transport", "failed"),
        ("not_found", "failed"),
    ],
)
def test_the_outcome_of_a_tool_call_maps_to_the_outcome_of_the_library(outcome_text, expected):
    assert telemetry_langfuse._tool_outcome_of(outcome_text) == expected


def test_a_trace_id_that_is_32_lowercase_hex_characters_is_kept_and_any_other_is_hashed():
    kept = "0123456789abcdef" * 2
    assert telemetry_langfuse._hex_id(kept, 32) == kept
    hashed = telemetry_langfuse._hex_id("trace-1", 32)
    assert len(hashed) == 32
    assert hashed != "trace-1"


def test_the_prompt_and_the_answer_are_sent_to_the_sink():
    reporter, sink = _reporter_with_sink()
    _report(reporter, "trace-1")
    payload = _delivered(reporter, sink)[-1].data
    assert payload["prompt"] == "sent"
    assert payload["response"] == "answered"
    reporter.close()


def test_a_report_never_raises_after_the_core_was_closed():
    reporter, sink = _reporter_with_sink()
    reporter.close()
    _report(reporter, "trace-1")
    _report_tool(reporter)


def test_a_report_with_no_details_is_still_sent():
    reporter, sink = _reporter_with_sink()
    record = _record()
    reporter.report(record, "trace-1", "session-1")
    events = _delivered(reporter, sink)
    assert "ai.model.completed" in _types(events)
    reporter.close()


def test_flush_says_true_when_everything_was_sent():
    reporter, sink = _reporter_with_sink()
    _report(reporter, "trace-1")
    assert reporter.flush(5.0) is True
    reporter.close()


def _end(**changes):
    second_request = _record(
        request_id="second",
        prompt_tokens=10,
        completion_tokens=5,
        total_tokens=15,
        cost_usd=CostUsd(0.25),
        duration_ms=1000,
    )
    tool_call = ToolCallRecord.of("customer_orders", "ok", 5, 1, 7_000, 9_000)
    values = dict(
        message="what is the stock of C1?",
        outcome="succeeded",
        duration_ms=2000,
        final_response="Fifty units.",
        user_id="user-42",
        profile="dynamics",
        flow="special",
        client="brain",
        profile_hash="0123456789abcdef" * 4,
        available_tools=("dynamics_microservice.*", "other.tool"),
        requests=(_record(), second_request),
        tool_calls=(tool_call,),
    )
    values.update(changes)
    return MessageEnd(**values)


def test_the_end_of_a_message_closes_the_run_with_the_reply_and_the_totals():
    reporter, sink = _reporter_with_sink()
    _report(reporter, "trace-1")
    message_end = _end()
    reporter.report_message_end(message_end, "trace-1", "session-1")
    events = _delivered(reporter, sink)
    assert _types(events) == ["ai.model.completed", "ai.run.completed"]
    run_data = events[1].data
    assert run_data["outcome"] == "succeeded"
    assert run_data["output"] == "Fifty units."
    assert run_data["name"] == "dynamics#user-42"
    assert run_data["tool_calls"] == 1
    assert run_data["available_tools"] == ["dynamics_microservice.*", "other.tool"]
    assert run_data["usage"]["input_tokens"] == 110
    assert run_data["usage"]["output_tokens"] == 45
    assert run_data["cost"]["total"] == 0.75
    billed_output_tokens = 80 + 5
    assert run_data["tokens_per_second"] == pytest.approx(billed_output_tokens / 1.01)
    assert run_data["input"] == "what is the stock of C1?"
    assert events[1].context.user_id == "user-42"
    assert events[1].occurred_at != events[0].occurred_at
    reporter.close()


def test_a_message_that_made_no_call_still_gets_its_run_and_a_failure_has_its_code():
    reporter, sink = _reporter_with_sink()
    failed_end = _end(
        outcome="failed",
        error_code="PROVIDER_ERROR",
        requests=(),
        tool_calls=(),
        available_tools=(),
    )
    reporter.report_message_end(failed_end, "trace-2", "session-1")
    events = _delivered(reporter, sink)
    assert _types(events) == ["ai.run.completed"]
    run_data = events[0].data
    assert run_data["error"]["code"] == "PROVIDER_ERROR"
    for key in ("usage", "cost", "tokens_per_second", "available_tools"):
        assert key not in run_data
    assert run_data["tool_calls"] == 0
    reporter.close()
