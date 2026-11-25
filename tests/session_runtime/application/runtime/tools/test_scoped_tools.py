"""T-10.4: the tools a step sees are only the ones its scope allows, and the call goes through the scope (the cases of `old/tests/test_tool_scoping.py` that are about the port)."""
from engine.application.dtos.outbound.tools import ToolAnswer, ToolDefinition, ToolScope
from session_runtime.application.runtime.tools.scoped_tools import ScopedTools
from tests.application.fakes import FakeMcpTools


def _tool(name):
    return ToolDefinition.of(name, "d", {"type": "object"})


def _inner():
    return FakeMcpTools(
        {
            "dynamics": [_tool("customer_card"), _tool("customer_orders")],
            "aws": [_tool("list_buckets")],
        },
        {"customer_card": ToolAnswer.success("card"), "list_buckets": ToolAnswer.success("b")},
    )


def test_a_server_the_scope_does_not_allow_offers_nothing():
    scoped = ScopedTools(
        _inner(),
        ToolScope.of({"servers": ["dynamics"]}),
    )
    assert scoped.list_tools("aws") == [] and len(scoped.list_tools("dynamics")) == 2


def test_only_the_single_tools_the_scope_names_are_offered():
    scoped = ScopedTools(
        _inner(),
        ToolScope.of({"tools": ["dynamics.customer_card"]}),
    )
    assert [tool.name.value for tool in scoped.list_tools("dynamics")] == ["customer_card"] and scoped.list_tools("aws") == []


def test_a_bare_tool_name_is_the_tool_of_whichever_server_has_it():
    scoped = ScopedTools(
        _inner(),
        ToolScope.of({"tools": ["list_buckets"]}),
    )
    assert [tool.name.value for tool in scoped.list_tools("aws")] == ["list_buckets"]


def test_every_level_of_the_scope_must_allow_a_tool():
    scoped = ScopedTools(
        _inner(),
        ToolScope.of({"servers": ["dynamics"]}, {"tools": ["customer_orders"]}),
    )
    assert [tool.name.value for tool in scoped.list_tools("dynamics")] == ["customer_orders"]


def test_a_scope_that_allows_nothing_offers_nothing():
    scoped = ScopedTools(
        _inner(),
        ToolScope.of({"servers": []}),
    )
    assert scoped.list_tools("dynamics") == [] and scoped.list_tools("aws") == []


def test_a_call_goes_through_the_scope_of_the_step_and_not_the_one_the_caller_passes():
    inner = _inner()
    scope = ToolScope.of({"servers": ["dynamics"]})
    answer = ScopedTools(
        inner,
        scope,
    ).call_tool(
        "customer_card",
        {"c": "1"},
        scope=ToolScope.of({"servers": ["aws"]}),
    )
    assert answer.text == "card" and inner.calls[0][2] is scope


def test_a_port_that_cannot_call_a_tool_still_raises_not_implemented_through_the_scope():
    import pytest
    with pytest.raises(NotImplementedError):
        ScopedTools(
            _inner(),
            ToolScope(),
        ).call_tool("customer_orders", {})
