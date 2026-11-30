from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `Constraints`; the tests also use it.
# Path: session_runtime/domain/base_objects/default_response/constraints/constraints.py
# Used for: the field `constraints.format` of the answer schema the models write.
class OutputFormat(ValueEnum):
    """schema: constraints.format. The structure the final output must have."""
    JSON = "json"
    MARKDOWN = "markdown"
    PLAIN_TEXT = "plain_text"
    CODE = "code"
    TABLE = "table"
