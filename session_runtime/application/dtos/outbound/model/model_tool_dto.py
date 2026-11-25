from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass(frozen=True)
class ModelToolDTO:
    """A tool the model is told about in a call: its name, what it does, the JSON schema of its parameters and whether its server marks it read-only."""
    name: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    read_only: bool = False
