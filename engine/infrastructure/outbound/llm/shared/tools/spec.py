from dataclasses import dataclass
from typing import Any, Callable, Dict


# Used by: `resolve_tool_specs()`, `_to_sdk_tool()`.
# Path: engine/infrastructure/outbound/llm/shared/tools/resolver.py, engine/infrastructure/outbound/llm/vercel/tool_adapter.py
# Used for: A tool as the model sees it, with no SDK type: a name, a description, a JSON Schema of the arguments and the function that runs it.
@dataclass(frozen=True)
class ToolSpec:
    """A tool as the model sees it, with no SDK type: a name, a description, a JSON Schema of the arguments and the function that runs it."""
    name: str
    description: str
    parameters: Dict[str, Any]
    handler: Callable[..., Any]
