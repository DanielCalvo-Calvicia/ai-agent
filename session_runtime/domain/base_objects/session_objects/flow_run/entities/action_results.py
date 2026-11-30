from typing import Dict

from session_runtime.domain.base_objects.default_response.action.action import Action
from session_runtime.domain.base_objects.default_response.action.value_objects.action_output import ActionOutput


# Used by: `ActionExecutor`, `is_action_ready()`, `ToolCaller`, `ToolResultCleaner`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/runtime/steps/code/tool_caller.py,
# session_runtime/application/runtime/steps/code/tool_result_cleaner.py
# Used for: What the actions of one run have settled so far: the output of each that worked and why each that did not work failed, by action id.
class ActionResults:
    """What the actions of one run have settled so far: the output of each that worked and why each that did not work failed, by action id. The ready actions that
    run together write different keys, so no lock is needed. It was the two dictionaries and `_succeed` and `_fail` of the old executor."""

    outputs: Dict[str, str]
    failures: Dict[str, str]

    def __init__(self) -> None:
        self.outputs = {}
        self.failures = {}

    def settled(self, action_id: str) -> bool:
        return action_id in self.outputs or action_id in self.failures

    def succeed(self, action: Action, output: str) -> None:
        """The action worked: its output is kept on the action and for the actions that need it."""
        self.keep_output(action, output)
        self.outputs[action.id.value] = output

    def fail(self, action: Action, error: str) -> None:
        action.mark_failed(error)
        self.failures[action.id.value] = error

    @staticmethod
    def keep_output(action: Action, output: str) -> None:
        """Puts a result on the action. An action that already carries an error from the plan keeps the result anyway."""
        try:
            action.mark_success(output)
        except Exception:
            action.output = ActionOutput(output)
