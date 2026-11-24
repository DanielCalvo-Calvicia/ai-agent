"""What an MCP adapter exchanges with the application. They are the domain's own classes, not copies: an adapter imports them from here and never from `domain/` (tests/test_clean_architecture.py)."""
from engine.domain.base_objects.mcp.mcp import McpServer
from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord
from engine.domain.base_objects.mcp.value_objects.tool_outcome import ToolOutcome
from engine.domain.base_objects.mcp.value_objects.tool_answer import ToolAnswer
from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition

__all__ = [
    "McpServer",
    "ToolScope",
    "ToolCallRecord",
    "ToolOutcome",
    "ToolAnswer",
    "ToolDefinition",
]
