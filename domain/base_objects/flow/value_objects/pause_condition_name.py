from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class PauseConditionName(ValueEnum):
    """The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a developer adds one here and in `pause_conditions`; a flow cannot invent one.
    A condition reads the state a step just wrote and says whether the flow must stop and ask the user."""
    NEEDS_USER_INPUT = "needs_user_input"
