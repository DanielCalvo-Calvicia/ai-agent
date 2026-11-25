from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `RunnableStep`, `StepRef`; the tests also use it.
# Path: session_runtime/domain/base_objects/session_objects/flow_run/value_objects/runnable_step.py, engine/domain/base_objects/flow/value_objects/step_ref.py
# Used for: The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a developer adds one here and in `holds`; a flow cannot invent one.
class PauseConditionName(ValueEnum):
    """The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a developer adds one here and in `pause_condition_holds` (the runtime, which reads the state
    of a run); a flow cannot invent one. A condition says whether the flow must stop and ask the user after a step."""
    NEEDS_USER_INPUT = "needs_user_input"
