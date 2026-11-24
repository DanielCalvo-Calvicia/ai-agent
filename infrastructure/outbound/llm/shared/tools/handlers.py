from typing import Any, Dict, Optional

from engine.application.ports.outbound.mcp_tools_port import McpToolsPort


def handler_for(tools: Optional[McpToolsPort], name: str):
    """The function that runs a tool when the model asks for it: through the tools port of the call (the scoped tools of the step, so a tool outside its scope is refused and no
    server is called). The answer is the dictionary the SDK hands back to the model: `{"result": text, "is_error": False}` or `{"error": text, "is_error": True}`. Without a port,
    or with one that cannot call a tool, the answer is an error that the model can read (the old adapter made up a success)."""

    def run(**arguments: Any) -> Dict[str, Any]:
        if tools is None:
            return {"error": "No tool can be called here.", "is_error": True}
        try:
            answer = tools.call_tool(name, arguments)
        except NotImplementedError:
            return {"error": "No tool can be called here.", "is_error": True}
        if answer.is_error:
            return {
                "error": answer.text,
                "is_error": True,
            }
        return {
            "result": answer.text,
            "is_error": False,
        }

    return run
