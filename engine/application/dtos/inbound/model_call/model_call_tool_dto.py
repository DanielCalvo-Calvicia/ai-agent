from dataclasses import dataclass, field
from typing import Any, Dict


# Used by: `ModelCallRequestDTO`, `engine_call_of()`; the tests also use it.
# Path: engine/application/dtos/inbound/model_call/model_call_request_dto.py, session_runtime/application/mappers/outbound/model/model_link_mappers.py
# Used for: A tool the model is told about in a call: its name, what it does and the JSON schema of its parameters.
@dataclass(frozen=True)
class ModelCallToolDTO:
    """A tool the model is told about in a call: its name, what it does and the JSON schema of its parameters."""
    name: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    read_only: bool = False
