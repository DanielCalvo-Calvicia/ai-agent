from typing import Callable

import anyio.to_thread
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from session_runtime.application.dtos.inbound.end_session.end_session_request_dto import EndSessionRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.start_session.start_session_request_dto import StartSessionRequestDTO
from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from contracts.api.microservices.ai_agent.session import AIAgentEndSessionResponse, AIAgentStartSessionResponse
from client_connection.application.mappers.inbound.http_request_mapper import with_correlation_id
from client_connection.infrastructure.inbound.http.envelope import Envelope
from client_connection.application.mappers.outbound.message_answer import MessageAnswer

_ACTION_LABELS = {
    "start_session": "start session",
    "end_session": "end session",
    "message_received": "process message",
}


def _openapi_responses(action: str, outcome: str, message, example_data: dict) -> dict:
    """The OpenAPI description of the answers of a session route."""
    return {
        200: {
            "description": outcome,
            "content": {"application/json": {"example": {
                "action": action,
                "status": "success",
                "status_code": 200,
                "message": message,
                "data": {**example_data, "success": True, "error_code": None},
                "timestamp": 1743850800.0,
            }}},
        },
        422: {"description": "Validation error: missing or invalid fields"},
        500: {"description": "Internal server error"},
    }


# Used by: `new_app()`.
# Path: composition_root/dependencies/client_connection/routes_dependencies.py
# Used for: POST /session/start, /session/message and /session/end.
class SessionRoutes:
    """POST /session/start, /session/message and /session/end. Only translates between HTTP and the SessionRuntimePort."""

    app: FastAPI
    session_port: SessionRuntimePort

    def __init__(self, app: FastAPI, session_port: SessionRuntimePort) -> None:
        self.app = app
        self.session_port = session_port
        self.register()

    def register(self) -> None:
        @self.app.post(
            "/session/start",
            tags=["Session"],
            summary="Start a new session",
            description="Creates a new user session and returns a unique session ID. The session must be started before sending messages.",
            responses=_openapi_responses(
                "start_session",
                "Session started successfully",
                "Session started successfully.",
                {"session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"},
            ),
        )
        async def start_session(Request: StartSessionRequestDTO):
            def start_answer(start_result):
                return AIAgentStartSessionResponse(
                    success=start_result.success,
                    session_id=start_result.session_id,
                    message=start_result.message,
                    error_code=start_result.error_code,
                )

            return await self._handle(
                "start_session",
                self.session_port.start_session,
                with_correlation_id(Request),
                to_data=start_answer,
            )

        @self.app.post(
            "/session/end",
            tags=["Session"],
            summary="End an existing session",
            description="Terminates a session by its ID. After ending, the session ID can no longer be used to send messages.",
            responses=_openapi_responses(
                "end_session",
                "Session ended (check data.success for outcome)",
                "Session ended successfully.",
                {},
            ),
        )
        async def end_session(Request: EndSessionRequestDTO):
            def end_answer(end_result):
                return AIAgentEndSessionResponse(
                    success=end_result.success,
                    message=end_result.message,
                    error_code=end_result.error_code,
                )

            return await self._handle(
                "end_session",
                self.session_port.end_session,
                with_correlation_id(Request),
                to_data=end_answer,
            )

        @self.app.post(
            "/session/message",
            tags=["Session"],
            summary="Send a message to an active session",
            description="Sends a user message to the AI agent within an active session. The message runs ONE profile (the `profile` field, with its `token`; "
                        "none: `default`) and its flow answers (data.flow). data.directives are the arm movements to run, in order. `inputs` carry what an "
                        "earlier profile returned, `return` asks for the whole Response (data.output), `pause_id` answers a question (data.pause_id). When it "
                        "could not be processed, status is 'error', data.response is an apology, data.message tells why and data.error_code says which.",
            responses=_openapi_responses(
                "message_received",
                "Message processed (check data.success for outcome)",
                None,
                {"response": "The answer to your question is..."},
            ),
        )
        async def message_received(Request: MessageReceivedRequestDTO):
            # The whole agent flow is synchronous (several LLM calls, one after another). It runs in a worker thread so the event loop keeps serving other requests.
            return await self._handle(
                "message_received",
                self.session_port.message_received,
                with_correlation_id(Request),
                to_data=MessageAnswer.data_of,
                in_thread=True,
                error_when_not_successful=True,
            )

    async def _handle(self, action: str, call: Callable, request, to_data, in_thread: bool = False, error_when_not_successful: bool = False) -> JSONResponse:
        try:
            if in_thread:
                outcome = await anyio.to_thread.run_sync(call, request)
            else:
                outcome = call(request)
            ok = outcome.success or not error_when_not_successful
            return Envelope.success(
                action,
                outcome.message,
                to_data(outcome),
                ok=ok,
            )
        except Exception as handling_error:
            return Envelope.failure(
                action,
                f"Failed to {_ACTION_LABELS[action]}: {str(handling_error)}",
            )
