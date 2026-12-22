"""The server file of the Dynamics service against the snapshot of its tools (Q03-11 A; the cases of the old `test_mcp_dynamics_flow.py` about the snapshot)."""
import json

from tests.support.assembly import ROOT
from tests.support.flat_resources import RESOURCES_VIEW

SNAPSHOT = ROOT / "tests" / "fixtures" / "dynamics_tools_snapshot.json"
SERVER_FILE = RESOURCES_VIEW / "mcps" / "dynamics_microservice.json"


def _snapshot():
    return {tool["name"]: tool for tool in json.loads(SNAPSHOT.read_text(encoding="utf-8"))["tools"]}


def test_every_allowed_tool_is_in_the_snapshot_and_none_of_them_is_a_generic_tool():
    allowed = json.loads(SERVER_FILE.read_text(encoding="utf-8"))["dynamics_microservice"]["allowed_tools"]
    tools = _snapshot()
    assert set(allowed) <= set(tools)
    assert not [name for name in allowed if tools[name].get("generic")]
    assert {"customer_orders", "order_status", "customer_card"} <= set(allowed)


def test_the_snapshot_and_the_files_hold_no_host_tenant_or_company():
    for path in (SNAPSHOT, SERVER_FILE):
        assert "://" not in path.read_text(encoding="utf-8").replace(
            "${DYNAMICS_MCP_URL}",
            "",
        ), path


def test_no_file_of_the_configuration_names_a_host():
    for folder in ("mcps", "profiles", "flows", "step_defs", "model_sets"):
        for path in sorted((RESOURCES_VIEW / folder).glob("*.json")):
            if path.name in ("aws_microservice.json",):
                continue                                   # a local example server (localhost), not the Dynamics service
            assert "://" not in path.read_text(encoding="utf-8").replace(
                "${DYNAMICS_MCP_URL}",
                "",
            ), path
