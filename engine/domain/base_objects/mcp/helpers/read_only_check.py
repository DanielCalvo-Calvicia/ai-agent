from typing import Optional

from engine.domain.base_objects.llm.request.tool.tool import ToolDefinition

NOT_READ_ONLY = "The tool {tool!r} is not marked read-only by its server, so the fast path does not run it."
NOT_OFFERED = "The tool {tool!r} is not offered by any server of this profile (the server may be an older version without it), so it was not called."


def read_only_refusal(tool_name: str, offered: Optional[ToolDefinition]) -> Optional[str]:
    """Why the fast path does not run a tool, or None when it may (ADR-019, T-08.4). It runs only tools that change nothing.

    `offered` is the tool as one of the servers of the step lists it (the step's scope already applied), or None when none does. A tool no
    server lists is refused as not offered, which is not the same as not read-only; a tool that does not say it is read-only is not.
    """
    if offered is None:
        return NOT_OFFERED.format(tool=tool_name)
    if not offered.read_only.value:
        return NOT_READ_ONLY.format(tool=tool_name)
    return None
