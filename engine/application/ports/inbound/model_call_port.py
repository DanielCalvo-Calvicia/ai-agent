from abc import ABC, abstractmethod

from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO
from engine.application.dtos.inbound.model_call.model_call_response_dto import ModelCallResponseDTO


class ModelCallPort(ABC):
    """What the engine offers to call a model: ONE call to ONE named model. The retries and the fallback models are the caller's decision."""

    @abstractmethod
    def call_model(self, request: ModelCallRequestDTO) -> ModelCallResponseDTO:
        """One call. A failure is raised as `ModelCallFailed` with its kind."""
        raise NotImplementedError
