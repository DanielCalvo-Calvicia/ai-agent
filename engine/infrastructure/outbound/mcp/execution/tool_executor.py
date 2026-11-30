from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

import anyio
from shared_logging import get_logger

from engine.application.dtos.outbound.tools import McpServer, ToolAnswer, ToolCallRecord, ToolDefinition, ToolOutcome, ToolScope
from engine.application.ports.inbound.tool_activity_port import ToolActivityPort
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.infrastructure.outbound.mcp.catalog.tool_catalog import MCPToolCatalog
from engine.application.mappers.outbound.tools.tool_answer_mapper import text_of_content, tool_answer_of
from engine.infrastructure.outbound.mcp.connection.call_result import RETRYABLE_KINDS, TOOL_ERROR_KINDS, error_kind, is_timeout
from engine.infrastructure.outbound.mcp.connection.client_manager import MCPClientManager
from engine.infrastructure.outbound.mcp.connection.mcp_limits import McpLimits
from engine.infrastructure.outbound.mcp.execution.masking import mask_personal_columns, masking_enabled
from engine.infrastructure.outbound.mcp.jobs.follow_up import JOB_UNKNOWN_SHAPE, RECALL_FIRST_WAIT_SECONDS, FollowUp, follow_up
from engine.infrastructure.outbound.mcp.jobs.protocol import JobProtocol, JobRef
from engine.infrastructure.outbound.mcp.jobs.registry import get_protocol

logger = get_logger(__name__)

Sleep = Callable[[float], Awaitable[None]]


# Used by: `McpAdapters`, `new_mcp()`; the tests also use it.
# Path: composition_root/containers/engine/mcp_adapters.py, composition_root/dependencies/engine/mcp_dependencies.py
# Used for: What the application uses for MCP: `list_tools` to offer the tools of a server and `call_tool` to run one.
class MCPToolExecutor(McpToolsPort):
    """
    What the application uses for MCP: `list_tools` to offer the tools of a server and `call_tool` to run one. Synchronous, so call it from a worker thread.

    A call is tried once more (once) only after a transport error or `error (retry_later)`. A timeout and every other tool error is final. Each call is
    measured (tool, outcome, duration), logged and reported to the step that is running through the `ToolActivityPort`; nothing here logs, measures or
    reports an argument or an answer. The time the message may still wait for tools is read from, and spent on, that same port.
    """

    client_manager: MCPClientManager
    catalog: MCPToolCatalog
    _activity: ToolActivityPort
    _settings: SettingsPort
    _limits: McpLimits
    _clock: ClockPort
    _sleep: Sleep

    def __init__(self, client_manager: MCPClientManager, catalog: MCPToolCatalog, activity: ToolActivityPort, settings: SettingsPort, clock: ClockPort,
                 sleep: Sleep = anyio.sleep) -> None:
        self.client_manager = client_manager
        self.catalog = catalog
        self._activity = activity
        self._settings = settings
        self._limits = McpLimits(settings)
        self._clock = clock
        self._sleep = sleep         # the follow-up of a job waits with this, so a test can run it with no real time

    # -- the port --------------------------------------------------------------------------------------------------------

    def list_tools(self, server_name: str) -> List[ToolDefinition]:
        return self.catalog.list_tools(server_name)

    def call_tool(self, tool_name: str, arguments: Dict[str, Any], scope: Optional[ToolScope] = None) -> ToolAnswer:
        """`scope`: the tools the step that asks may use (T-05.13); a tool outside it is refused and no server is called."""
        started_ns, started = self._clock.time_ns(), self._clock.monotonic()
        answer, outcome, attempts = anyio.run(self._execute_async, tool_name, arguments, scope)
        self._activity.spend_wait_seconds(self._clock.monotonic() - started)       # what this message may still wait for tools shrinks
        record = ToolCallRecord.of(
            tool_name,
            outcome,
            round((self._clock.monotonic() - started) * 1000),
            attempts,
            started_ns,
            self._clock.time_ns(),
        )
        logger.info(
            "MCP tool call",
            tool_name=tool_name,
            outcome=record.outcome.value,
            duration_ms=record.duration_ms,
            attempts=record.attempts,
        )
        self._activity.report_call(record)
        if answer.is_error:
            # the retry that this failure deserved (if any) is already spent: tell the step that asking again cannot help
            self._activity.report_final_failure()
        return answer

    # -- one call: refuse, call (with one retry), follow a job ------------------------------------------------------------

    async def _execute_async(self, tool_name: str, args: Dict[str, Any], scope: Optional[ToolScope]) -> Tuple[ToolAnswer, str, int]:
        """The answer, how the call ended (a ToolOutcome value) and how many tries it took."""
        server_name = await self.catalog.server_of(tool_name)
        refused = _refusal(server_name, tool_name, scope)
        if refused:
            return refused, ToolOutcome.NOT_FOUND.value, 0

        # The message may wait only so long for its tools in total (the budget the action loop sets): a call gets what is left.
        left, begun = self._activity.remaining_wait_seconds(), self._clock.monotonic()
        answer, outcome, attempts = await self._call_with_retry(
            server_name,
            tool_name,
            args,
            left,
            begun,
        )
        if answer.is_error:
            return answer, outcome, attempts

        server = self.client_manager.servers[server_name]
        protocol = _protocol_of(server)
        jobs = protocol.detect(answer.text)
        if not (jobs and server.jobs.follows_jobs and server.jobs.read_tool):
            return answer, outcome, attempts
        recall = None
        if tool_name in server.jobs.recall_tools:
            recall = (tool_name, args)
        left_now = None
        if left is not None:
            left_now = left - (self._clock.monotonic() - begun)     # what is left after the first call
        followed = await self._follow_jobs(server, protocol, answer.text, jobs, left_now, recall)
        return followed.answer, followed.outcome, attempts + followed.reads

    async def _call_with_retry(self, server_name: str, tool_name: str, args: Dict[str, Any], left: Optional[float], begun: float) -> Tuple[ToolAnswer, str, int]:
        """The first try and, only after a transport error or `retry_later`, one more, each cut to what the message may still wait."""
        limit = self._limit(left, begun)
        if limit <= 0:
            return ToolAnswer.failure("No wait is left for tool calls in this message, so the tool was not called."), ToolOutcome.TIMEOUT.value, 0
        answer, retry_reason, outcome = await self._call(server_name, tool_name, args, limit)
        if not retry_reason:
            return answer, outcome, 1
        limit = self._limit(left, begun)
        if limit <= 0:
            return answer, outcome, 1
        logger.warning(
            "MCP call failed, trying once more",
            tool_name=tool_name,
            reason=retry_reason,
        )
        answer, _, outcome = await self._call(server_name, tool_name, args, limit)
        return answer, outcome, 2

    async def _call(self, server_name: str, tool_name: str, args: Dict[str, Any], limit: float) -> Tuple[ToolAnswer, Optional[str], str]:
        """One try. Returns the answer, why one more try may help (`transport` or `retry_later`, else None) and how it ended."""
        try:
            with anyio.fail_after(limit):
                async with self.client_manager.session_scope(server_name) as session:
                    tool_result = await session.call_tool(tool_name, arguments=args)
        except Exception as error:
            if is_timeout(error):
                return ToolAnswer.failure(f"MCP call timed out after {limit:g} seconds."), None, ToolOutcome.TIMEOUT.value
            if isinstance(error, ValueError):
                return ToolAnswer.failure(f"MCP configuration error: {error}"), None, ToolOutcome.INTERNAL.value
            # The text of a transport error can hold the address of the server: keep it out of the answer.
            return ToolAnswer.failure("MCP transport error: the server could not be reached or the connection broke."), "transport", ToolOutcome.TRANSPORT.value

        text = text_of_content(tool_result.content)
        if tool_result.isError:
            kind = error_kind(text)
            retry_reason = None
            if kind in RETRYABLE_KINDS:
                retry_reason = kind
            error_outcome = ToolOutcome.INTERNAL.value
            if kind in TOOL_ERROR_KINDS:
                error_outcome = kind
            return tool_answer_of(text, True), retry_reason, error_outcome

        # Personal columns (customer name, e-mail, phone, address...) are hidden before any model sees the answer (masking.py).
        answer_text = text
        if masking_enabled(self._settings):
            answer_text = mask_personal_columns(text)
        return tool_answer_of(answer_text, False), None, ToolOutcome.OK.value

    # -- the follow-up of a job ------------------------------------------------------------------------------------------

    async def _follow_jobs(self, server: McpServer, protocol: JobProtocol, answer_text: str, jobs: List[JobRef], left_now: Optional[float],
                           recall: Optional[Tuple[str, Dict[str, Any]]] = None) -> FollowUp:
        """Reads the jobs of an answer to their result (jobs/follow_up.py), inside what the message may still wait (`left_now` seconds). Only the read tool
        and the cancel tool the server file names are called, only with the ids the protocol found in the answer.

        `recall` is (tool, arguments) for a tool of `job_recall_tools`: its job is only one query of a composed answer, so reading it would give the rows of
        that query and not the answer. The same tool is called again with the same arguments instead (the service says to ask again after
        `retry_after_seconds`); nothing the model or an answer says is ever called."""
        started = self._clock.monotonic()

        def time_left() -> Optional[float]:
            if left_now is None:
                return None
            return left_now - (self._clock.monotonic() - started)

        async def read(arguments: Dict[str, Any], remaining: Optional[float]) -> Tuple[ToolAnswer, str]:
            timeout = self._limits.call_timeout_seconds()
            if remaining is None:
                limit = timeout
            else:
                limit = min(timeout, remaining)
            if recall is not None:
                tool, tool_arguments = recall
            else:
                tool, tool_arguments = server.jobs.read_tool, arguments
            read_answer, _, outcome = await self._call(
                server.name.value,
                tool,
                tool_arguments,
                limit,
            )
            return read_answer, outcome

        async def cancel(arguments: Dict[str, Any], limit: float) -> None:
            await self._call(server.name.value, server.jobs.cancel_tool, arguments, limit)

        followed = await follow_up(
            protocol,
            answer_text,
            jobs,
            read,
            cancel if server.jobs.cancel_tool else None,
            time_left,
            self._sleep,
            RECALL_FIRST_WAIT_SECONDS if recall is not None else 0.0,
        )
        if followed.outcome == JOB_UNKNOWN_SHAPE:
            logger.warning(
                "MCP job answer not understood",
                server_name=server.name.value,
                protocol=protocol.name,
            )
        return followed

    def _limit(self, left: Optional[float], begun: float) -> float:
        """The call limit, cut to what the message may still wait (`left` seconds when the call began)."""
        limit = self._limits.call_timeout_seconds()
        if left is None:
            return limit
        return min(
            limit,
            left - (self._clock.monotonic() - begun),
        )


def _refusal(server_name: Optional[str], tool_name: str, scope: Optional[ToolScope]) -> Optional[ToolAnswer]:
    """The answer for a call that must not go out (no server offers the tool, or the step may not use it); None when it may."""
    if not server_name:
        return ToolAnswer.failure(f"Tool '{tool_name}' not found on any registered MCP server.")
    if scope is not None and not scope.allows(server_name, tool_name):
        return ToolAnswer.failure(f"Tool '{tool_name}' is not allowed for this step.")
    return None


def _protocol_of(server: McpServer) -> JobProtocol:
    """The job protocol the server file declares (`ReachableServers` refused a name that does not exist, so an unknown one here is `none`)."""
    try:
        return get_protocol(server.jobs.protocol)
    except ValueError:
        return get_protocol("none")
