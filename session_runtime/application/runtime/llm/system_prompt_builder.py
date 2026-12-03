from typing import Optional

from engine.domain.base_objects.llm.request.message.message import Message
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.resource_port import ResourcePort
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from session_runtime.domain.operations.prompting.build_system_prompt import build_system_prompt

GENERIC_PROMPT_FILE = "prompts/0_generic_prompt.txt"      # the rules that apply to every step (it was "phase 0")
CAPABILITIES_FILE = "prompts/capabilities.txt"           # what the robot can and cannot do


# Used by: `DashboardService`, `RequestBuilder`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/application/runtime/llm/request_builder.py,
# session_runtime/application/selector/flow_builder.py
# Used for: The SYSTEM message of a step: the generic rules, what the robot can do, the current date and time, then the prompt of the step (replaced or added to
# by the profile's override).
class SystemPromptBuilder:
    """The SYSTEM message of a step: the generic rules, what the robot can do, the current date and time, then the prompt of the step (replaced or added to by the
    profile's override). The files are read through the resource port and the date from the clock; the order and the blank lines are `operations/prompting`.

    `step_text` is the prompt as the configuration source read it at start (the agent holds it); without it the file is read from the resources, which is what
    the two prompts the runtime runs itself (the answer check) need."""

    _resources: ResourcePort
    _date_text: ClockPort

    def __init__(self, resources: ResourcePort, date_text: ClockPort) -> None:
        self._resources = resources
        self._date_text = date_text

    def build(self, prompt_file: Optional[str], step_text: Optional[str] = None, override: Optional[PromptOverride] = None) -> Message:
        text = step_text
        if text is None and prompt_file:
            text = self._resources.read_text(prompt_file)
        return build_system_prompt(
            self._resources.read_text(GENERIC_PROMPT_FILE),
            self._resources.read_text(CAPABILITIES_FILE),
            self._date_text.now_text(),
            text,
            override,
        )
