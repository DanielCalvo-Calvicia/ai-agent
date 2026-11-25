import dataclasses
from typing import Optional, Sequence, Tuple

from shared_logging import get_logger

from engine.application.dtos.outbound.llm import GenericResponse, Request, SelectedModel
from session_runtime.application.mappers.outbound.model.default_response_mapper import default_response_of
from session_runtime.application.runtime.model.parsed_answer import ParsedAnswer
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from session_runtime.domain.operations.failure.retry_rules import capacity_problem

logger = get_logger(__name__)


# Used by: `FlowBuilder`, `ModelCaller`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/model/model_caller.py
# Used for: The next models of the list of a step, once each and in order, ONLY after the chosen model was out of capacity (429, any 5xx, a timeout, no
# connection; ADR-014).
class FallbackCaller:
    """The next models of the list of a step, once each and in order, ONLY after the chosen model was out of capacity (429, any 5xx, a timeout, no connection;
    ADR-014). Any other failure never goes to another model (the same prompt and the user's data would go to another provider for nothing). A fallback model
    sees the same request as the one it replaces. Each failure is logged by model id and error type only."""

    _llm: LLMOutboundPort

    def __init__(self, llm: LLMOutboundPort) -> None:
        self._llm = llm

    def ask(self, request: Request, tools: Optional[McpToolsPort], chosen: SelectedModel, fallbacks: Sequence[SelectedModel],
            failure: Optional[BaseException], step_name: str, phase_id: int) -> Optional[Tuple[ParsedAnswer, SelectedModel]]:
        """`(the answer, the model that gave it)` of the first fallback that answers, or None."""
        if failure is None or not capacity_problem(failure):
            return None
        for other in fallbacks:
            if other.id == chosen.id:
                continue
            try:
                generic = self._llm.ask(
                    dataclasses.replace(request, model=other),
                    tools,
                )
                if not isinstance(generic, GenericResponse):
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
                continue
            logger.warning(
                "Answered by a fallback model",
                step=step_name,
                phase_id=phase_id,
                chosen_model=chosen.id,
                fallback_model=other.id,
            )
            return answer, other
        return None
