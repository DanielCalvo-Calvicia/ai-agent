import dataclasses
from typing import Optional, Sequence, Tuple

from shared_logging import get_logger

from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from engine.domain.base_objects.llm.request.request import Request
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.application.mappers.outbound.model.default_response_mapper import default_response_of
from session_runtime.application.mappers.outbound.model.model_request_mapper import model_request_of
from session_runtime.application.ports.outbound.model_call_observer_port import ModelCallObserverPort
from session_runtime.application.ports.outbound.model_port import ModelPort
from session_runtime.application.runtime.model.parsed_answer import ParsedAnswer
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.domain.operations.failure.retry_rules import capacity_problem

logger = get_logger(__name__)


# Used by: `ModelCaller`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/model/model_caller.py, session_runtime/application/selector/flow_builder.py
# Used for: The next models of the list of a step, once each and in order, ONLY after the chosen model was out of capacity (429, any 5xx, a timeout, no
# connection; ADR-014).
class FallbackCaller:
    """The next models of the list of a step, once each and in order, ONLY after the chosen model was out of capacity (429, any 5xx, a timeout, no connection;
    ADR-014). Any other failure never goes to another model (the same prompt and the user's data would go to another provider for nothing). A fallback model
    sees the same request as the one it replaces. Each failure is logged by model id and error type only."""

    _model: ModelPort

    def __init__(self, model: ModelPort) -> None:
        self._model = model

    def ask(self, request: Request, tools: Optional[ToolsPort], chosen: SelectedModel, fallbacks: Sequence[SelectedModel],
            failure: Optional[BaseException], step_name: str, phase_id: int,
            observer: Optional[ModelCallObserverPort] = None) -> Optional[Tuple[ParsedAnswer, SelectedModel]]:
        """`(the answer, the model that gave it)` of the first fallback that answers, or None."""
        if failure is None or not capacity_problem(failure):
            return None
        for other in fallbacks:
            if other.id == chosen.id:
                continue
            try:
                generic = self._model.ask(
                    model_request_of(dataclasses.replace(request, model=other)),
                    tools,
                )
                if not isinstance(generic, ModelAnswerDTO):
                    raise TypeError("Invalid response type")
                answer = ParsedAnswer(
                    default_response_of(generic),
                    generic,
                )
            except Exception as error:
                logger.warning(
                    "Fallback model failed too",
                    step=step_name,
                    phase_id=phase_id,
                    fallback_model=other.id,
                    error_type=type(error).__name__,
                )
                if observer is not None:
                    observer.fell_back(
                        chosen.id,
                        other.id,
                        True,
                        type(error).__name__,
                    )
                continue
            logger.warning(
                "Answered by a fallback model",
                step=step_name,
                phase_id=phase_id,
                chosen_model=chosen.id,
                fallback_model=other.id,
            )
            if observer is not None:
                observer.fell_back(chosen.id, other.id, False, "")
            return answer, other
        return None
