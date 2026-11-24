from typing import Callable, Dict, Tuple

from session_runtime.application.runtime.steps.code.action_executor import ActionExecutor
from session_runtime.application.runtime.steps.code.code_step_context import CodeStepContext
from session_runtime.application.runtime.steps.code.gesture_builder import GestureBuilder
from session_runtime.application.runtime.steps.code.motion_validator import MotionValidator
from session_runtime.application.runtime.steps.code.tool_caller import ToolCaller
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from engine.domain.base_objects.step.step import Step


# The steps that are plain code, by the `function` their declaration names (`step_defs/*.json` with `kind: code`). A developer writes a class with `run(state)` and adds it
# here; a declaration cannot invent one, and the assembly refuses a name that is not in `code_step_names()`. It was the registry of `registry.py`, which found the step files
# by importing every one of them, then the class `CodeSteps`: the table never changes, so nothing needs to be stored.
CODE_STEP_CLASSES: Dict[str, type] = {
    "action_executor": ActionExecutor,
    "tool_caller": ToolCaller,
    "motion_validator": MotionValidator,
    "gesture_builder": GestureBuilder,
}


# Used by: no other production code; only the tests use it.
# Path: session_runtime/application/runtime/steps/code/helpers/code_steps.py (defined here, not used by another file)
# Used for: The names a `kind: code` declaration may give as its `function`.
def code_step_names() -> Tuple[str, ...]:
    """The names a `kind: code` declaration may give as its `function`."""
    return tuple(CODE_STEP_CLASSES)


# Used by: `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py
# Used for: The function a flow runs for a code step.
def build_code_step(step: Step, context: CodeStepContext) -> Callable[[FlowState], None]:
    """The function a flow runs for a code step."""
    code_step_name = step.name.value
    if step.function is not None:
        code_step_name = step.function.value
    if code_step_name not in CODE_STEP_CLASSES:
        raise ConfigError(
            f"step {step.name.value!r}: function {code_step_name!r} is not a code step of application/steps/code. Code steps: {', '.join(CODE_STEP_CLASSES)}"
        )
    return CODE_STEP_CLASSES[code_step_name](context).run
