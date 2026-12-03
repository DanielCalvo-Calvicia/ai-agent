from typing import Any, Dict, List, Optional

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.mcp.value_objects.tool_answer import ToolAnswer
from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.runtime.trace.trace_event_type import TraceEventType


# Used by: `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py
# Used for: The tools port of a step with its calls written into the trace: the tool, its arguments and, when it ends, its full answer, how it ended, how many
# tries it took and how long (the arguments and the answer go to the trace and to no ...
class TracingTools(ToolsPort):
    """The tools port of a step with its calls written into the trace: the tool, its arguments and, when it ends, its full answer, how it ended, how many tries it took and how long
    (the arguments and the answer go to the trace and to no log, metric or span). It changes nothing about the call and re-raises whatever the call raised. Built only when the
    trace is active. The tries come from the record the MCP adapter reported into the running attempt, which may be another call's when actions run in parallel."""

    _inner: ToolsPort
    _trace: FlowTrace
    _activity: ContextToolActivity

    def __init__(self, inner: ToolsPort, trace: FlowTrace, activity: ContextToolActivity) -> None:
        self._inner = inner
        self._trace = trace
        self._activity = activity

    def list_tools(self, server_name: str) -> List[ToolDefinition]:
        return self._inner.list_tools(server_name)

    def call_tool(self, tool_name: str, arguments: Dict[str, Any], scope: Optional[ToolScope] = None) -> ToolAnswer:
        node = self._trace.child_node("tool")
        started = self._trace.now()
        self._trace.emit(
            TraceEventType.TOOL_CALL_STARTED,
            node,
            {
                "tool": tool_name,
                "arguments": arguments,
            },
        )
        try:
            answer = self._inner.call_tool(tool_name, arguments, scope=scope)
        except Exception as error:
            self._trace.emit(
                TraceEventType.TOOL_CALL_ENDED,
                node,
                {
                    "tool": tool_name,
                    "outcome": "error",
                    "error_type": type(error).__name__,
                    "duration_ms": self._trace.elapsed_milliseconds(started),
                },
            )
            raise
        outcome = "ok"
        if answer.is_error:
            outcome = "error"
        tries = 1
        record = self._activity.last_call()
        if record is not None:
            outcome = record.outcome.value
            tries = record.attempts
        self._trace.emit(
            TraceEventType.TOOL_CALL_ENDED,
            node,
            {
                "tool": tool_name,
                "answer": answer.text,
                "is_error": answer.is_error,
                "outcome": outcome,
                "tries": tries,
                "duration_ms": self._trace.elapsed_milliseconds(started),
            },
        )
        return answer
