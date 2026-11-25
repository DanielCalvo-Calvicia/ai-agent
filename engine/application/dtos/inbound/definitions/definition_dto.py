from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DefinitionDTO:
    """One definition of the agent as plain data: its kind (`profile`, `flow`, `step`, `model_set`, `mcp_server`, `prompt`, `state_fields` or `price_list`), its name and its content
    (a JSON object, or the text of a prompt). The content is what the file holds."""
    kind: str
    name: str
    content: Any
