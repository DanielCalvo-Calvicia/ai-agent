"""The tool catalog and the optional availability check (ported from `old/tests/test_mcp_availability.py`, `test_mcp_config.py`): a server that is down is hidden and costs one wait per
minute, `allowed_tools` hides the rest, the tools the domain refuses are skipped, and the check only logs."""
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest

from engine.infrastructure.outbound.mcp.catalog import availability, tool_catalog
from engine.infrastructure.outbound.mcp.catalog.availability import McpAvailabilityCheck, check_variable
from engine.infrastructure.outbound.mcp.catalog.tool_catalog import MCPToolCatalog
from engine.infrastructure.outbound.mcp.connection.mcp_limits import FAILED_LISTING_TTL_SECONDS
from tests.support.fakes import FakeSettings
from tests.engine.infrastructure.outbound.mcp.harness import Clock, server_of
from tests.engine.infrastructure.outbound.mcp.test_executor import Recorder


def _tool(name, read_only=None, description="d", schema=None):
    annotations = None
    if read_only is not None:
        annotations = SimpleNamespace(readOnlyHint=read_only)
    input_schema = schema
    if schema is None:
        input_schema = {"type": "object", "properties": {}}
    return SimpleNamespace(
        name=name,
        description=description,
        inputSchema=input_schema,
        annotations=annotations,
    )


class Listing:
    """A client manager whose listing fails while `down` is set; it counts the sessions it is asked to open."""

    servers: dict
    tools: list
    down: bool
    opened: int

    def __init__(self, tools=(), servers=("srv",), down=False, **config):
        self.servers = {}
        for name in servers:
            self.servers[name] = server_of(config, name)
        self.tools = list(tools)
        self.down = down
        self.opened = 0

    @asynccontextmanager
    async def session_scope(self, server_name):
        self.opened += 1
        if self.down:
            raise ConnectionError("cannot reach http://secret-host:9/mcp")

        async def list_tools():
            return SimpleNamespace(tools=self.tools)
        yield SimpleNamespace(list_tools=list_tools)


def _catalog(manager, clock=None):
    clock = clock or Clock()
    return MCPToolCatalog(manager, clock.monotonic), clock


def test_the_tools_of_a_server_are_listed_once_and_kept():
    manager = Listing([_tool("a"), _tool("b", read_only=True)])
    catalog, _ = _catalog(manager)
    assert [listed_tool.name.value for listed_tool in catalog.list_tools("srv")] == [
        "a",
        "b",
    ] and [listed_tool.name.value for listed_tool in catalog.list_tools("srv")] == [
        "a",
        "b",
    ] and manager.opened == 1


def test_a_tool_is_read_only_only_when_the_server_says_so():
    catalog, _ = _catalog(Listing([
        _tool("a"),
        _tool("b", read_only=True),
        _tool("c", read_only=False),
    ]))
    assert [listed_tool.read_only.value for listed_tool in catalog.list_tools("srv")] == [
        False,
        True,
        False,
    ]


def test_the_catalog_hides_tools_outside_allowed_tools_and_warns_with_their_name(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(tool_catalog, "logger", log)
    catalog, _ = _catalog(Listing(
        [_tool("customer_orders"), _tool("delete_all")],
        allowed_tools=["customer_orders"],
    ))
    assert [listed_tool.name.value for listed_tool in catalog.list_tools("srv")] == ["customer_orders"]
    assert (
        "warning",
        "MCP tool is not in allowed_tools, hiding it",
        {"server_name": "srv", "tool_name": "delete_all"},
    ) in log.records


def test_a_server_file_without_allowed_tools_offers_every_tool():
    catalog, _ = _catalog(Listing([_tool("a"), _tool("b")]))
    assert len(catalog.list_tools("srv")) == 2


def test_a_tool_the_domain_refuses_is_skipped_and_counted_never_shown(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(tool_catalog, "logger", log)
    catalog, _ = _catalog(Listing([
        _tool("good"),
        _tool("  "),
        _tool("bad_schema", schema=["not", "an", "object"]),
    ]))
    assert [listed_tool.name.value for listed_tool in catalog.list_tools("srv")] == ["good"]
    assert (
        "warning",
        "MCP tools the domain refuses were skipped",
        {"server_name": "srv", "count": 2},
    ) in log.records


def test_a_tool_with_no_schema_gets_an_empty_object_and_no_description_is_empty_text():
    catalog, _ = _catalog(Listing([SimpleNamespace(name="a", description=None, inputSchema=None)]))
    (tool,) = catalog.list_tools("srv")
    assert tool.description.value == "" and tool.parameters.value == {
        "type": "object",
        "properties": {},
    }


def test_the_server_that_offers_a_tool_is_found_by_looking_at_every_server():
    import anyio
    manager = Listing(
        [_tool("a")],
        servers=("one", "two"),
    )
    catalog, _ = _catalog(manager)
    assert anyio.run(
        catalog.server_of,
        "a",
    ) == "one" and anyio.run(
        catalog.server_of,
        "zzz",
    ) is None


def test_a_server_that_is_not_configured_offers_no_tools():
    catalog, _ = _catalog(Listing([_tool("a")]))
    assert catalog.list_tools("other") == []


# ---- a server that is down --------------------------------------------------------------------------------------------------------------------

def test_a_failed_listing_is_not_tried_again_for_60_seconds_then_it_is():
    manager = Listing(down=True)
    catalog, clock = _catalog(manager)
    assert catalog.list_tools("srv") == [] and catalog.list_tools("srv") == [] and manager.opened == 1
    clock.advance(FAILED_LISTING_TTL_SECONDS - 1)
    assert catalog.list_tools("srv") == [] and manager.opened == 1
    clock.advance(2)
    assert catalog.list_tools("srv") == [] and manager.opened == 2


def test_a_server_that_comes_back_is_picked_up_after_the_60_seconds():
    manager = Listing(
        [_tool("a")],
        down=True,
    )
    catalog, clock = _catalog(manager)
    assert catalog.list_tools("srv") == []
    manager.down = False
    clock.advance(FAILED_LISTING_TTL_SECONDS + 1)
    assert [listed_tool.name.value for listed_tool in catalog.list_tools("srv")] == ["a"]


def test_a_failure_is_logged_with_the_server_and_the_error_type_never_the_address(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(tool_catalog, "logger", log)
    catalog, _ = _catalog(Listing(down=True))
    catalog.list_tools("srv")
    catalog.list_tools("srv")
    assert log.records == [(
        "warning",
        "Could not list MCP tools",
        {"server_name": "srv", "error_type": "ConnectionError"},
    )]
    assert "secret-host" not in repr(log.records)


def test_refresh_lists_again_even_inside_the_wait():
    manager = Listing(
        [_tool("a")],
        down=True,
    )
    catalog, _ = _catalog(manager)
    catalog.list_tools("srv")
    manager.down = False
    assert [listed_tool.name.value for listed_tool in catalog.refresh_tools("srv")] == ["a"]


# ---- the optional check --------------------------------------------------------------------------------------------------------------------------

def test_the_variable_is_the_server_name_in_upper_case():
    assert check_variable("dynamics_microservice") == "AI_AGENT_CHECK_MCP_DYNAMICS_MICROSERVICE" and check_variable("a-b.c") == "AI_AGENT_CHECK_MCP_A_B_C"


def test_without_the_variable_set_to_1_nothing_is_checked():
    manager = Listing([_tool("a")])
    catalog, _ = _catalog(manager)
    for variable_setting in (None, "0", "", "yes"):
        settings_values = {}
        if variable_setting is not None:
            settings_values = {check_variable("srv"): variable_setting}
        settings = FakeSettings(settings_values)
        assert McpAvailabilityCheck(catalog, ["srv"], settings).run() == [] and manager.opened == 0


def test_with_the_variable_a_server_that_is_down_is_logged_as_a_warning_naming_it(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(availability, "logger", log)
    catalog, _ = _catalog(Listing(down=True))
    assert McpAvailabilityCheck(
        catalog,
        ["srv"],
        FakeSettings({check_variable("srv"): "1"}),
    ).run() == ["srv"]
    assert (
        "warning",
        "MCP server is not reachable or offers no tools",
        {"server_name": "srv"},
    ) in log.records


def test_with_the_variable_a_server_that_is_up_is_not_a_warning_and_its_tools_that_are_not_read_only_are_named(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(availability, "logger", log)
    catalog, _ = _catalog(Listing([_tool("a", read_only=True), _tool("b")]))
    assert McpAvailabilityCheck(
        catalog,
        ["srv"],
        FakeSettings({check_variable("srv"): "1"}),
    ).run() == []
    assert log.records == [(
        "info",
        "MCP server checked, it is reachable",
        {"server_name": "srv", "tools": 2, "not_read_only": ["b"]},
    )]


def test_the_check_looks_at_the_network_every_time_not_at_the_cache():
    manager = Listing([_tool("a")])
    catalog, _ = _catalog(manager)
    check = McpAvailabilityCheck(
        catalog,
        ["srv"],
        FakeSettings({check_variable("srv"): "1"}),
    )
    check.run()
    check.run()
    assert manager.opened == 2
