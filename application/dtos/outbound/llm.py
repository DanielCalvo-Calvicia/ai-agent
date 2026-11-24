"""What an LLM adapter exchanges with the application. They are the domain's own classes, not copies: an adapter imports them from here and never from `domain/` (tests/test_clean_architecture.py)."""
from domain.base_objects.llm.request.request import Request
from domain.base_objects.llm.request.message.message import Message
from domain.base_objects.llm.request.message.value_objects.role import Role
from domain.base_objects.llm.request.tool.tool import ToolDefinition
from domain.base_objects.llm.response.response import Response
from domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from domain.base_objects.llm._shared.entities.tokens_usage import TokensUsage

__all__ = [
    "Request",
    "Message",
    "Role",
    "ToolDefinition",
    "Response",
    "SelectedModel",
    "TokensUsage",
]
