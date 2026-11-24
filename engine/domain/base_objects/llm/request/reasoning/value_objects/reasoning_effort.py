from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `ReasoningConfig`; the tests also use it.
# Path: engine/domain/base_objects/llm/request/reasoning/reasoning.py
# Used for: How hard a model that can think is asked to think.
class ReasoningEffort(ValueEnum):
    """How hard a model that can think is asked to think."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
