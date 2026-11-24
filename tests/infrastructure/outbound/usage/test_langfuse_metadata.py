"""What a generation and a tool span carry besides their text (the cases of the old `test_parallel_actions.py` and `test_metrics_and_hash.py` about Langfuse; T-10.16): the real start and end of
the call, and the profile, flow, step, client and hash of the run; nothing is invented for a message with no profile."""
from engine.application.dtos.outbound.tools import ToolCallRecord
from tests.engine.infrastructure.outbound.usage.test_langfuse import _attrs, _details, _record, _reporter, _spans


def test_a_generation_starts_and_ends_when_the_call_did():
    generation = _spans(_reporter().payload(
        _record(),
        "t",
        "s",
        _details(started_ns=1_000, ended_ns=3_500),
    ))[-1]
    assert (generation["startTimeUnixNano"], generation["endTimeUnixNano"]) == ("1000", "3500")


def test_a_tool_call_starts_and_ends_when_the_call_did_and_a_call_with_no_end_ends_where_it_began():
    reporter = _reporter()
    span = _spans(reporter.tool_call_payload(
        ToolCallRecord.of("customer_orders", "ok", 5, 1, 7_000, 9_000),
        "t1",
        "s",
        _details(),
    ))[-1]
    assert (span["startTimeUnixNano"], span["endTimeUnixNano"]) == ("7000", "9000")
    open_ended = _spans(reporter.tool_call_payload(
        ToolCallRecord.of("customer_orders", "ok", 5, 1, 7_000, 0),
        "t2",
        "s",
        _details(),
    ))[-1]
    assert open_ended["startTimeUnixNano"] == open_ended["endTimeUnixNano"] == "7000"


def test_every_generation_carries_the_profile_the_flow_the_step_the_client_and_the_whole_hash():
    attributes = _attrs(_spans(_reporter().payload(
        _record(),
        "t",
        "s",
        _details(),
    ))[-1])
    for key, expected_value in (
        ("profile", "special"),
        ("flow", "special"),
        ("step", "project_manager"),
        ("client", "brain"),
        ("profile_hash", "0123456789abcdef" * 4),
    ):
        assert attributes[f"langfuse.observation.metadata.{key}"]["stringValue"] == expected_value, key


def test_a_message_with_no_profile_has_no_tags_and_no_empty_metadata():
    record = _record(profile="", flow="", client="", profile_hash="")
    details = _details(profile="", flow="", client="", profile_hash="")
    spans = _spans(_reporter().payload(record, "t", "s", details))
    assert "langfuse.trace.tags" not in _attrs(spans[0])
    generation = _attrs(spans[-1])
    assert not [key for key in generation if key.endswith((
        "metadata.profile",
        "metadata.flow",
        "metadata.client",
        "metadata.profile_hash",
    ))]
