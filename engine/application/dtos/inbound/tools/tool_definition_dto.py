from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass(frozen=True)
class ToolDefinitionDTO:
    """A tool a server offers: its name, what it does, the JSON schema of its parameters and whether the server marks it read-only."""
    name: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    read_only: bool = False
