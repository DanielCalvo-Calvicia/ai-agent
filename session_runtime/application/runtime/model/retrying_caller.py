from typing import Optional, Tuple

from shared_logging import get_logger

from engine.domain.base_objects.llm.request.request import Request
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.application.mappers.outbound.model.default_response_mapper import default_response_of
from session_runtime.application.mappers.outbound.model.model_request_mapper import model_request_of
from session_runtime.application.ports.outbound.model_call_observer_port import ModelCallObserverPort
from session_runtime.application.ports.outbound.model_port import ModelPort
from session_runtime.application.runtime.model.parsed_answer import ParsedAnswer
from session_runtime.application.runtime.model.retry_wait import RetryWait
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from engine.domain.operations.failure.classify_failure import classify_failure
from session_runtime.domain.operations.failure.retry_rules import daily_quota_used_up, worth_retrying

logger = get_logger(__name__)


# Used by: `ModelCaller`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/model/model_caller.py, session_runtime/application/selector/flow_builder.py
# Used for: Asks ONE model, again after a failure that can get better: up to `AI_AGENT_MAX_ATTEMPTS` tries in all, waiting a little after a lack of capacity.
class RetryingCaller:
    """Asks ONE model, again after a failure that can get better: up to `AI_AGENT_MAX_ATTEMPTS` tries in all, waiting a little after a lack of capacity. It does not
    ask again when the error cannot get better (a bad request, a refused key, an unknown model) or when the quota of the DAY is gone. **An answer the domain
    refuses (`InvalidValue`, a `ValueError`) is retried like any other, then fails** (Q13-1 A). What happens after the tries is the caller's."""

    _model: ModelPort
    _settings: RuntimeSettings
    _wait: RetryWait

    def __init__(self, model: ModelPort, settings: RuntimeSettings, retry_wait: RetryWait) -> None:
        self._model = model
        self._settings = settings
        self._wait = retry_wait

    def ask(self, request: Request, tools: Optional[ToolsPort], step_name: str, phase_id: int,
            observer: Optional[ModelCallObserverPort] = None) -> Tuple[Optional[ParsedAnswer], Optional[BaseException]]:
        """`(the answer, None)` or `(None, the last error)`. The answer is read INSIDE the attempt: one the domain refuses is retried on this same model."""
        attempts = self._settings.max_attempts()
        failure: Optional[BaseException] = None
        for attempt in range(1, attempts + 1):
            try:
                generic = self._model.ask(
                    model_request_of(request),
                    tools,
                )
                if not isinstance(generic, ModelAnswerDTO):
                    raise TypeError("Invalid response type")
                answer = ParsedAnswer(
                    default_response_of(generic),
                    generic,
                )
            except Exception as error:
                failure = error
                if attempt == attempts or not worth_retrying(error) or daily_quota_used_up(error):
                    break
                logger.warning(
                    "LLM call failed, trying again",
                    step=step_name,
                    phase_id=phase_id,
                    attempt=attempt,
                    error_type=type(error).__name__,
                )
                if observer is not None:
                    observer.retrying(
                        request.model.id,
                        attempt,
                        type(error).__name__,
                        classify_failure(error).value,
                    )
                self._wait.wait(attempt, error)
                continue
            return answer, None
        return None, failure
