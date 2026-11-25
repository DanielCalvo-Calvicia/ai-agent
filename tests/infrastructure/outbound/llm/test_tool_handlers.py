"""T-10.12: what runs a tool when the model asks for it: the tools port of the call (D7), and the scope of the step."""
from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolScope
from session_runtime.application.runtime.tools.scoped_tools import ScopedTools
from engine.infrastructure.outbound.llm.shared.tools.handlers import handler_for
from engine.infrastructure.outbound.llm.shared.tools.resolver import resolve_tool_specs
from tests.application.fakes import FakeMcpTools


def _tools():
    definition = ToolDefinition.of(
        "customer_card",
        "The card",
        {"type": "object", "properties": {"c": {"type": "string"}}},
    )
    return definition, FakeMcpTools(
        {"dynamics": [definition]},
        {
            "customer_card": ToolAnswer.success("name: X"),
            "broken": ToolAnswer.failure("error (input): bad"),
        },
    )


def test_a_tool_call_goes_through_the_port_of_the_call_with_the_arguments_the_model_wrote():
    _, tools = _tools()
    assert handler_for(
        tools,
        "customer_card",
    )(c="C1") == {
        "result": "name: X",
        "is_error": False,
    } and tools.calls[0][:2] == (
        "customer_card",
        {"c": "C1"},
    )


def test_an_error_answer_is_an_error_the_model_can_read():
    _, tools = _tools()
    assert handler_for(tools, "broken")() == {"error": "error (input): bad", "is_error": True}


def test_without_a_port_or_with_one_that_cannot_call_a_tool_the_answer_is_an_error_and_never_a_made_up_success():
    assert handler_for(None, "t")(a=1) == {"error": "No tool can be called here.", "is_error": True}
    assert handler_for(
        FakeMcpTools({}, {}),
        "nothing",
    )() == {
        "error": "No tool can be called here.",
        "is_error": True,
    }


def test_a_tool_outside_the_scope_of_the_step_is_refused_by_the_port_it_was_given():
    definition, inner = _tools()
    scoped = ScopedTools(
        inner,
        ToolScope.of({"servers": ["dynamics"]}),
    )
    handler_for(scoped, "customer_card")(c="C1")
    assert inner.calls[0][2] is not None and not inner.calls[0][2].allows(
        "aws",
        "customer_card",
    ) and inner.calls[0][2].allows(
        "dynamics",
        "customer_card",
    )


def test_the_tools_of_a_request_become_specs_with_a_handler_that_runs_through_the_port():
    definition, tools = _tools()
    (spec,) = resolve_tool_specs([definition], tools)
    assert (
        spec.name,
        spec.description,
        spec.parameters,
    ) == (
        "customer_card",
        "The card",
        {"type": "object", "properties": {"c": {"type": "string"}}},
    )
    assert spec.handler(c="C2")["result"] == "name: X" and tools.calls[0][1] == {"c": "C2"}


def test_a_request_with_no_tools_has_no_specs():
    assert resolve_tool_specs([], None) == []
