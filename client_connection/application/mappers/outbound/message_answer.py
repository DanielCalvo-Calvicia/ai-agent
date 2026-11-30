from dataclasses import asdict
from typing import Any, Dict

from contracts.api.microservices.ai_agent.decision import MotorDirective
from contracts.api.microservices.ai_agent.session import AIAgentMessageResponse


# Used by: `SessionRoutes`; the tests also use it.
# Path: client_connection/infrastructure/inbound/rest/routes/session_routes.py
# Used for: The `data` of the answer of /session/message: the reply, the movements to run (the ones asked for, or the gesture of the reply) and which flow
# answered, as the contract has it, plus the fields of a profile request only when they ...
class MessageAnswer:
    """The `data` of the answer of /session/message: the reply, the movements to run (the ones asked for, or the gesture of the reply) and which flow answered, as the
    contract has it, plus the fields of a profile request only when they apply: `profile` when the request named one, `output` when the whole Response was asked for,
    `pause_id` when a question waits, `discarded_pause` when one was dropped. A request that uses none of them gets exactly the answer it always got. (The vendored contract
    has none of these fields yet; the contract is the maintainer's, later.)"""

    @staticmethod
    def data_of(message_result) -> Dict[str, Any]:
        answer = asdict(MessageAnswer._contract_answer(message_result))
        for key in ("profile", "output", "pause_id"):
            field_value = getattr(message_result, key, None)
            if field_value:
                answer[key] = field_value
        if getattr(message_result, "discarded_pause", False):
            answer["discarded_pause"] = True
        return answer

    @staticmethod
    def _contract_answer(message_result) -> AIAgentMessageResponse:
        directives = []
        for movement in message_result.movements:
            directive = MotorDirective(
                arm=movement.arm,
                degrees=movement.degrees,
                direction=movement.direction,
                pause_seconds=movement.pause_seconds,
            )
            directives.append(directive)
        return AIAgentMessageResponse(
            success=message_result.success,
            response=message_result.response,
            message=message_result.message,
            error_code=message_result.error_code,
            directives=tuple(directives),
            awaiting_user_input=message_result.awaiting_user_input,
            flow=message_result.flow or None,
            gesture=message_result.gesture,
        )
