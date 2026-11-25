"""T-10.4: how the servers a step may use are named and shown to the model (the cases of `old/application/support/tools/mcp_servers.py`)."""
from engine.application.dtos.outbound.tools import ToolDefinition
from session_runtime.application.runtime.tools.tool_servers import ToolServers
from tests.application.fakes import FakeMcpTools

READ = ToolDefinition.of(
    "customer_card",
    "The customer card",
    {"type": "object", "properties": {"c": {"type": "string"}}},
    read_only=True,
)
WRITE = ToolDefinition.of("change_customer", "Changes it", {"type": "object"}, read_only=False)


def _tools():
    return FakeMcpTools({"dynamics": [READ, WRITE], "docs": [WRITE], "empty": []})


def test_without_a_port_every_server_is_named_and_shown_with_no_tools():
    servers = ToolServers(["dynamics", "docs"])
    assert servers.names() == ["dynamics", "docs"]
    assert servers.describe() == [{"name": "dynamics", "tools": []}, {"name": "docs", "tools": []}]


def test_with_a_port_a_server_that_offers_no_tool_is_left_out():
    servers = ToolServers(
        ["dynamics", "empty", "unknown"],
        _tools(),
    )
    assert servers.names() == ["dynamics"] and [server["name"] for server in servers.describe()] == ["dynamics"]


def test_a_server_is_shown_with_its_tools_as_plain_data_and_no_connection_settings():
    described = ToolServers(
        ["dynamics"],
        _tools(),
    ).describe()
    assert described == [{
        "name": "dynamics",
        "tools": [
            {
                "name": "customer_card",
                "description": "The customer card",
                "parameters": {"type": "object", "properties": {"c": {"type": "string"}}},
            },
            {
                "name": "change_customer",
                "description": "Changes it",
                "parameters": {"type": "object"},
            },
        ],
    }]


def test_the_parameters_are_a_copy_so_a_step_cannot_change_what_the_server_said():
    tools = _tools()
    ToolServers(["dynamics"], tools).describe()[0]["tools"][0]["parameters"]["injected"] = True
    assert "injected" not in tools.list_tools("dynamics")[0].parameters.value


def test_read_only_only_keeps_the_read_only_tools_and_leaves_out_a_server_with_none():
    servers = ToolServers(
        ["dynamics", "docs"],
        _tools(),
    )
    assert servers.names(read_only_only=True) == ["dynamics"]
    described = servers.describe(read_only_only=True)
    assert [tool["name"] for tool in described[0]["tools"]] == ["customer_card"] and len(described) == 1


def test_read_only_only_without_a_port_names_every_server_as_before():
    assert ToolServers(["a", "b"]).names(read_only_only=True) == ["a", "b"]


def test_the_tool_as_a_server_lists_it_or_none():
    servers = ToolServers(
        ["docs", "dynamics"],
        _tools(),
    )
    assert servers.offered_tool("customer_card") is READ and servers.offered_tool("nothing") is None
    assert ToolServers(["dynamics"]).offered_tool("customer_card") is None


def test_all_the_tools_of_the_servers_a_step_may_use_are_listed_for_the_operator():
    servers = ToolServers(
        ["dynamics", "docs", "empty"],
        _tools(),
    )
    assert [tool.name.value for tool in servers.all_tools()] == [
        "customer_card",
        "change_customer",
        "change_customer",
    ]
    assert ToolServers(["dynamics"]).all_tools() == []
