from abc import ABC, abstractmethod
from typing import Optional

from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.application.dtos.outbound.model.model_request_dto import ModelRequestDTO


class ModelPort(ABC):
    """What the runtime asks of the engine to call a model: ONE call to ONE named model. The retries, the waits and the fallback models are the runtime's decision; a failure is
    raised as the error of the provider, as it came."""

    @abstractmethod
    def ask(self, request: ModelRequestDTO, tools: Optional[McpToolsPort] = None) -> ModelAnswerDTO:
        """One call. `tools` is what runs the tools the model asks for (the scoped tools of the step; it becomes the runtime's own tools port in T-12.17)."""
        raise NotImplementedError

    @abstractmethod
    def is_available(self) -> bool:
        """True if a provider is configured well enough to attempt a call. No network call is made."""
        raise NotImplementedError
