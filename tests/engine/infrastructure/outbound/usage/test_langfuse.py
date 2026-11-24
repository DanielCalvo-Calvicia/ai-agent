"""T-10.12: the usage reported to Langfuse (the cases of `old/tests/test_usage_report.py` about the events), with no network."""
import json
import re

import pytest

from engine.application.dtos.outbound.tools import ToolCallRecord
from engine.application.dtos.outbound.usage import CallDetails, RequestRecord
from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.infrastructure.outbound.usage import langfuse
from engine.infrastructure.outbound.usage.langfuse import LangfuseUsageReporter
from tests.application.fakes import FakeSettings


def _reporter():
    return LangfuseUsageReporter("pk", "sk", "https://langfuse.example/", background=False)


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


def _attrs(span):
    return {attribute["key"]: attribute["value"] for attribute in span["attributes"]}


def _spans(payload):
    return payload["resourceSpans"][0]["scopeSpans"][0]["spans"]


def test_the_first_call_of_a_message_makes_the_root_span_then_one_generation_for_each_call():
    reporter = _reporter()
    first = _spans(reporter.payload(
        _record(),
        "trace-1",
        "s1",
        _details(),
    ))
    second = _spans(reporter.payload(
        _record(request_id="000000000002", phase_name="draft_writer"),
        "trace-1",
        "s1",
        _details(),
    ))
    assert len(first) == 2 and len(second) == 1 and first[0].get("parentSpanId") is None and first[1]["parentSpanId"] == first[0]["spanId"] and second[0]["parentSpanId"] == first[0]["spanId"]


def test_the_ids_are_hex_of_the_size_opentelemetry_needs_and_the_same_text_gives_the_same_id():
    spans = _spans(_reporter().payload(
        _record(),
        "trace-with-dashes",
        "s1",
        _details(),
    ))
    assert re.fullmatch(
        "[0-9a-f]{32}",
        spans[0]["traceId"],
    ) and re.fullmatch(
        "[0-9a-f]{16}",
        spans[0]["spanId"],
    ) and spans[0]["traceId"] == spans[1]["traceId"]
    assert _spans(_reporter().payload(
        _record(),
        "trace-with-dashes",
        "s1",
        _details(),
    ))[0]["traceId"] == spans[0]["traceId"]


def test_a_uuid_request_id_becomes_a_json_safe_trace_id():
    assert _spans(_reporter().payload(
        _record(),
        "12345678-1234-5678-1234-567812345678",
        "s",
        _details(),
    ))[0]["traceId"] == "12345678123456781234567812345678"


def test_a_generation_carries_the_model_the_tokens_with_the_thinking_and_the_cost():
    generation = _attrs(_spans(_reporter().payload(
        _record(),
        "t",
        "s1",
        _details(),
    ))[-1])
    assert generation["gen_ai.request.model"]["stringValue"] == "m" and generation["langfuse.observation.type"]["stringValue"] == "generation"
    assert json.loads(generation["langfuse.observation.usage_details"]["stringValue"]) == {
        "input": 100,
        "output": 80,
        "total": 180,
    }
    assert generation["langfuse.observation.metadata.thinking_tokens"]["stringValue"] == "40" and generation["langfuse.observation.metadata.answered_tokens"]["stringValue"] == "40"
    assert json.loads(generation["langfuse.observation.cost_details"]["stringValue"]) == {"total": 0.5}


def test_a_call_with_no_price_is_sent_without_a_cost():
    assert "langfuse.observation.cost_details" not in _attrs(_spans(_reporter().payload(
        _record(cost_usd=None),
        "t",
        "s",
        _details(),
    ))[-1])


def test_the_trace_is_named_after_what_the_user_asked_and_a_long_question_gives_a_short_name():
    spans = _spans(_reporter().payload(
        _record(),
        "t",
        "s",
        _details(),
    ))
    assert spans[0]["name"] == "what is the stock of C1?" and spans[1]["name"] == "project_manager"
    long = _spans(_reporter().payload(
        _record(),
        "t2",
        "s",
        _details(message="word " * 100),
    ))[0]["name"]
    assert len(long) <= 120 and long.endswith("\u2026")
    assert _spans(_reporter().payload(
        _record(),
        "t3",
        "s",
        _details(message=""),
    ))[0]["name"] == "user message"


def test_the_generation_carries_what_was_sent_and_what_came_back_and_the_action_in_its_name():
    generation = _spans(_reporter().payload(
        _record(action_id="a1"),
        "t",
        "s",
        _details(),
    ))[-1]
    attributes = _attrs(generation)
    assert attributes["langfuse.observation.input"]["stringValue"] == "sent" and attributes["langfuse.observation.output"]["stringValue"] == "answered" and generation["name"] == "project_manager (a1)"


def test_without_details_nothing_of_the_texts_is_sent():
    attributes = _attrs(_spans(_reporter().payload(
        _record(),
        "t",
        "s",
        None,
    ))[-1])
    assert "langfuse.observation.input" not in attributes and "langfuse.observation.output" not in attributes


def test_the_trace_is_tagged_with_the_profile_the_flow_the_client_and_a_short_hash_and_never_a_token():
    root = _attrs(_spans(_reporter().payload(
        _record(),
        "t",
        "s",
        _details(),
    ))[0])
    tags = [tag_value["stringValue"] for tag_value in root["langfuse.trace.tags"]["arrayValue"]["values"]]
    assert tags == ["profile:special", "flow:special", "client:brain", "hash:0123456789ab"]


def test_a_tool_call_is_a_span_with_the_outcome_and_the_duration_and_no_input_and_no_output():
    reporter = _reporter()
    call = ToolCallRecord.of("customer_orders", "ok", 120, 2, 5000, 9000)
    spans = _spans(reporter.tool_call_payload(
        call,
        "t",
        "s",
        _details(),
    ))
    span = spans[-1]
    attributes = _attrs(span)
    assert span["name"] == "customer_orders" and attributes["langfuse.observation.metadata.outcome"]["stringValue"] == "ok" and attributes["langfuse.observation.metadata.duration_ms"]["stringValue"] == "120"
    assert attributes["langfuse.observation.metadata.attempts"]["stringValue"] == "2" and "langfuse.observation.input" not in attributes and "langfuse.observation.output" not in attributes
    assert "langfuse.observation.level" not in attributes and len(spans) == 2


def test_a_tool_call_that_failed_is_marked_as_an_error():
    attributes = _attrs(_spans(_reporter().tool_call_payload(
        ToolCallRecord.of("t", "timeout", 1),
        "t",
        "s",
        _details(),
    ))[-1])
    assert attributes["langfuse.observation.level"]["stringValue"] == "ERROR"
    attributes = _attrs(_spans(_reporter().tool_call_payload(
        ToolCallRecord.of("t", "job_done", 1),
        "t",
        "s",
        _details(),
    ))[-1])
    assert "langfuse.observation.level" not in attributes


def test_without_keys_there_is_no_reporter_and_with_keys_the_host_defaults_to_the_cloud():
    assert LangfuseUsageReporter.from_settings(FakeSettings()) is None and LangfuseUsageReporter.from_settings(FakeSettings({"LANGFUSE_PUBLIC_KEY": "p"})) is None
    reporter = LangfuseUsageReporter.from_settings(FakeSettings({
        "LANGFUSE_PUBLIC_KEY": "p",
        "LANGFUSE_SECRET_KEY": "s",
    }))
    assert reporter.url == "https://cloud.langfuse.com/api/public/otel/v1/traces"
    assert LangfuseUsageReporter.from_settings(FakeSettings({
        "LANGFUSE_PUBLIC_KEY": "p",
        "LANGFUSE_SECRET_KEY": "s",
        "LANGFUSE_HOST": "https://eu.example",
    })).url.startswith("https://eu.example/api")


def test_it_goes_to_the_otel_endpoint_with_the_realtime_header_and_basic_authorization(monkeypatch):
    sent = []

    class _Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"{}"

    def fake_urlopen(request, timeout):
        sent.append(request)
        return _Response()

    monkeypatch.setattr(langfuse.urllib.request, "urlopen", fake_urlopen)
    reporter = _reporter()
    reporter.send({"resourceSpans": []})
    request = sent[0]
    assert request.full_url == "https://langfuse.example/api/public/otel/v1/traces" and request.get_method() == "POST"
    assert request.headers["X-langfuse-ingestion-version"] == "4" and request.headers["Authorization"].startswith("Basic ") and json.loads(request.data) == {"resourceSpans": []}


def test_a_report_is_queued_and_a_failure_to_queue_or_to_send_never_raises(monkeypatch):
    reporter = _reporter()
    reporter.report(
        _record(),
        "t",
        "s",
        _details(),
    )
    reporter.report_tool_call(
        ToolCallRecord.of("t", "ok", 1),
        "t",
        "s",
        _details(),
    )
    assert reporter.queue.qsize() == 2
    def fail_to_build_payload(*arguments, **keyword_arguments):
        raise RuntimeError("boom")

    monkeypatch.setattr(reporter, "payload", fail_to_build_payload)
    reporter.report(
        _record(),
        "t",
        "s",
        _details(),
    )
    assert reporter.queue.qsize() == 2


def test_the_worker_drops_a_payload_it_cannot_send_and_keeps_working(monkeypatch):
    reporter = _reporter()
    def fail_to_send(payload):
        raise OSError("network down")

    monkeypatch.setattr(
        reporter,
        "send",
        fail_to_send,
    )
    reporter.queue.put({"a": 1})
    reporter.queue.put({"b": 2})
    import threading
    thread = threading.Thread(target=reporter._worker, daemon=True)
    thread.start()
    assert reporter.flush(timeout=5) is True
