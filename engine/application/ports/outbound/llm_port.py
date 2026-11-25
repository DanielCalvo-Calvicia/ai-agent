from abc import ABC, abstractmethod
from typing import Optional

from engine.application.dtos.outbound.llm import GenericResponse, Request
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


# Used by: `FlowBuilder`, `SessionService`, `FallbackCaller`, `RetryingCaller`, `OutboundAdapters`, `VercelAIAdapter`, `MockLLM`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/session/session_service.py, session_runtime/application/runtime/model/fallback_caller.py,
# session_runtime/application/runtime/model/retrying_caller.py, composition_root/outbound_adapters.py, engine/infrastructure/outbound/llm/vercel/adapter.py, scripts/mock_llm.py
# Used for: the port through which the application asks a language model for an answer and checks that a provider is configured.
class LLMOutboundPort(ABC):
    @abstractmethod
    def ask(self, request: Request, tools: Optional[McpToolsPort] = None) -> GenericResponse:
        """One stateless call. `request.tools` are the tools the model is told about; `tools` is what runs them when the model asks (the scoped tools of
        the step), so no tool outside the scope can run."""
        raise NotImplementedError

    @abstractmethod
    def is_available(self) -> bool:
        """True if a provider is configured well enough to attempt a call. No network call is made."""
        raise NotImplementedError
