from typing import Optional, Sequence, Tuple

from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from engine.domain.base_objects.mcp.helpers.read_only_check import read_only_refusal
from session_runtime.domain.base_objects.session_objects.tool_call.value_objects.direct_call import DirectCall


# Used by: `McpAction`, `ToolCaller`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/mcp_action.py, session_runtime/application/runtime/steps/code/tool_caller.py
# Used for: A tool call whose tool and arguments are already decided is made by code, not by a model that rewrites the answer (ADR-019, T-08.3).
class DirectToolCall:
    """A tool call whose tool and arguments are already decided is made by code, not by a model that rewrites the answer (ADR-019, T-08.3). The action
    executor uses it for every independent tool action and the fast flow for its one. It names no server and no tool: it works on what an action says and on
    what a tool answers. It was `call_directly` of `support/tools/direct_call.py`."""

    _tools: ToolsPort

    def __init__(self, tools: ToolsPort) -> None:
        self._tools = tools

    def call(self, call: DirectCall, server_names: Optional[Sequence[str]] = None, read_only_only: bool = False) -> Tuple[str, str]:
        """`(output, error)`: the text the tool answered, untouched, or the text of its error. The adapter retries once after a transport error and follows the
        jobs of an answer (ADR-011, ADR-018): nothing is asked again here.

        `read_only_only` (the fast path, T-08.4): a tool that its server does not mark as read-only is refused and no server is called. It needs
        `server_names`, the servers the step may use; without them nothing can be proved read-only, so the call is refused too.

        Raises NotImplementedError when the port cannot call a tool; the caller then lets a model do it, as it always did."""
        if read_only_only:
            offered = ToolServers(server_names or [], self._tools).offered_tool(call.tool.value)
            refusal = read_only_refusal(call.tool.value, offered)
            if refusal is not None:
                return "", refusal
        answer = self._tools.call_tool(
            call.tool.value,
            dict(call.arguments),
        )
        return ("", answer.text) if answer.is_error else (answer.text, "")
