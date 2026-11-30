from typing import Any, Dict, Optional

from engine.application.dtos.outbound.llm import Request
from engine.application.ports.outbound.mcp_tools_port import McpToolsPort
from engine.infrastructure.outbound.llm.shared.schemas.anthropic_schema import anthropic_response_format
from engine.infrastructure.outbound.llm.vercel.tool_adapter import resolve_tools


def build_options(request: Request, tools: Optional[McpToolsPort]) -> Dict[str, Any]:
    """The keyword arguments of `ai_sdk.generate_text` besides the model and the messages."""
    options: Dict[str, Any] = {}
    if request.seed is not None:
        options["seed"] = request.seed
    if request.response_format:
        response_format = request.response_format.to_dict()
        # Anthropic's endpoint needs "strict": true and a schema in the subset its structured outputs accept.
        if request.model.is_anthropic():
            options["response_format"] = anthropic_response_format(response_format)
        else:
            options["response_format"] = response_format
    sdk_tools = resolve_tools(request.tools, tools)
    if sdk_tools:
        options["tools"] = sdk_tools
    return options
