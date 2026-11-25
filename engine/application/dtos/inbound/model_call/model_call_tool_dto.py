from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass(frozen=True)
class ModelCallToolDTO:
    """A tool the model is told about in a call: its name, what it does and the JSON schema of its parameters."""
    name: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    read_only: bool = False
