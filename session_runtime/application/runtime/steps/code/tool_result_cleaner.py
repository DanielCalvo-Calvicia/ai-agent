from session_runtime.application.runtime.steps.code.action_asker import ActionAsker
from session_runtime.domain.base_objects.session_objects.flow_run.entities.action_results import ActionResults
from session_runtime.domain.base_objects.default_response.action.action import Action
from engine.domain.base_objects.mcp.helpers.contract_shape import has_contract_shape
from engine.domain.base_objects.step.step import Step


# Used by: `ActionExecutor`, `McpAction`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/runtime/steps/code/mcp_action.py
# Used for: The raw result of a tool is cleaned before other actions use it.
class ToolResultCleaner:
    """The raw result of a tool is cleaned before other actions use it. An answer that already starts with the `key: value` lines of the tool contract is clean:
    no model copies it again (T-08.3). Otherwise the data engineer cleans it, and the raw result is kept when the engineer gives nothing. It was `_normalize`."""

    _asker: ActionAsker
    _engineer: Step

    def __init__(self, asker: ActionAsker, data_engineer: Step) -> None:
        self._asker = asker
        self._engineer = data_engineer

    def clean(self, action: Action, output: str) -> str:
        if has_contract_shape(output):
            return output
        ActionResults.keep_output(
            action,
            output,
        )          # so the data engineer sees the raw result in the action
        cleaned, _ = self._asker.ask(action, self._engineer, {})
        return cleaned if cleaned and cleaned.strip() else output
