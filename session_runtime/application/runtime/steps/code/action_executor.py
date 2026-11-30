import contextvars
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Dict, List, Tuple

from session_runtime.application.runtime.messages.messages import FAILED_DEPENDENCIES, NO_RESULT, UNKNOWN_DEPENDENCIES, UNRESOLVABLE
from session_runtime.application.runtime.steps.code.action_asker import ActionAsker
from session_runtime.application.runtime.steps.code.code_step_context import CodeStepContext
from session_runtime.application.runtime.steps.code.mcp_action import McpAction
from session_runtime.application.runtime.steps.helpers.named_functions import named_function
from session_runtime.application.runtime.steps.code.operator_attempts import OperatorAttempts
from session_runtime.application.runtime.steps.code.tool_result_cleaner import ToolResultCleaner
from session_runtime.application.runtime.tools.tool_wait_limit import TOOL_WAIT_SECONDS
from session_runtime.domain.base_objects.session_objects.flow_run.entities.action_results import ActionResults
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.default_response.action.action import Action
from session_runtime.domain.base_objects.default_response.action.value_objects.action_type import MCP_ACTION_TYPE
from engine.domain.base_objects.step.step import Step
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity


def inputs_needed_by(action: Action) -> List[str]:
    """The ids whose result the action needs: its subactions and its declared dependencies. It was `ActionReadiness.inputs_of`."""
    needed_action_ids = []
    for subaction in action.subaction_list():
        needed_action_ids.append(subaction.id.value)
    if action.dependencies is not None:
        needed_action_ids.extend(action.dependencies.values)
    return needed_action_ids


def is_action_ready(action: Action, known_action_ids: set, results: ActionResults) -> bool:
    """An action is ready when every action it needs is settled (done or failed): its subactions and the ones it declares as dependencies. An id nobody planned counts
    as settled: it will never finish, and the executor fails the action for it. It was `ActionReadiness.is_ready`."""
    for needed_action_id in inputs_needed_by(action):
        is_settled = results.settled(needed_action_id)
        is_unknown = needed_action_id not in known_action_ids
        if not is_settled and not is_unknown:
            return False
    return True


def settle_ready_actions(ready_actions: List[Action], settle_action: Callable[[Action], None], parallel_limit: int) -> None:
    """How the actions that are ready run. They do not need each other, so up to `parallel_limit` (`AI_AGENT_PARALLEL_ACTIONS`) of them run at the same time; the tool
    calls always run one by one, after the others, because they spend one budget of waiting and one cap of calls. With 1 (the default) every action runs in plan order.
    Each thread starts in a COPY of the current context, so the tool activity of the step reaches it (D8). It was `ActionScheduler.settle_all`."""
    actions_to_run_together: List[Action] = []
    if parallel_limit > 1:
        for action in ready_actions:
            if action.type_name() != MCP_ACTION_TYPE:
                actions_to_run_together.append(action)

    if len(actions_to_run_together) > 1:
        maximum_workers = min(
            parallel_limit,
            len(actions_to_run_together),
        )
        with ThreadPoolExecutor(max_workers=maximum_workers) as thread_pool:
            futures = []
            for action in actions_to_run_together:
                futures.append(thread_pool.submit(
                    contextvars.copy_context().run,
                    settle_action,
                    action,
                ))
            for future in futures:
                future.result()

    for action in ready_actions:
        was_run_together = False
        for action_run_together in actions_to_run_together:
            if action is action_run_together:
                was_run_together = True
        if len(actions_to_run_together) <= 1 or not was_run_together:
            settle_action(action)


# Used by: `code_steps`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/helpers/code_steps.py
# Used for: Runs the planned actions in dependency order, one call each.
class ActionExecutor:
    """Runs the planned actions in dependency order, one call each. An action is ready when everything it needs is settled; it is told their results. Its type picks
    the way: a tool call (the operator, or code when the plan is complete; then the result is cleaned) or any other work (the worker). A failed action does not stop the
    others: it fails the ones that need it, and the writer reads the reason from the action. The tool calls of the whole run share one budget of waiting. It was
    the step file `special/action_executor.py`; since T-11.3 the readiness rule, the scheduling of the ready actions and the worker action are in this file."""

    _activity: ContextToolActivity
    _settings: RuntimeSettings
    _asker: ActionAsker
    _worker_step: Step
    _worker_extra: Callable
    _servers: ToolServers
    _mcp: McpAction

    def __init__(self, context: CodeStepContext) -> None:
        asker = ActionAsker(context.caller, context.text)
        worker, operator, engineer = (context.steps[name] for name in (
            "cognitive_worker",
            "mcp_operator",
            "data_engineer",
        ))
        self._activity = context.activity
        self._settings = context.settings
        self._asker = asker
        self._worker_step = worker
        self._worker_extra = named_function("extra", worker.functions.extra.value)
        self._servers = context.servers
        self._mcp = McpAction(
            context.tools,
            context.servers,
            context.settings,
            context.max_mcp_calls,
            OperatorAttempts(asker, operator, context.activity, context.metrics, context.settings),
            ToolResultCleaner(asker, engineer),
            context.activity,
            context.metrics,
            named_function("extra", operator.functions.extra.value),
        )

    def run(self, state: FlowState) -> None:
        with self._activity.wait_budget(TOOL_WAIT_SECONDS):
            self._run_actions(state)

    def _run_actions(self, state: FlowState) -> None:
        if not state.actions:
            return
        self._mcp.begin()

        pending = Action.in_execution_order(state.actions)
        for action in pending:                       # the planner writes what it expects here; the real results replace it
            action.output = None
            action.error = None
        known_ids = {action.id.value for action in pending}
        results = ActionResults()

        def settle_one_action(action: Action) -> None:
            self._settle(action, state, known_ids, results)

        while pending:
            ready = [action for action in pending if is_action_ready(action, known_ids, results)]
            if not ready:
                for action in pending:
                    results.fail(action, UNRESOLVABLE)
                return
            settle_ready_actions(
                ready,
                settle_one_action,
                self._settings.parallel_actions(),
            )
            for action in ready:
                pending.remove(action)

    def _settle(self, action: Action, state: FlowState, known_ids: set, results: ActionResults) -> None:
        needed = inputs_needed_by(action)
        unknown = []
        for needed_action_id in needed:
            if needed_action_id not in known_ids:
                unknown.append(needed_action_id)
        if unknown:
            results.fail(
                action,
                UNKNOWN_DEPENDENCIES.format(ids=", ".join(unknown)),
            )
            return
        failed_inputs = []
        for needed_action_id in needed:
            if needed_action_id in results.failures:
                failed_inputs.append(needed_action_id)
        if failed_inputs:
            results.fail(
                action,
                FAILED_DEPENDENCIES.format(ids=", ".join(failed_inputs)),
            )
            return

        dependency_outputs: Dict[str, str] = {}
        if action.dependencies:
            for dependency_id in action.dependencies.values:
                dependency_outputs[dependency_id] = results.outputs[dependency_id]
        subaction_outputs: Dict[str, str] = {sub.id.value: results.outputs[sub.id.value] for sub in action.subaction_list()}
        try:
            if action.type_name() == MCP_ACTION_TYPE:
                output, error = self._mcp.run(action, state, dependency_outputs, subaction_outputs)
            else:
                output, error = self._run_worker(
                    action,
                    state,
                    dependency_outputs,
                    subaction_outputs,
                )
        except AgentFailure as failure:
            output, error = "", failure.explanation()

        if output and output.strip():
            results.succeed(action, output)
        else:
            results.fail(
                action,
                (error or "").strip() or NO_RESULT,
            )

    def _run_worker(self, action: Action, state: FlowState, dependency_outputs: Dict[str, str], subaction_outputs: Dict[str, str]) -> Tuple[str, str]:
        """An action that is not a tool call: the cognitive worker does it, told the goal and the results of the actions it needs. It was `WorkerAction`."""
        what_the_worker_is_told = self._worker_extra(
            state,
            self._servers,
            dependency_outputs,
            subaction_outputs,
        )
        return self._asker.ask(action, self._worker_step, what_the_worker_is_told)
