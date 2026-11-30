"""The answer of a tool from what an MCP server returned: the text of its content items, as a `ToolAnswer`. The text of a tool answer is never logged."""
from typing import Any, Iterable

from engine.application.dtos.outbound.tools import ToolAnswer


def content_as_text(content_item: Any) -> str:
    """The text of one content item of a tool result (`str()` of an item that is not text)."""
    if hasattr(content_item, "text") and "text" in content_item.__dict__:
        return content_item.text
    return str(content_item)


def text_of_content(content_items: Iterable[Any]) -> str:
    """The text of every content item of a tool result, one per line."""
    texts = []
    for content_item in content_items:
        texts.append(content_as_text(content_item))
    return "\n".join(texts)


def tool_answer_of(text: str, is_error: bool) -> ToolAnswer:
    """The answer of a tool: a success with its text, or a failure with the text the server gave."""
    if is_error:
        return ToolAnswer.failure(text)
    return ToolAnswer.success(text)
