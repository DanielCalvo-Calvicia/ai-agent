"""The `data` of the answers of `/session/start` and `/session/end`, made from the answers of the runtime."""
from contracts.api.microservices.ai_agent.session import AIAgentEndSessionResponse, AIAgentStartSessionResponse
from session_runtime.application.dtos.inbound.end_session.end_session_response_dto import EndSessionResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO


def start_session_answer(start_result: StartSessionResponseDTO) -> AIAgentStartSessionResponse:
    """The `data` of `POST /session/start`: the contract dataclass of the endpoint, made from the answer of the runtime."""
    return AIAgentStartSessionResponse(
        success=start_result.success,
        session_id=start_result.session_id,
        message=start_result.message,
        error_code=start_result.error_code,
    )


def end_session_answer(end_result: EndSessionResponseDTO) -> AIAgentEndSessionResponse:
    """The `data` of `POST /session/end`: the contract dataclass of the endpoint, made from the answer of the runtime."""
    return AIAgentEndSessionResponse(
        success=end_result.success,
        message=end_result.message,
        error_code=end_result.error_code,
    )
