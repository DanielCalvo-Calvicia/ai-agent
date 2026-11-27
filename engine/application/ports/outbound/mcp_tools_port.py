from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolScope


# Used by: `new_model_call_adapter()`, `new_tools_adapter()`, `ModelCallPort`, `LLMOutboundPort`, `ModelCallService`, `ToolsService`, `ModelCallAdapter`,
# `handler_for()`, `resolve_tool_specs()`, `VercelAIAdapter` and 4 more; the tests also use it.
# Path: composition_root/dependencies/engine/session_runtime_link_dependencies.py, engine/application/ports/inbound/model_call_port.py,
# engine/application/ports/outbound/llm_port.py, engine/application/services/model/model_call_service.py, engine/application/services/tools/tools_service.py,
# engine/infrastructure/inbound/session_runtime_link/routes/model_call_adapter.py, engine/infrastructure/outbound/llm/shared/tools/handlers.py,
# engine/infrastructure/outbound/llm/shared/tools/resolver.py and 5 more files
# Used for: What the agent needs from the MCP servers: which tools each one offers and a way to call one.
class McpToolsPort(ABC):
    """What the agent needs from the MCP servers: which tools each one offers and a way to call one."""

    @abstractmethod
    def list_tools(self, server_name: str) -> List[ToolDefinition]:
        raise NotImplementedError

    @abstractmethod
    def call_tool(self, tool_name: str, arguments: Dict[str, Any], scope: Optional[ToolScope] = None) -> ToolAnswer:
        """Calls one tool. A tool outside `scope` is refused and no server is called. A port that cannot call a tool (a fake) raises
        NotImplementedError and the caller falls back to the LLM operator."""
        raise NotImplementedError
