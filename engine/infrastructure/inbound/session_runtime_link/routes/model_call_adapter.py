from engine.infrastructure.inbound.session_runtime_link.helpers.require_type import require_type
from typing import Optional

from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO
from engine.application.dtos.inbound.model_call.model_call_response_dto import ModelCallResponseDTO
from engine.application.ports.inbound.model_call_port import ModelCallPort
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


# Used by: `new_model_call_adapter()`, `SessionRuntimeLinkHandler`, `ModelLinkAdapter`; the tests also use it.
# Path: composition_root/dependencies/engine/session_runtime_link_dependencies.py,
# engine/infrastructure/inbound/session_runtime_link/session_runtime_link_handler.py, session_runtime/infrastructure/outbound/engine_link/model_adapter.py
# Used for: The door the runtime calls to ask a model: ONE call to ONE named model, with no retry and no fallback.
class ModelCallAdapter:
    """The door the runtime calls to ask a model: ONE call to ONE named model, with no retry and no fallback. It checks that it was given a call and passes it to the port."""

    _port: ModelCallPort

    def __init__(self, port: ModelCallPort) -> None:
        self._port = port

    def call(self, request: ModelCallRequestDTO, tools: Optional[McpToolsPort] = None) -> ModelCallResponseDTO:
        require_type(
            request,
            ModelCallRequestDTO,
            "A model call is a ModelCallRequestDTO.",
        )
        return self._port.call_model(request, tools)

    def is_available(self) -> bool:
        return self._port.is_available()
