from typing import Optional, Tuple

from shared_logging import get_logger

from engine.application.dtos.outbound.llm import GenericResponse, Request
from session_runtime.application.mappers.outbound.model.default_response_mapper import default_response_of
from session_runtime.application.runtime.model.parsed_answer import ParsedAnswer
from session_runtime.application.runtime.model.retry_wait import RetryWait
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.domain.operations.failure.retry_rules import daily_quota_used_up, worth_retrying

logger = get_logger(__name__)


# Used by: `FlowBuilder`, `ModelCaller`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/model/model_caller.py
# Used for: Asks ONE model, again after a failure that can get better: up to `AI_AGENT_MAX_ATTEMPTS` tries in all, waiting a little after a lack of capacity.
class RetryingCaller:
    """Asks ONE model, again after a failure that can get better: up to `AI_AGENT_MAX_ATTEMPTS` tries in all, waiting a little after a lack of capacity. It does not
    ask again when the error cannot get better (a bad request, a refused key, an unknown model) or when the quota of the DAY is gone. **An answer the domain
    refuses (`InvalidValue`, a `ValueError`) is retried like any other, then fails** (Q13-1 A). What happens after the tries is the caller's."""

    _llm: LLMOutboundPort
    _settings: RuntimeSettings
    _wait: RetryWait

    def __init__(self, llm: LLMOutboundPort, settings: RuntimeSettings, retry_wait: RetryWait) -> None:
        self._llm = llm
        self._settings = settings
        self._wait = retry_wait

    def ask(self, request: Request, tools: Optional[McpToolsPort], step_name: str, phase_id: int) -> Tuple[Optional[ParsedAnswer], Optional[BaseException]]:
        """`(the answer, None)` or `(None, the last error)`. The answer is read INSIDE the attempt: one the domain refuses is retried on this same model."""
        attempts = self._settings.max_attempts()
        failure: Optional[BaseException] = None
        for attempt in range(1, attempts + 1):
            try:
                generic = self._llm.ask(request, tools)
                if not isinstance(generic, GenericResponse):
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
                self._wait.wait(attempt, error)
                continue
            return answer, None
        return None, failure
