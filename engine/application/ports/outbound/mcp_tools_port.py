from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolScope


# Used by: `FlowBuilder`, `RecordingModelCaller`, `StepCaller`, `ActionAsker`, `CodeStepContext`, `McpAction`, `OperatorAttempts`, `ToolCaller`,
# `FallbackCaller`, `ModelCaller` and 13 more; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/runtime/steps/code/action_asker.py, session_runtime/application/runtime/steps/code/code_step_context.py, session_runtime/application/runtime/steps/code/mcp_action.py,
# session_runtime/application/runtime/steps/code/operator_attempts.py, session_runtime/application/runtime/steps/code/tool_caller.py and 15 more files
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
