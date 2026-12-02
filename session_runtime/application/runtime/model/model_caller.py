from typing import Optional, Sequence

from shared_logging import get_logger

from engine.domain.base_objects.llm.request.request import Request
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from session_runtime.application.runtime.model.fallback_caller import FallbackCaller
from session_runtime.application.runtime.model.model_answer import ModelAnswer
from session_runtime.application.runtime.model.retrying_caller import RetryingCaller
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.model_call_observer_port import ModelCallObserverPort
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.domain.operations.failure.agent_failure import AgentFailure
from engine.domain.operations.failure.classify_failure import classify_failure

logger = get_logger(__name__)


# Used by: `RecordingModelCaller`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/selector/flow_builder.py
# Used for: The call of ONE step to a model with everything around it: the retries of the chosen model, then the fallback models after a lack of capacity, and
# its time (retries, waits and fallback included).
class ModelCaller:
    """The call of ONE step to a model with everything around it: the retries of the chosen model, then the fallback models after a lack of capacity, and its time (retries,
    waits and fallback included). It records nothing: it gives back a `ModelAnswer` and the caller decides. When nothing answers, an `AgentFailure` says what happened to the
    chosen model and in which step. It was `PhaseRunner.send`."""

    _retrying: RetryingCaller
    _fallback: FallbackCaller
    _clock: ClockPort

    def __init__(self, retrying: RetryingCaller, fallback: FallbackCaller, clock: ClockPort) -> None:
        self._retrying = retrying
        self._fallback = fallback
        self._clock = clock

    def _ms(self, began: float) -> int:
        """The milliseconds since `began`: the retries, the waits and the fallback model included."""
        return max(
            0,
            round((self._clock.monotonic() - began) * 1000),
        )

    def send(self, request: Request, step_name: str, phase_id: int, model: SelectedModel, fallbacks: Sequence[SelectedModel] = (),
             tools: Optional[ToolsPort] = None, observer: Optional[ModelCallObserverPort] = None) -> ModelAnswer:
        started_ns, began = self._clock.time_ns(), self._clock.monotonic()

        answer, failure = self._retrying.ask(request, tools, step_name, phase_id, observer)
        answered_by = model
        if answer is None:
            fallen_back = self._fallback.ask(
                request,
                tools,
                model,
                fallbacks,
                failure,
                step_name,
                phase_id,
                observer,
            )
            if fallen_back is not None:
                answer, answered_by = fallen_back
        if answer is not None:
            return ModelAnswer(
                answer.response,
                answered_by,
                started_ns,
                self._clock.time_ns(),
                self._ms(began),
                answer.generic,
            )

        # a step that fails has its time in the log too: how long it waited and tried before it gave up (no text, no value)
        logger.warning(
            "LLM step failed",
            step=step_name,
            phase_id=phase_id,
            model=model.id,
            error_type=type(failure).__name__,
            duration_ms=self._ms(began),
        )
        raise AgentFailure(
            classify_failure(failure),
            step_name,
            failure,
        ) from failure
