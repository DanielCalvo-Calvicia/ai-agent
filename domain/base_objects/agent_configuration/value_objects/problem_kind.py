from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class ProblemKind(ValueEnum):
    """The kinds of file the configuration of the agent is made of; a problem is always about one of them."""
    PROFILES = "profiles"
    FLOWS = "flows"
    STEP_DEFS = "step_defs"
    MODEL_SETS = "model_sets"
    STATE_FIELDS = "state_fields"
