from typing import Any, Dict, Optional, Sequence, Tuple

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from session_runtime.application.runtime.llm.step_caller import StepCaller
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.domain.base_objects.default_response.action.action import Action
from engine.domain.base_objects.step.step import Step


# Used by: `ActionExecutor`, `OperatorAttempts`, `ToolResultCleaner`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/runtime/steps/code/operator_attempts.py,
# session_runtime/application/runtime/steps/code/tool_result_cleaner.py
# Used for: One call to a model for ONE action: it is told the action and what its step adds (`{"action": ..., **extra}`, written by `ModelInputText`) and it
# answers with the actions schema; the output and the error of the first action of ...
class ActionAsker:
    """One call to a model for ONE action: it is told the action and what its step adds (`{"action": ..., **extra}`, written by `ModelInputText`) and it answers with
    the actions schema; the output and the error of the first action of its answer are what come back. It was `_ask`."""

    _caller: StepCaller
    _text: ModelInputText

    def __init__(self, caller: StepCaller, text: ModelInputText) -> None:
        self._caller = caller
        self._text = text

    def ask(self, action: Action, step: Step, extra: Dict[str, Any], tool_definitions: Sequence[ToolDefinition] = (),
            tools: Optional[McpToolsPort] = None) -> Tuple[str, str]:
        """`(output, error)` as the model wrote them, empty when it wrote none."""
        message = self._text.of({"action": action, **extra})
        response = self._caller.call_action(step, message, tool_definitions, tools, action.id.value)
        if not response.actions:
            return "", ""
        answer = response.actions[0]
        return (
            answer.output.value if answer.output else "",
            answer.error.value if answer.error else "",
        )
