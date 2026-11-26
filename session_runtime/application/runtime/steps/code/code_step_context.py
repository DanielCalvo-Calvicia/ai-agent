from dataclasses import dataclass, field
from typing import Mapping, Optional

from session_runtime.application.runtime.llm.step_caller import StepCaller
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.ports.outbound.random_port import RandomPort
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.domain.operations.prompting.model_input_text import ModelInputText
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import DEFAULT_MOVEMENT_LIMITS, MovementLimits
from engine.domain.base_objects.step.step import Step


# Used by: `ActionExecutor`, `GestureBuilder`, `build_code_step()`, `MotionValidator`, `ToolCaller`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/action_executor.py, session_runtime/application/runtime/steps/code/gesture_builder.py,
# session_runtime/application/runtime/steps/code/helpers/code_steps.py, session_runtime/application/runtime/steps/code/motion_validator.py,
# session_runtime/application/runtime/steps/code/tool_caller.py, session_runtime/application/selector/flow_builder.py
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
    tools: Optional[ToolsPort]
    activity: ContextToolActivity
    metrics: MessageMetrics
    settings: RuntimeSettings
    text: ModelInputText
    steps: Mapping[str, Step] = field(default_factory=dict)
    max_mcp_calls: Optional[int] = None
    random: Optional[RandomPort] = None
    limits: MovementLimits = DEFAULT_MOVEMENT_LIMITS
