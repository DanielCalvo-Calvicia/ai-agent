"""T-10.3: every fake implements its port (an abstract method it forgot would stop it from being built) and does what a test needs of it."""
import random
from datetime import timezone

import pytest

from engine.application.dtos.outbound.config import ConfigError
from engine.application.dtos.outbound.tools import ToolAnswer, ToolCallRecord, ToolDefinition
from tests.application.fakes import (FakeClock, FakeConfigSource, FakeIds, FakeMcpTools, FakeRandom, FakeResources, FakeSettings, FakeToolActivity,
                                     RecordingUsageReporter, ScriptedLLM)


def test_the_settings_can_change_while_the_code_runs():
    settings = FakeSettings({"A": "1"})
    assert settings.get("A") == "1" and settings.get("B") is None
    settings.set("A", "2")
    settings.set("B", "x")
    settings.set("A", None)
    assert settings.get("A") is None and settings.get("B") == "x"


def test_the_clock_moves_only_when_told_and_a_sleep_takes_no_real_time():
    clock = FakeClock()
    first = clock.now()
    clock.sleep(2.0)
    clock.advance(1.0)
    assert clock.sleeps == [2.0] and clock.monotonic() == 3.0 and (clock.now() - first).total_seconds() == 3.0
    assert clock.now().tzinfo is not None and clock.now().astimezone(timezone.utc).tzinfo is not None
    assert clock.time_ns() > 0


def test_the_ids_are_predictable_and_do_not_share_a_counter():
    ids = FakeIds()
    assert [
        ids.new_session_id(),
        ids.new_session_id(),
        ids.new_pause_id(),
        ids.new_trace_id(),
        ids.new_request_id(),
    ] == [
        "session-1",
        "session-2",
        "pause-1",
        "trace-1",
        "req-1",
    ]


def test_the_random_generator_is_seeded():
    fake = FakeRandom(default_seed=5)
    assert fake.generator().random() == random.Random(5).random()
    assert fake.generator(9).random() == random.Random(9).random()
    assert fake.seeds == [None, 9]


def test_the_resources_read_text_and_json():
    resources = FakeResources({
        "prompts/a.txt": "hello",
        "prompts/b.txt": "x",
        "prompts/sub/c.txt": "y",
        "schema/s.json": {"a": 1},
    })
    assert resources.read_text("prompts/a.txt") == "hello" and resources.read_json("schema/s.json") == {"a": 1}
    with pytest.raises(FileNotFoundError):
        resources.read_text("prompts/missing.txt")


def test_the_scripted_model_answers_in_order_and_raises_what_it_is_told_to():
    from engine.application.dtos.outbound.llm import GenericResponse
    answer = GenericResponse(text="hi")
    llm = ScriptedLLM(
        RuntimeError("down"),
        answer,
    )
    with pytest.raises(RuntimeError):
        llm.ask("first")
    assert llm.ask(
        "second",
        tools=None,
    ) is answer and llm.requests == [
        "first",
        "second",
    ] and llm.is_available()
    with pytest.raises(AssertionError):
        llm.ask("third")


def test_the_fake_mcp_tools_list_call_and_refuse():
    tool = ToolDefinition.of("customer_card", "d", {"type": "object"}, read_only=True)
    tools = FakeMcpTools(
        {"dynamics": [tool]},
        {"customer_card": ToolAnswer.success("ok")},
    )
    assert tools.list_tools("dynamics") == [tool] and tools.list_tools("other") == []
    assert tools.call_tool(
        "customer_card",
        {"c": 1},
    ).text == "ok" and tools.calls[0][0] == "customer_card"
    with pytest.raises(NotImplementedError):
        tools.call_tool("unknown", {})


def test_the_usage_reporter_keeps_what_it_gets_and_can_fail_on_purpose():
    reporter = RecordingUsageReporter()
    call = ToolCallRecord.of("t", "ok", 5)
    reporter.report_tool_call(call, "trace", "session")
    assert reporter.tool_reports == [(call, "trace", "session", None)]
    with pytest.raises(RuntimeError):
        RecordingUsageReporter(fail=True).report_tool_call(call, "t", "s")


def test_the_tool_activity_spends_its_budget():
    activity = FakeToolActivity(budget=10)
    activity.spend_wait_seconds(4)
    activity.spend_wait_seconds(-3)
    activity.report_final_failure()
    assert activity.remaining_wait_seconds() == 6 and activity.final_failures == 1
    assert FakeToolActivity().remaining_wait_seconds() is None


def test_the_config_source_gives_loaded_by_kind_and_a_prompt_or_a_config_error():
    source = FakeConfigSource(
        {"profiles": {"a": {"x": 1}}},
        {"flows": {"bad": "wrong"}},
        {"prompts/a.txt": "text"},
    )
    assert source.load_profiles().items == {"a": {"x": 1}} and source.load_flows().errors == {"bad": "wrong"}
    assert source.load_prompt("prompts/a.txt") == "text" and source.load_mcp_servers().items == {}
    with pytest.raises(ConfigError):
        source.load_prompt("prompts/missing.txt")
