from typing import Optional

from session_runtime.application.ports.outbound.tools_port import ToolsPort
from engine.infrastructure.inbound.session_runtime_link.routes.model_call_adapter import ModelCallAdapter
from session_runtime.application.dtos.outbound.model.model_answer_dto import ModelAnswerDTO
from session_runtime.application.dtos.outbound.model.model_request_dto import ModelRequestDTO
from session_runtime.application.mappers.outbound.model.model_link_mappers import engine_call_of, model_answer_of
from session_runtime.application.ports.outbound.model_port import ModelPort


# Used by: `model_link()`; the tests also use it.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The runtime's model port, answered by the engine's model door: it maps the request, makes the one call and maps the answer.
class ModelLinkAdapter(ModelPort):
    """The runtime's model port, answered by the engine's model door: it maps the request, makes the one call and maps the answer. The engine wraps the error of a provider
    with its kind (`cause` is the error as it came); the runtime's rules (retry, wait, fallback) read the error as it came, so the adapter raises the cause."""

    _door: ModelCallAdapter

    def __init__(self, door: ModelCallAdapter) -> None:
        self._door = door

    def ask(self, request: ModelRequestDTO, tools: Optional[ToolsPort] = None) -> ModelAnswerDTO:
        try:
            engine_answer = self._door.call(
                engine_call_of(request),
                tools,
            )
        except Exception as error:
            cause = getattr(error, "cause", None)
            if isinstance(cause, BaseException):
                raise cause from None
            raise
        return model_answer_of(engine_answer)

    def is_available(self) -> bool:
        return self._door.is_available()
