"""T-12.14: the answer of a tool from what an MCP server returned (the code that was in `connection/call_result.py`)."""
from types import SimpleNamespace

from mcp.types import TextContent

from engine.application.mappers.outbound.tools.tool_answer_mapper import content_as_text, text_of_content, tool_answer_of


def test_the_text_of_a_content_item_is_its_text_or_the_text_of_the_object():
    assert content_as_text(TextContent(type="text", text="hello")) == "hello"
    assert content_as_text(5) == "5"
    assert content_as_text(SimpleNamespace(other=1)).startswith("namespace")


def test_the_content_items_of_a_result_are_one_per_line():
    items = [
        TextContent(type="text", text="a"),
        TextContent(type="text", text="b"),
    ]
    assert text_of_content(items) == "a\nb" and text_of_content([]) == ""


def test_an_error_result_is_a_failure_and_the_rest_a_success():
    failure = tool_answer_of("error (not_found): x", True)
    success = tool_answer_of("rows", False)
    assert failure.is_error is True and failure.text == "error (not_found): x"
    assert success.is_error is False and success.text == "rows"
