from abc import ABC, abstractmethod
from typing import Optional

from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.application.dtos.outbound.model.model_request_dto import ModelRequestDTO


# Used by: `new_profile_runner()`, `new_session_service()`, `FallbackCaller`, `RetryingCaller`, `SessionService`, `ConfigurationSelector`, `FlowBuilder`,
# `ModelLinkAdapter`.
# Path: composition_root/dependencies/session_runtime/profile_dependencies.py, composition_root/dependencies/session_runtime/session_dependencies.py,
# session_runtime/application/runtime/model/fallback_caller.py, session_runtime/application/runtime/model/retrying_caller.py,
# session_runtime/application/runtime/session/session_service.py, session_runtime/application/selector/configuration_selector.py,
# session_runtime/application/selector/flow_builder.py, session_runtime/infrastructure/outbound/engine_link/model_adapter.py
# Used for: What the runtime asks of the engine to call a model: ONE call to ONE named model.
class ModelPort(ABC):
    """What the runtime asks of the engine to call a model: ONE call to ONE named model. The retries, the waits and the fallback models are the runtime's decision; a failure is
    raised as the error of the provider, as it came."""

    @abstractmethod
    def ask(self, request: ModelRequestDTO, tools: Optional[ToolsPort] = None) -> ModelAnswerDTO:
        """One call. `tools` is what runs the tools the model asks for (the scoped tools of the step; it becomes the runtime's own tools port in T-12.17)."""
        raise NotImplementedError

    @abstractmethod
    def is_available(self) -> bool:
        """True if a provider is configured well enough to attempt a call. No network call is made."""
        raise NotImplementedError
