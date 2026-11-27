from abc import ABC, abstractmethod
from typing import Optional

from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO
from engine.application.dtos.inbound.model_call.model_call_response_dto import ModelCallResponseDTO
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


# Used by: `ModelCallService`, `ModelCallAdapter`.
# Path: engine/application/services/model/model_call_service.py, engine/infrastructure/inbound/session_runtime_link/routes/model_call_adapter.py
# Used for: What the engine offers to call a model: ONE call to ONE named model.
class ModelCallPort(ABC):
    """What the engine offers to call a model: ONE call to ONE named model. The retries and the fallback models are the caller's decision."""

    @abstractmethod
    def call_model(self, request: ModelCallRequestDTO, tools: Optional[McpToolsPort] = None) -> ModelCallResponseDTO:
        """One call. `tools` is what runs the tools the model asks for (the scoped tools of the step); it goes away when the runtime has a tools door of its own (T-12.17).
        A failure is raised as `ModelCallFailed` with its kind."""
        raise NotImplementedError

    @abstractmethod
    def is_available(self) -> bool:
        """True if a provider is configured well enough to attempt a call. No network call is made."""
        raise NotImplementedError
