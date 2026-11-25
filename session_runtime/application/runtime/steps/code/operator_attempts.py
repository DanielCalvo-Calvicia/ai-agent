from typing import Any, Dict, Optional, Sequence, Tuple

from shared_logging import get_logger

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.runtime.steps.code.action_asker import ActionAsker
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.domain.base_objects.default_response.action.action import Action
from engine.domain.base_objects.step.step import Step

logger = get_logger(__name__)


# Used by: `ActionExecutor`, `McpAction`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/runtime/steps/code/mcp_action.py
# Used for: The MCP operator asked again while it gives nothing, up to `AI_AGENT_MAX_ATTEMPTS` times.
class OperatorAttempts:
    """The MCP operator asked again while it gives nothing, up to `AI_AGENT_MAX_ATTEMPTS` times. Each try is watched: the tool calls the adapter reports are recorded
    in the metrics even when the try raised, and a failure that asking again cannot fix (a timeout, a tool error that is not worth a retry) stops the loop, because asking
    the model again would call the tool again. It was the loop of `_run_mcp`."""

    _asker: ActionAsker
    _operator: Step
    _activity: ContextToolActivity
    _metrics: MessageMetrics
    _settings: RuntimeSettings

    def __init__(self, asker: ActionAsker, operator: Step, activity: ContextToolActivity, metrics: MessageMetrics, settings: RuntimeSettings) -> None:
        self._asker = asker
        self._operator = operator
        self._activity = activity
        self._metrics = metrics
        self._settings = settings

    def run(self, action: Action, extra: Dict[str, Any], tool_definitions: Sequence[ToolDefinition], tools: Optional[ToolsPort]) -> Tuple[str, str]:
        output, error = "", ""
        for attempt in range(self._settings.max_attempts()):
            with self._activity.watch_attempt() as tool_failures:
                try:
                    output, error = self._asker.ask(
                        action,
                        self._operator,
                        extra,
                        tool_definitions,
                        tools,
                    )
                finally:
                    for call in tool_failures.calls:
                        self._metrics.record_tool_call(call)
            if output and output.strip():
                return output, error
            logger.warning(
                "MCP action did not produce a result",
                action_id=action.id.value,
                attempt=attempt + 1,
            )
            if tool_failures.final:
                logger.warning(
                    "MCP tool failed for good, not asking again",
                    action_id=action.id.value,
                    attempt=attempt + 1,
                )
                break
        return "", error
