from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition
from engine.domain.base_objects.mcp.value_objects.tool_answer import ToolAnswer
from engine.domain.base_objects.mcp.value_objects.tool_scope import ToolScope


# Used by: `new_profile_runner()`, `ModelPort`, `RecordingModelCaller`, `StepCaller`, `FallbackCaller`, `ModelCaller`, `RetryingCaller`, `ActionAsker`,
# `CodeStepContext`, `McpAction` and 11 more; the tests also use it.
# Path: composition_root/dependencies/session_runtime/profile_dependencies.py, session_runtime/application/ports/outbound/model_port.py,
# session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/runtime/model/fallback_caller.py, session_runtime/application/runtime/model/model_caller.py,
# session_runtime/application/runtime/model/retrying_caller.py, session_runtime/application/runtime/steps/code/action_asker.py and 13 more files
# Used for: What the runtime asks of the engine about tools: which tools each server offers and a way to call one inside a scope.
class ToolsPort(ABC):
    """What the runtime asks of the engine about tools: which tools each server offers and a way to call one inside a scope. The tools and the answers are the shared kernel
    (`engine/domain`); no argument and no answer of a tool is ever logged."""

    @abstractmethod
    def list_tools(self, server_name: str) -> List[ToolDefinition]:
        raise NotImplementedError

    @abstractmethod
    def call_tool(self, tool_name: str, arguments: Dict[str, Any], scope: Optional[ToolScope] = None) -> ToolAnswer:
        """Calls one tool. A tool outside `scope` is refused and no server is called."""
        raise NotImplementedError
