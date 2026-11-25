from typing import Optional

from engine.application.dtos.outbound.llm import GenericResponse, Request
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.application.services.model.model_call_failed import ModelCallFailed
from engine.domain.operations.failure.classify_failure import classify_failure


class ModelCallService:
    """ONE call to ONE model (the one the request names). It classifies a failure (`ModelCallFailed.kind`) and retries nothing: the retries and the fallback models are the
    runtime's decision (Q14)."""

    _llm: LLMOutboundPort

    def __init__(self, llm: LLMOutboundPort) -> None:
        self._llm = llm

    def call(self, request: Request, tools: Optional[McpToolsPort] = None) -> GenericResponse:
        """The generic response of one call, or `ModelCallFailed`."""
        try:
            answer = self._llm.ask(request, tools)
            if not isinstance(answer, GenericResponse):
                raise TypeError("Invalid response type")
        except Exception as error:
            raise ModelCallFailed(
                classify_failure(error),
                error,
            ) from error
        return answer
