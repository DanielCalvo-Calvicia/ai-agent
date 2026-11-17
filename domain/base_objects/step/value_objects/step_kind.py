from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class StepKind(ValueEnum):
    """What runs a step: one call to a model (`llm`), one call to a model for each planned action (`llm_per_action`), or plain code with no model and no prompt (`code`)."""
    LLM = "llm"
    LLM_PER_ACTION = "llm_per_action"
    CODE = "code"
