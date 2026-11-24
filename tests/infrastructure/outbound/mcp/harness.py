"""What the MCP adapter tests share: a clock that sleeps with no real time, a client manager whose tools answer from a script, and the executor built on them."""
import os
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Sequence

from engine.application.dtos.outbound.tools import McpServer
from engine.infrastructure.outbound.mcp.catalog.tool_catalog import MCPToolCatalog
from engine.infrastructure.outbound.mcp.execution.tool_executor import MCPToolExecutor
from tests.application.fakes import FakeClock, FakeSettings, FakeToolActivity

FIXTURES = os.path.join(
    os.path.dirname(__file__),
    "fixtures",
    "mcp_job_answers",
)


def fixture(name: str) -> str:
    with open(
        os.path.join(FIXTURES, name),
        encoding="utf-8",
    ) as answer_file:
        return answer_file.read().rstrip("\n")


class Clock(FakeClock):
    """The fake clock of the application tests, with the old names: `now` is the seconds that passed and `sleep` is a coroutine (what the executor waits with)."""

    @property
    def now(self) -> float:
        return self.elapsed

    async def wait(self, seconds: float) -> None:
        FakeClock.sleep(self, seconds)


def server_of(config: Dict[str, Any], name: str = "local") -> McpServer:
    return McpServer.from_dict(
        name,
        {"type": "streamable_http", "url": "http://placeholder.invalid/mcp", **config},
    )


class ScriptedManager:
    """A client manager whose tools answer from a script by tool name (the last answer of a tool repeats); every call is recorded. A text that starts with
    `error` is an error answer. `raises` is an exception raised by the first `fail_first` calls."""

    servers: Dict[str, McpServer]
    answers: Dict[str, List[str]]
    calls: List[Any]
    raises: Optional[BaseException]
    fail_first: int

    def __init__(self, answers: Dict[str, List[str]], server_config: Optional[Dict[str, Any]] = None, servers: Optional[Sequence[McpServer]] = None) -> None:
        self.servers = {}
        if servers:
            for server in servers:
                self.servers[server.name.value] = server
        else:
            self.servers = {"local": server_of(server_config or {})}
        self.answers = answers
        self.calls = []
        self.raises = None
        self.fail_first = 0

    @asynccontextmanager
    async def session_scope(self, server_name):
        async def call_tool(name, arguments=None):
            self.calls.append((name, arguments))
            if self.raises is not None and self.fail_first > 0:
                self.fail_first -= 1
                raise self.raises
            queue = self.answers[name]
            if len(queue) > 1:
                text = queue.pop(0)
            else:
                text = queue[0]
            return SimpleNamespace(
                isError=text.startswith("error"),
                content=[SimpleNamespace(text=text)],
            )
        yield SimpleNamespace(call_tool=call_tool)


class Built:
    executor: MCPToolExecutor
    clock: Clock
    activity: FakeToolActivity
    settings: FakeSettings

    def __init__(self, executor, clock, activity, settings) -> None:
        self.executor = executor
        self.clock = clock
        self.activity = activity
        self.settings = settings


def build(manager, tools: Dict[str, str], budget: Optional[float] = None, settings: Optional[Dict[str, str]] = None) -> Built:
    """An executor on the manager that already knows which server offers each tool (`tools`: tool -> server)."""
    clock = Clock()
    activity = FakeToolActivity(budget)
    fake_settings = FakeSettings(settings or {})
    executor = MCPToolExecutor(
        manager,
        MCPToolCatalog(manager, clock.monotonic),
        activity,
        fake_settings,
        clock,
        sleep=clock.wait,
    )
    executor.catalog._server_of_tool.update(tools)
    return Built(executor, clock, activity, fake_settings)
