from typing import Optional, Tuple

from session_runtime.application.runtime.messages.messages import INCOMPLETE_CALL, TOOL_NO_RESULT, NO_TOOLS, ONE_CALL_ONLY
from session_runtime.domain.base_objects.session_objects.flow_run.entities.action_results import ActionResults
from session_runtime.application.runtime.steps.code.code_step_context import CodeStepContext
from session_runtime.application.runtime.tools.direct_tool_call import DirectToolCall
from session_runtime.application.runtime.tools.tool_wait_limit import TOOL_WAIT_SECONDS
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.default_response.action.action import Action
from session_runtime.domain.base_objects.default_response.action.value_objects.action_type import MCP_ACTION_TYPE
from session_runtime.domain.base_objects.session_objects.tool_call.value_objects.direct_call import DirectCall
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from session_runtime.application.ports.outbound.tools_port import ToolsPort


# Used by: `code_steps`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/helpers/code_steps.py
# Used for: The fast flow (ADR-019, T-08.5): calls, in code, the tool the tool selector chose and keeps its answer as the output of the action.
class ToolCaller:
    """The fast flow (ADR-019, T-08.5): calls, in code, the tool the tool selector chose and keeps its answer as the output of the action. No model runs here and the
    answer is not rewritten. It runs at most ONE tool call and only a read-only tool: the fast path has no safety gate step, so the check is here. Whatever the selector
    wrote that is not a tool call (a `generation` action: small talk, a refusal) is left for the writer. This file names no server and no tool."""

    _tools: Optional[ToolsPort]
    _servers: ToolServers
    _activity: ContextToolActivity
    _metrics: MessageMetrics

    def __init__(self, context: CodeStepContext) -> None:
        self._tools = context.tools
        self._servers = context.servers
        self._activity = context.activity
        self._metrics = context.metrics

    def run(self, state: FlowState) -> None:
        with self._activity.wait_budget(TOOL_WAIT_SECONDS):
            made = False
            for action in Action.in_execution_order(state.actions or []):
                if action.type_name() != MCP_ACTION_TYPE:
                    continue                                   # not a tool call: the writer reads it as it is
                action.output = None                           # what the selector expected is replaced by what the tool answers
                action.error = None
                if made:
                    action.mark_failed(ONE_CALL_ONLY)
                    continue
                made = True
                output, error = self._call(action)
                if output and output.strip():
                    ActionResults.keep_output(action, output)
                else:
                    action.mark_failed((error or "").strip() or TOOL_NO_RESULT)

    def _call(self, action: Action) -> Tuple[str, str]:
        direct = DirectCall.of_action(action)
        if direct is None:
            return "", INCOMPLETE_CALL
        if self._tools is None:
            return "", NO_TOOLS
        with self._activity.watch_attempt() as tool_failures:
            try:
                return DirectToolCall(self._tools).call(
                    direct,
                    self._servers.names(),
                    read_only_only=True,
                )
            except NotImplementedError:
                return "", NO_TOOLS
            finally:
                for call in tool_failures.calls:
                    self._metrics.record_tool_call(call)
