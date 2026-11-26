from shared_logging import get_logger

from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.domain.base_objects.session_objects.flow_run.value_objects.runnable_step import RunnableStep
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from engine.domain.operations.failure.failure_kind import FailureKind

logger = get_logger(__name__)


# Used by: `FlowRunner`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/selector/flow_builder.py
# Used for: Runs a step again while its answer says `retry` or `error`, up to `AI_AGENT_MAX_ATTEMPTS` runs in all, when the place of the step in the flow asks
# for it (`retry_on_status`).
class StepAttempts:
    """Runs a step again while its answer says `retry` or `error`, up to `AI_AGENT_MAX_ATTEMPTS` runs in all, when the place of the step in the flow asks for it
    (`retry_on_status`). A step that keeps saying so is a failure (`reported_error`): the model marked its own answer as an error and kept failing."""

    _settings: RuntimeSettings

    def __init__(self, settings: RuntimeSettings) -> None:
        self._settings = settings

    def run(self, step: RunnableStep, state: FlowState) -> None:
        attempts = self._settings.max_attempts()
        for attempt in range(1, attempts + 1):
            step.run(state)
            if not (step.retry_on_status and state.next_step_says_retry()):
                return
            logger.warning("Step reported retry or error", step=step.name, attempt=attempt)
        raise AgentFailure(FailureKind.REPORTED_ERROR, step.name)
