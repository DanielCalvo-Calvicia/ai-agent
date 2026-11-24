from typing import Any, List

from ai_sdk.types import CoreSystemMessage, CoreUserMessage

from engine.application.dtos.outbound.llm import Request


def build_messages(request: Request) -> List[Any]:
    """The ai_sdk messages of a request: the system prompt (when there is one) and the user message."""
    messages: List[Any] = []
    if request.system_prompt:
        messages.append(CoreSystemMessage(content=request.system_prompt.content.value))
    messages.append(CoreUserMessage(content=request.message.content.value))
    return messages
