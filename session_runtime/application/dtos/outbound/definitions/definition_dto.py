from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DefinitionDTO:
    """One definition of the agent as the runtime sends it to the engine: its kind, its name and its content (a JSON object, or the text of a prompt)."""
    kind: str
    name: str
    content: Any
