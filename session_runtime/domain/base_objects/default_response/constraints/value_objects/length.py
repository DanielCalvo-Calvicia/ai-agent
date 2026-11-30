from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `Constraints`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/constraints/constraints.py
# Used for: the field `constraints.length` of the answer schema the models write.
class Length(ValueEnum):
    """schema: constraints.length. How long the reply is expected to be."""
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"
