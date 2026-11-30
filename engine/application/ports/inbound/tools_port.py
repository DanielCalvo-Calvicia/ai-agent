from abc import ABC, abstractmethod
from typing import List

from engine.application.dtos.inbound.tools.tool_answer_dto import ToolAnswerDTO
from engine.application.dtos.inbound.tools.tool_call_request_dto import ToolCallRequestDTO
from engine.application.dtos.inbound.tools.tool_definition_dto import ToolDefinitionDTO


# Used by: `ToolsService`, `ToolsAdapter`.
# Path: engine/application/services/tools/tools_service.py, engine/infrastructure/inbound/session_runtime_link/routes/tools_adapter.py
# Used for: What the engine offers about tools: which tools a server offers and a call of one inside a scope.
class ToolsPort(ABC):
    """What the engine offers about tools: which tools a server offers and a call of one inside a scope. Nothing here carries an argument or an answer into a log."""

    @abstractmethod
    def list_tools(self, server_name: str) -> List[ToolDefinitionDTO]:
        """The tools a server offers (none when it is down or none is allowed)."""
        raise NotImplementedError

    @abstractmethod
    def call_tool(self, request: ToolCallRequestDTO) -> ToolAnswerDTO:
        """Calls one tool inside the scope of the request; a tool outside it is refused and no server is called."""
        raise NotImplementedError
