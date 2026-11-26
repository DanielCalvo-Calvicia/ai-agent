from typing import Optional

from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO
from engine.application.dtos.inbound.model_call.model_call_response_dto import ModelCallResponseDTO
from engine.application.dtos.outbound.llm import GenericResponse, Request
from engine.application.mappers.inbound.model_call.model_call_mappers import model_call_response_of, request_of
from engine.application.ports.inbound.model_call_port import ModelCallPort
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.application.services.model.model_call_failed import ModelCallFailed
from engine.domain.operations.failure.classify_failure import classify_failure


# Used by: `new_model_call_adapter()`; the tests also use it.
# Path: composition_root/dependencies/engine/session_runtime_link_dependencies.py
# Used for: ONE call to ONE model (the one the request names).
class ModelCallService(ModelCallPort):
    """ONE call to ONE model (the one the request names). It classifies a failure (`ModelCallFailed.kind`) and retries nothing: the retries and the fallback models are the
    runtime's decision (Q14)."""

    _llm: LLMOutboundPort
    _tools: Optional[McpToolsPort]

    def __init__(self, llm: LLMOutboundPort, tools: Optional[McpToolsPort] = None) -> None:
        self._llm = llm
        self._tools = tools

    def call_model(self, request: ModelCallRequestDTO, tools: Optional[McpToolsPort] = None) -> ModelCallResponseDTO:
        """The door: a call as plain data, ONE call to the model it names. A request the domain refuses (an unknown model, an empty message) raises `InvalidValue` before any model is called."""
        generic = self.call(
            request_of(request),
            tools if tools is not None else self._tools,
        )
        return model_call_response_of(generic)

    def is_available(self) -> bool:
        return self._llm.is_available()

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
