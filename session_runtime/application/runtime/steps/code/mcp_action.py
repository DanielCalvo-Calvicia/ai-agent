from typing import Callable, Dict, Optional, Tuple

from shared_logging import get_logger

from session_runtime.application.runtime.messages.messages import MCP_CAP_REACHED
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.runtime.steps.code.operator_attempts import OperatorAttempts
from session_runtime.application.runtime.steps.code.tool_result_cleaner import ToolResultCleaner
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.runtime.tools.direct_tool_call import DirectToolCall
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.default_response.action.action import BLOCKED_BY_CONFIRMATION, Action
from session_runtime.domain.base_objects.session_objects.tool_call.value_objects.direct_call import DirectCall

logger = get_logger(__name__)


# Used by: `ActionExecutor`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_executor.py
# Used for: An action that calls a tool.
class McpAction:
    """An action that calls a tool. In order: the plan must not need a confirmation that was not given; at most `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` tool actions run in a
    message (a retry of the same action does not count; the profile's number wins over the variable); an independent action whose tool and arguments are in the plan is
    called by CODE, so no model rewrites the answer (ADR-019); the others go to the MCP operator; the result is cleaned. Tool actions run one by one, so the count needs no
    lock. It was `_run_mcp` and `_run_direct`."""

    _tools: Optional[ToolsPort]
    _servers: ToolServers
    _settings: RuntimeSettings
    _profile_cap: Optional[int]
    _attempts: OperatorAttempts
    _cleaner: ToolResultCleaner
    _activity: ContextToolActivity
    _metrics: MessageMetrics
    _operator_extra: Callable
    _cap: int
    _started: int

    def __init__(self, tools: Optional[ToolsPort], servers: ToolServers, settings: RuntimeSettings, max_mcp_calls: Optional[int], attempts: OperatorAttempts,
                 cleaner: ToolResultCleaner, activity: ContextToolActivity, metrics: MessageMetrics, operator_extra: Callable) -> None:
        self._tools = tools
        self._servers = servers
        self._settings = settings
        self._profile_cap = max_mcp_calls
        self._attempts = attempts
        self._cleaner = cleaner
        self._activity = activity
        self._metrics = metrics
        self._operator_extra = operator_extra
        self._cap = 0              # set by begin(): tool actions allowed in this message (0 = no limit)
        self._started = 0          # tool actions started in this message

    def begin(self) -> None:
        """A new run of the actions of a message starts: the cap is read again and the count is zero."""
        self._cap = self._settings.max_mcp_calls(self._profile_cap)
        self._started = 0

    def run(self, action: Action, state: FlowState, dependency_outputs: Dict[str, str], subaction_outputs: Dict[str, str]) -> Tuple[str, str]:
        if state.requires_confirmation():
            return "", BLOCKED_BY_CONFIRMATION
        if self._cap and self._started >= self._cap:
            logger.warning(
                "MCP action not run: the limit per message was reached",
                action_id=action.id.value,
                cap=self._cap,
            )
            return "", MCP_CAP_REACHED.format(cap=self._cap)
        self._started += 1

        direct = None
        if self._tools is not None:
            direct = DirectCall.of_action(action)
        if direct is not None:
            done = self._run_direct(action, direct)
            if done is not None:
                return done

        extra = self._operator_extra(state, self._servers, dependency_outputs, subaction_outputs)
        output, error = self._attempts.run(
            action,
            extra,
            self._servers.all_tools(),
            self._tools,
        )
        if not output:
            return "", error
        return self._cleaner.clean(action, output), ""

    def _run_direct(self, action: Action, direct: DirectCall) -> Optional[Tuple[str, str]]:
        """`(output, error)` of the direct call, or None when the port cannot call a tool (the operator model does it then)."""
        with self._activity.watch_attempt() as tool_failures:
            try:
                output, error = DirectToolCall(self._tools).call(direct)
            except NotImplementedError:
                return None
            finally:
                for call in tool_failures.calls:
                    self._metrics.record_tool_call(call)
        if not output or not output.strip():
            return "", error
        return self._cleaner.clean(action, output), ""
