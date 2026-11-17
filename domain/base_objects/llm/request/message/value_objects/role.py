from domain.base_objects._shared.value_objects.value_enum import ValueEnum


class Role(ValueEnum):
    """Who says a message: the system (the rules), the user, the assistant (the model) or a tool (an answer of a tool)."""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"
