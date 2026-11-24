"""A real MCP server on a free local port (FastMCP over SSE and over Streamable HTTP, stateless and with JSON answers as dynamics_microservice serves it): the client manager, the catalog and the
executor list and call its tools (ported from `old/tests/test_mcp_sse_integration.py` and `test_mcp_streamable_http_integration.py`). Nothing leaves the machine."""
import asyncio
import logging
import socket
import threading
import time

import pytest
import uvicorn
from mcp.server.fastmcp import FastMCP

from engine.application.dtos.outbound.tools import McpServer, ToolAnswer, ToolOutcome
from engine.infrastructure.outbound.llm.shared.tools.resolver import resolve_tool_specs
from engine.infrastructure.outbound.mcp.catalog.tool_catalog import MCPToolCatalog
from engine.infrastructure.outbound.mcp.connection.client_manager import MCPClientManager
from engine.infrastructure.outbound.mcp.execution.tool_executor import MCPToolExecutor
from engine.infrastructure.outbound.clock.system_clock import SystemClock
from tests.application.fakes import FakeSettings, FakeToolActivity

SECRET = "CUSTOMER-PLACEHOLDER-123"
CALLS = {}


def _count(tool):
    CALLS[tool] = CALLS.get(tool, 0) + 1
    return CALLS[tool]


def _free_port():
    with socket.socket() as listening_socket:
        listening_socket.bind(("127.0.0.1", 0))
        return listening_socket.getsockname()[1]


def _serve(app, port):
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(200):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started, "the test MCP server did not start"
    return server, thread


def _tools(mcp):
    @mcp.tool()
    def echo(text: str) -> str:
        """Returns the text it receives."""
        return f"echo:{text}"

    @mcp.tool()
    def fail(text: str) -> str:
        """Always fails, like a tool that answers `error (not_found)`."""
        _count("fail")
        raise ValueError("error (not_found): nothing here")

    @mcp.tool()
    def flaky(always: bool) -> str:
        """Answers `error (retry_later)`: always, or only the first time."""
        if _count("flaky") == 1 or always:
            raise ValueError("error (retry_later): busy")
        return "flaky:ok"

    @mcp.tool()
    async def slow(seconds: float) -> str:
        """Answers after the seconds it is given."""
        await asyncio.sleep(seconds)
        return f"slow:{seconds}"


@pytest.fixture(scope="module", params=["sse", "streamable_http"])
def live(request):
    port = _free_port()
    if request.param == "sse":
        mcp = FastMCP("test-server")
        _tools(mcp)
        server, thread = _serve(
            mcp.sse_app(),
            port,
        )
        url = f"http://127.0.0.1:{port}/sse"
    else:
        mcp = FastMCP("test-server", stateless_http=True, json_response=True)
        _tools(mcp)
        server, thread = _serve(
            mcp.streamable_http_app(),
            port,
        )
        url = f"http://127.0.0.1:{port}/mcp"
    yield request.param, url
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(autouse=True)
def _fresh_counts():
    CALLS.clear()


def _executor(kind, url, budget=None, settings=None):
    manager = MCPClientManager([McpServer.from_dict("local", {"type": kind, "url": url})])
    clock, activity = SystemClock(), FakeToolActivity(budget)
    return MCPToolExecutor(
        manager,
        MCPToolCatalog(manager, clock.monotonic),
        activity,
        FakeSettings(settings or {}),
        clock,
    ), activity


def test_lists_the_tools_of_the_server(live):
    executor, _ = _executor(*live)
    tools = executor.list_tools("local")
    assert sorted(tool.name.value for tool in tools) == ["echo", "fail", "flaky", "slow"]
    assert "text" in next(tool for tool in tools if tool.name.value == "echo").parameters.value["properties"]


def test_executes_a_tool_and_finds_its_server_without_listing_first(live):
    executor, activity = _executor(*live)
    assert executor.call_tool(
        "echo",
        {"text": "hi"},
    ) == ToolAnswer.success("echo:hi") and activity.calls[0].outcome is ToolOutcome.OK


def test_a_tool_error_comes_back_as_an_error_answer_and_is_not_retried(live):
    executor, activity = _executor(*live)
    answer = executor.call_tool("fail", {"text": "x"})
    assert answer.is_error and "not_found" in answer.text and CALLS["fail"] == 1 and activity.final_failures == 1


def test_an_unknown_tool_is_an_error(live):
    assert _executor(*live)[0].call_tool("nope", {}).is_error


def test_retry_later_is_retried_once_and_can_succeed(live):
    executor, _ = _executor(*live)
    assert executor.call_tool(
        "flaky",
        {"always": False},
    ) == ToolAnswer.success("flaky:ok") and CALLS["flaky"] == 2


def test_retry_later_that_keeps_failing_is_tried_twice_and_no_more(live):
    answer = _executor(*live)[0].call_tool("flaky", {"always": True})
    assert answer.is_error and "retry_later" in answer.text and CALLS["flaky"] == 2


def test_a_slow_answer_inside_the_call_limit_succeeds(live):
    executor, _ = _executor(*live, settings={"AI_AGENT_MCP_CALL_TIMEOUT_SECONDS": "5"})
    assert executor.call_tool("slow", {"seconds": 1.0}) == ToolAnswer.success("slow:1.0")


def test_a_call_that_never_answers_fails_at_the_call_limit_with_a_timeout_message_and_is_not_retried(live):
    executor, activity = _executor(*live, settings={"AI_AGENT_MCP_CALL_TIMEOUT_SECONDS": "1"})
    answer = executor.call_tool("slow", {"seconds": 3})
    assert answer.is_error and "timed out" in answer.text and activity.calls[0].outcome is ToolOutcome.TIMEOUT and activity.calls[0].attempts == 1


def test_a_call_gets_only_what_is_left_of_the_wait_of_the_message(live):
    executor, activity = _executor(*live, budget=1.5)
    answer = executor.call_tool("slow", {"seconds": 5.0})
    assert answer.is_error and "timed out" in answer.text and activity.budget == 0
    third = executor.call_tool("echo", {"text": "x"})
    assert third.is_error and "No wait is left" in third.text and (
        activity.calls[-1].outcome,
        activity.calls[-1].attempts,
    ) == (
        ToolOutcome.TIMEOUT,
        0,
    )


def test_the_wait_is_a_sum_over_calls_so_fast_calls_do_not_exhaust_it(live):
    executor, activity = _executor(*live, budget=60.0)
    for _ in range(3):
        assert executor.call_tool("echo", {"text": "x"}).is_error is False
    assert activity.budget > 50


def test_no_log_line_holds_an_argument_or_an_answer(live, caplog):
    caplog.set_level(logging.DEBUG)
    executor, _ = _executor(*live)
    executor.list_tools("local")
    executor.call_tool("echo", {"text": SECRET})
    executor.call_tool("fail", {"text": SECRET})
    # the test server runs in this process and logs what it receives; the client libraries log at DEBUG too. Our own code must never put a value in a line.
    ours = [log_record for log_record in caplog.records if log_record.name.startswith("infrastructure.")]
    assert not any(SECRET in log_record.getMessage() for log_record in ours)      # (the exact lines are checked in test_executor.py with a recording logger)


def test_the_tools_of_the_server_become_specs_the_model_can_call_through_the_port(live):
    executor, _ = _executor(*live)
    specs = resolve_tool_specs(
        executor.list_tools("local"),
        executor,
    )
    echo = next(spec for spec in specs if spec.name == "echo")
    assert echo.handler(text="yo") == {"result": "echo:yo", "is_error": False}


# ---- a server that is not there ------------------------------------------------------------------------------------------------------------------

class CountingManager(MCPClientManager):
    opened: int = 0

    def session_scope(self, server_name):
        self.opened += 1
        return super().session_scope(server_name)


def _dead_executor():
    url = f"http://127.0.0.1:{_free_port()}/mcp"
    manager = CountingManager([McpServer.from_dict(
        "local",
        {"type": "streamable_http", "url": url},
    )])
    clock = SystemClock()
    return MCPToolExecutor(
        manager,
        MCPToolCatalog(manager, clock.monotonic),
        FakeToolActivity(),
        FakeSettings(),
        clock,
    ), manager, url


def test_a_down_server_is_an_error_not_an_exception():
    executor, _, _ = _dead_executor()
    assert executor.call_tool("echo", {"text": "x"}).is_error


def test_a_transport_error_is_retried_once_and_the_answer_does_not_hold_the_address():
    executor, manager, url = _dead_executor()
    executor.catalog._server_of_tool["echo"] = "local"          # known from an earlier listing, so only the call is tried
    answer = executor.call_tool("echo", {"text": "x"})
    assert answer.is_error and "transport" in answer.text and url not in answer.text and manager.opened == 2


def test_a_dead_server_offers_no_tools_and_is_listed_once_per_minute():
    executor, manager, _ = _dead_executor()
    assert executor.list_tools("local") == [] and executor.list_tools("local") == [] and manager.opened == 1


def test_a_server_without_url_names_the_server_not_the_url():
    manager = MCPClientManager([McpServer.from_dict(
        "no_url",
        {"type": "streamable_http", "url": "http://x"},
    )])
    object.__setattr__(manager.servers["no_url"], "url", "")
    with pytest.raises(ValueError, match="no_url"):
        asyncio.run(manager.session_scope("no_url").__aenter__())


def test_an_unknown_server_cannot_open_a_session():
    with pytest.raises(ValueError, match="No configuration found"):
        asyncio.run(MCPClientManager([]).session_scope("ghost").__aenter__())
