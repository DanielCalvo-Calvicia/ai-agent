from dataclasses import dataclass


@dataclass(frozen=True)
class ToolAnswerDTO:
    """What a tool call gave back: its text and whether it is an error. It holds a tool answer: it is never logged."""
    text: str
    is_error: bool = False
