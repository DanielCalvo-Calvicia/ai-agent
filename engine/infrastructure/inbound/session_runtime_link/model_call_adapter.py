from engine.application.dtos.inbound.model_call.model_call_request_dto import ModelCallRequestDTO
from engine.application.dtos.inbound.model_call.model_call_response_dto import ModelCallResponseDTO
from engine.application.ports.inbound.model_call_port import ModelCallPort


class ModelCallAdapter:
    """The door the runtime calls to ask a model: ONE call to ONE named model, with no retry and no fallback. It checks that it was given a call and passes it to the port."""

    _port: ModelCallPort

    def __init__(self, port: ModelCallPort) -> None:
        self._port = port

    def call(self, request: ModelCallRequestDTO) -> ModelCallResponseDTO:
        if not isinstance(request, ModelCallRequestDTO):
            raise TypeError("A model call is a ModelCallRequestDTO.")
        return self._port.call_model(request)
