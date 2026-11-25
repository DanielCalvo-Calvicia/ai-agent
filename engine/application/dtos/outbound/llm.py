"""What an LLM adapter exchanges with the application. They are the domain's own classes, not copies: an adapter imports them from here and never from `domain/` (tests/test_clean_architecture.py)."""
from engine.domain.base_objects.llm.request.request import Request
from engine.domain.base_objects.llm.request.message.message import Message
from engine.domain.base_objects.llm.request.message.value_objects.role import Role
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.llm._shared.value_objects.generic_response import GenericResponse
from engine.domain.base_objects.llm._shared.value_objects.response_metadata import ResponseMetadata
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from engine.domain.base_objects.llm._shared.value_objects.tokens_usage import TokensUsage

__all__ = [
    "Request",
    "Message",
    "Role",
    "ToolDefinition",
    "GenericResponse",
    "ResponseMetadata",
    "SelectedModel",
    "TokensUsage",
]
