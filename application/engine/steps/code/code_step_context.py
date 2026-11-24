from dataclasses import dataclass, field
from typing import Mapping, Optional

from application.engine.llm.step_caller import StepCaller
from application.engine.metrics.message_metrics import MessageMetrics
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.application.ports.outbound.random_port import RandomPort
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from engine.application.services.tools.context_tool_activity import ContextToolActivity
from engine.application.services.tools.tool_servers import ToolServers
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import DEFAULT_MOVEMENT_LIMITS, MovementLimits
from engine.domain.base_objects.step.step import Step


# Used by: `FlowBuilder`, `ActionExecutor`, `GestureBuilder`, `build_code_step()`, `MotionValidator`, `ToolCaller`; the tests also use it.
# Path: application/engine/flow/flow_builder.py, application/engine/steps/code/action_executor.py, application/engine/steps/code/gesture_builder.py,
# application/engine/steps/code/helpers/code_steps.py, application/engine/steps/code/motion_validator.py, application/engine/steps/code/tool_caller.py
# Used for: Everything a code step may need to run, given by the flow builder: the caller of the models, the servers the step may use and the tools port it sees
# (both already limited by its scope), the channel the MCP adapter reports into, ...
@dataclass(frozen=True)
class CodeStepContext:
    """Everything a code step may need to run, given by the flow builder: the caller of the models, the servers the step may use and the tools port it sees (both
    already limited by its scope), the channel the MCP adapter reports into, the metrics of the message, the settings (tries, tool calls, speech) and the text writer, the
    declarations of the steps the action executor runs (`cognitive_worker`, `mcp_operator`, `data_engineer`), the number of tool calls the profile allows (None: the
    variable decides, Q13-7), the generator of the gestures, and the limits of a movement. A step takes what it needs and nothing else."""
    caller: StepCaller
    servers: ToolServers
    tools: Optional[McpToolsPort]
    activity: ContextToolActivity
    metrics: MessageMetrics
    settings: AgentSettings
    text: ModelInputText
    steps: Mapping[str, Step] = field(default_factory=dict)
    max_mcp_calls: Optional[int] = None
    random: Optional[RandomPort] = None
    limits: MovementLimits = DEFAULT_MOVEMENT_LIMITS
