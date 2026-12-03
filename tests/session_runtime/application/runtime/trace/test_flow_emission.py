"""T-13.4 (ADR-023): what the runner writes into the trace while a flow runs: the steps, the state before and after, the prompt and the model calls with their retries and
fallbacks, the tool calls, and where the flow stopped; and that with the trace off it builds and writes nothing."""
import threading

import pytest

from engine.application.dtos.outbound.tools import ToolAnswer
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord
from session_runtime.application.runtime.flow import step_attempts
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.runtime.trace.tracing_tools import TracingTools
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from session_runtime.infrastructure.outbound.trace.memory_trace_store import MemoryTraceStore
from tests.support.fakes import FakeClock, FakeMcpTools
from tests.support.flow import CONFIRM, CONTRACT, EDITED, READ_TOOL, SAFE, SERVER, TOOL_PLAN, TRIAGE, Run, goal, ok, orders_tools, profile, text

SPECIAL_WITH_TOOLS = dict(tools={"servers": [SERVER]})
TRACE_ID = "t-1"
MODEL_STEP = [
    "step_started",
    "prompt_built",
    "model_call_started",
    "model_call_ended",
    "step_state_written",
    "step_ended",
]
FULL_RUN = [
    ok(**TRIAGE),
    ok(**TOOL_PLAN),
    ok(**SAFE),
    ok(**goal("The order is 1.")),
    ok(**EDITED),
]


def _refuse_to_write_the_state(*arguments, **keywords):
    raise AssertionError("the state was written out with the trace off")


class Overloaded(Exception):
    """A provider that is out of capacity: a 503."""
    status_code = 503


def _traced_run(profile_, *script, **options):
    clock = FakeClock()
    store = MemoryTraceStore(clock, 50, 2_000_000)
    flow_trace = FlowTrace(
        store.begin(TRACE_ID, "s-1", "special"),
        clock,
    )
    run = Run(profile_, *script, trace=flow_trace, **options)
    return store, run, flow_trace


def _events(store):
    return store.events_after(TRACE_ID, 0)["events"]


def _types(events):
    types = []
    for event in events:
        types.append(event["event_type"])
    return types


def _of_type(events, event_type):
    found = []
    for event in events:
        if event["event_type"] == event_type:
            found.append(event)
    return found


# ---- a full message --------------------------------------------------------------------------------------------------------------------------------------------

def test_the_events_of_a_full_special_message_with_a_tool_are_in_the_order_the_flow_ran():
    store, run, _ = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    run.runner.run("what are the orders of C1?")
    events = _events(store)
    expected = (
        MODEL_STEP
        + MODEL_STEP
        + MODEL_STEP
        + [
            "step_started",
            "tool_call_started",
            "tool_call_ended",
            "step_state_written",
            "step_ended",
        ]
        + MODEL_STEP
        + MODEL_STEP
    )
    assert _types(events) == expected
    assert [event["sequence"] for event in events] == list(range(
        1,
        len(events) + 1,
    ))
    started_steps = [event["step"] for event in _of_type(events, "step_started")]
    assert started_steps[:3] == [
        "triage_specialist",
        "project_manager",
        "safety_quality_gatekeeper",
    ] and started_steps[-1] == "editor_in_chief"
    assert {event["attempt"] for event in events} == {1}
    for event in _of_type(events, "step_ended"):
        assert event["data"]["status"] == "ok" and event["data"]["duration_ms"] >= 0


def test_each_step_writes_the_difference_it_made_to_the_state():
    store, run, _ = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    run.runner.run("what are the orders of C1?")
    written = {}
    for event in _of_type(
        _events(store),
        "step_state_written",
    ):
        written[event["step"]] = event["data"]
    assert {
        "intent",
        "user_goal",
        "task_category",
        "next_step",
    } <= set(written["triage_specialist"]["added"])
    assert "actions" in written["project_manager"]["added"] or "actions" in written["project_manager"]["changed"]
    assert "safety_and_validation" in written["safety_quality_gatekeeper"]["added"]
    editor_goal = written["editor_in_chief"]["changed"]["user_goal"]
    assert editor_goal["after"]["agent_response"] == "The final answer."
    assert editor_goal["before"]["agent_response"] == "The order is 1."
    assert editor_goal["after"]["expected_outcome"] == editor_goal["before"]["expected_outcome"] == "the triage outcome"
    assert written["triage_specialist"]["removed"] == {}


def test_a_step_starts_with_the_values_of_the_fields_it_declares_it_reads_and_the_tools_its_scope_allows():
    store, run, _ = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    run.runner.run("what are the orders of C1?")
    started = {}
    for event in _of_type(
        _events(store),
        "step_started",
    ):
        started[event["step"]] = event["data"]
    manager_reads = started["project_manager"]["reads"]
    assert manager_reads != {} and any(read_value is not None for read_value in manager_reads.values())
    assert isinstance(started["project_manager"]["tool_servers"], list)


def test_the_prompt_and_the_raw_answer_of_a_model_call_are_kept_with_the_tokens_and_the_cost_the_metrics_recorded():
    store, run, _ = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    run.runner.run("what are the orders of C1?")
    events = _events(store)
    prompt = _of_type(events, "prompt_built")[0]["data"]
    assert "what are the orders of C1?" in prompt["prompt"] and prompt["schema_name"] and prompt["schema"]
    ended = _of_type(events, "model_call_ended")
    assert len(ended) == len(run.metrics.request_log) == 5
    for event, record in zip(ended, run.metrics.request_log):
        assert event["data"]["request_id"] == record.request_id
        assert (
            event["data"]["prompt_tokens"],
            event["data"]["completion_tokens"],
            event["data"]["total_tokens"],
        ) == (
            record.prompt_tokens,
            record.completion_tokens,
            record.total_tokens,
        )
        assert event["data"]["answered_by"] == record.model and event["data"]["fell_back"] is False and event["data"]["raw_answer"]
    started = _of_type(events, "model_call_started")
    assert [event["node"] for event in started] == [event["node"] for event in ended]
    assert len({event["node"] for event in started}) == 5 and started[0]["node"] == "triage_specialist/1/model/1"
    assert started[0]["data"]["model"] == run.metrics.request_log[0].model


def test_a_tool_call_is_written_with_its_arguments_and_its_full_answer():
    store, run, _ = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    run.runner.run("what are the orders of C1?")
    events = _events(store)
    call_started = _of_type(events, "tool_call_started")[0]
    call_ended = _of_type(events, "tool_call_ended")[0]
    assert call_started["data"] == {"tool": "customer_orders", "arguments": {"customer": "C1"}}
    assert call_started["node"] == call_ended["node"] and call_started["step"] == call_ended["step"]
    assert call_ended["data"]["answer"] == CONTRACT and call_ended["data"]["is_error"] is False
    assert (call_ended["data"]["outcome"], call_ended["data"]["tries"]) == ("ok", 1)


# ---- failures, retries and fallbacks --------------------------------------------------------------------------------------------------------------

def test_a_step_that_fails_stops_the_flow_and_the_steps_after_it_are_skipped():
    store, run, flow_trace = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        RuntimeError("boom"),
        RuntimeError("boom"),
        RuntimeError("boom"),
        tools=orders_tools(),
    )
    with pytest.raises(AgentFailure):
        run.runner.run("what are the orders of C1?")
    events = _events(store)
    types = _types(events)
    assert types[:3] == ["step_started", "prompt_built", "model_call_started"]
    retries = _of_type(events, "model_retry")
    assert [event["data"]["attempt"] for event in retries] == [
        1,
        2,
    ] and retries[0]["data"]["error_type"] == "RuntimeError"
    model_ended = _of_type(events, "model_call_ended")[0]["data"]
    assert model_ended["outcome"] == "failed" and "total_tokens" not in model_ended
    step_ended = _of_type(events, "step_ended")[0]["data"]
    assert step_ended["status"] == "failed" and step_ended["error_type"] == "AgentFailure"
    stopped = _of_type(events, "flow_stopped")
    assert len(stopped) == 1 and stopped[0]["data"]["kind"] == "failure" and stopped[0]["data"]["step"] == "triage_specialist"
    skipped = _of_type(events, "step_skipped")
    assert [event["step"] for event in skipped] == [
        "project_manager",
        "safety_quality_gatekeeper",
        "action_executor",
        "draft_writer",
        "editor_in_chief",
    ]
    assert flow_trace.stopped is True and types.count("step_started") == 1


def test_a_model_that_is_out_of_capacity_is_retried_and_then_replaced_by_a_fallback_model_and_the_trace_says_why():
    store, run, _ = _traced_run(
        profile("identification"),
        Overloaded("busy"),
        Overloaded("busy"),
        Overloaded("busy"),
        ok(**TRIAGE),
    )
    run.runner.run("what is the stock?")
    events = _events(store)
    retries = _of_type(events, "model_retry")
    assert [event["data"]["attempt"] for event in retries] == [1, 2]
    assert retries[0]["data"]["error_type"] == "Overloaded" and retries[0]["data"]["kind"]
    fallback = _of_type(events, "model_fallback")[0]["data"]
    assert fallback["failed"] is False and fallback["fallback_model"] != fallback["chosen_model"]
    ended = _of_type(events, "model_call_ended")[0]["data"]
    assert ended["fell_back"] is True and ended["answered_by"] == fallback["fallback_model"] and ended["outcome"] == "ok"
    assert _of_type(events, "model_call_started")[0]["data"]["fallbacks"]


def test_a_flow_that_stops_to_ask_the_user_says_where_and_skips_the_rest():
    store, run, flow_trace = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        ok(**TRIAGE),
        ok(**TOOL_PLAN),
        ok(**CONFIRM),
        text("This will read the orders of C1. Shall I go on?"),
        tools=orders_tools(),
    )
    flow_result = run.runner.run("what are the orders of C1?")
    assert flow_result.paused is not None
    events = _events(store)
    stopped = _of_type(events, "flow_stopped")
    assert len(stopped) == 1 and stopped[0]["data"]["kind"] == "paused" and stopped[0]["data"]["step"] == "safety_quality_gatekeeper"
    assert [event["step"] for event in _of_type(
        events,
        "step_skipped",
    )] == [
        "action_executor",
        "draft_writer",
        "editor_in_chief",
    ]
    assert _of_type(events, "tool_call_started") == [] and flow_trace.stopped is True
    clarification = _of_type(events, "model_call_started")[-1]
    assert clarification["node"].startswith("safety_quality_gatekeeper/1/model/")


# ---- the tools wrapper on its own -----------------------------------------------------------------------------------------------------------------------

class ReportingTools(FakeMcpTools):
    """Tools that report their call to the activity as the MCP adapter does: the outcome and the tries."""

    activity: ContextToolActivity

    def __init__(self, activity, answers):
        super().__init__({SERVER: [READ_TOOL]}, answers)
        self.activity = activity

    def call_tool(self, tool_name, arguments, scope=None):
        answer = super().call_tool(tool_name, arguments, scope)
        self.activity.report_call(ToolCallRecord.of(tool_name, "ok", 12, attempts=2))
        return answer


def test_the_tries_of_a_tool_call_come_from_the_record_the_adapter_reported():
    clock = FakeClock()
    store = MemoryTraceStore(clock, 50, 2_000_000)
    flow_trace = FlowTrace(
        store.begin(TRACE_ID, "s-1", "special"),
        clock,
    )
    activity = ContextToolActivity()
    tools = TracingTools(
        ReportingTools(
            activity,
            {"customer_orders": ToolAnswer.success("order 1")},
        ),
        flow_trace,
        activity,
    )
    flow_trace.begin_step("project_manager", 1)
    with activity.watch_attempt():
        answer = tools.call_tool("customer_orders", {"customer": "C1"})
    assert answer.text == "order 1"
    ended = _of_type(
        _events(store),
        "tool_call_ended",
    )[0]
    assert ended["data"]["tries"] == 2 and ended["data"]["outcome"] == "ok" and ended["node"] == "project_manager/1/tool/1"
    assert tools.list_tools(SERVER) == [READ_TOOL]


def test_a_tool_call_that_raises_is_written_as_an_error_and_the_error_goes_on():
    clock = FakeClock()
    store = MemoryTraceStore(clock, 50, 2_000_000)
    flow_trace = FlowTrace(
        store.begin(TRACE_ID, "s-1", "special"),
        clock,
    )
    tools = TracingTools(
        FakeMcpTools(),
        flow_trace,
        ContextToolActivity(),
    )
    with pytest.raises(NotImplementedError):
        tools.call_tool("nothing", {"x": 1})
    events = _events(store)
    assert _types(events) == ["tool_call_started", "tool_call_ended"]
    assert events[1]["data"]["outcome"] == "error" and events[1]["data"]["error_type"] == "NotImplementedError"


# ---- the trace off, and the numbers of the nodes --------------------------------------------------------------------------------------------------------

def test_with_the_trace_off_the_state_is_never_written_out_and_the_answer_is_the_same(monkeypatch):
    monkeypatch.setattr(step_attempts, "plain_state", _refuse_to_write_the_state)
    run = Run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    flow_result = run.runner.run("what are the orders of C1?")
    assert flow_result.reply == "The final answer." and len(run.llm.requests) == 5


def test_the_same_flow_makes_the_same_calls_with_the_trace_on_and_off():
    store, traced, _ = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    plain = Run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    traced_result = traced.runner.run("what are the orders of C1?")
    plain_result = plain.runner.run("what are the orders of C1?")
    assert traced_result.reply == plain_result.reply and traced.steps_called() == plain.steps_called()
    assert len(traced.llm.requests) == len(plain.llm.requests)
    for traced_request, plain_request in zip(traced.llm.requests, plain.llm.requests):
        assert traced_request.message.content.value == plain_request.message.content.value
        assert traced_request.system_prompt.content.value == plain_request.system_prompt.content.value
    assert _events(store)


def _take_nodes(flow_trace, nodes, lock):
    for number in range(25):
        node = flow_trace.child_node("tool")
        with lock:
            nodes.append(node)


def test_the_children_of_a_step_are_numbered_without_gaps_even_from_several_threads():
    flow_trace = FlowTrace.silent()
    flow_trace.begin_step("project_manager", 1)
    nodes = []
    lock = threading.Lock()
    threads = []
    for worker in range(8):
        threads.append(threading.Thread(
            target=_take_nodes,
            args=(flow_trace, nodes, lock),
        ))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    expected = []
    for number in range(1, 201):
        expected.append(f"project_manager/1/tool/{number}")
    assert sorted(nodes) == sorted(expected)
    flow_trace.begin_step("project_manager", 2)
    assert flow_trace.child_node("tool") == "project_manager/2/tool/1"
    assert FlowTrace.silent().child_node("model") == "run/0/model/1"


def _the_state_cannot_be_read(*arguments, **keywords):
    raise RuntimeError("a state that cannot be written out")


@pytest.mark.parametrize("broken", ["plain_state", "diff_state"])
def test_a_state_the_trace_cannot_write_out_never_changes_what_the_step_does(monkeypatch, broken):
    store, traced, _ = _traced_run(
        profile(**SPECIAL_WITH_TOOLS),
        *FULL_RUN,
        tools=orders_tools(),
    )
    monkeypatch.setattr(step_attempts, broken, _the_state_cannot_be_read)
    flow_result = traced.runner.run("what are the orders of C1?")
    assert flow_result.reply == "The final answer." and len(traced.llm.requests) == 5
    events = _events(store)
    assert "step_state_written" not in _types(events)
    assert _types(events).count("step_ended") == 6


class _CallerThatBreaks:
    """A model caller that raises something that is not an AgentFailure (a bug, an answer the domain refuses)."""

    def send(self, *arguments, **keywords):
        raise ValueError("not a failure of the call")


def test_a_model_call_that_raises_something_else_still_ends_its_node_in_the_trace_and_the_error_goes_on():
    from engine.application.dtos.outbound.llm import Message, Request, Role, SelectedModel
    from engine.domain.base_objects.llm._shared.intent.intent import Intent
    from engine.domain.base_objects.llm._shared.value_objects.known_models import GoogleModels
    from session_runtime.application.runtime.llm.recording_model_caller import RecordingModelCaller

    clock = FakeClock()
    store = MemoryTraceStore(clock, 50, 2_000_000)
    flow_trace = FlowTrace(
        store.begin(TRACE_ID, "s-1", "special"),
        clock,
    )
    caller = RecordingModelCaller(
        _CallerThatBreaks(),
        None,
        flow_trace,
    )
    model = SelectedModel(GoogleModels.GEMINI_3_1_FLASH_LITE)
    request = Request(
        intent=Intent.of("information_request", [], 0.9),
        model=model,
        system_prompt=Message.of(Role.SYSTEM, "the rules"),
        message=Message.of(Role.USER, "what the user said"),
    )
    with pytest.raises(ValueError):
        caller.send(request, "triage_specialist", 1, model)
    ended = _of_type(
        _events(store),
        "model_call_ended",
    )
    assert len(ended) == 1
    assert ended[0]["data"]["outcome"] == "failed" and ended[0]["data"]["failure_kind"] == "error" and ended[0]["data"]["error_type"] == "ValueError"
