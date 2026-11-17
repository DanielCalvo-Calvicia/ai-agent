from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class OutputFormat(ValueEnum):
    """schema: constraints.format. The structure the final output must have."""
    JSON = "json"
    MARKDOWN = "markdown"
    PLAIN_TEXT = "plain_text"
    CODE = "code"
    TABLE = "table"
