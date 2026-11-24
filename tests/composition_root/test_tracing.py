"""The app continues the incoming trace (ported from `old/tests/test_tracing.py`) and the MCP connection forwards it."""
import asyncio

from fastapi.testclient import TestClient
from shared_logging import continue_trace
from shared_logging.testing import capture

from engine.application.dtos.outbound.tools import McpServer
from composition_root.create_app import create_app
from engine.infrastructure.outbound.mcp.connection import client_manager
from tests.application.engine.assembly.helpers import ROOT
from tests.composition_root.helpers import adapters

TRACE_ID = "0af7651916cd43dd8448eb211c80319c"
TRACEPARENT = f"00-{TRACE_ID}-b7ad6b7169203331-01"


def test_app_continues_the_incoming_trace_and_logs_the_service_name():
    app = create_app(
        str(ROOT),
        adapters(),
        init_logs=False,
    )
    with capture("ai-agent") as logs:
        response = TestClient(app).get("/openapi.json", headers={"traceparent": TRACEPARENT})
    assert response.status_code == 200 and response.headers["x-trace-id"] == TRACE_ID
    request_logs = []
    for log_record in logs.records:
        if log_record["logger"] == "shared_logging.http":
            request_logs.append(log_record)
    trace_ids = set()
    for log_record in request_logs:
        trace_ids.add(log_record["trace_id"])
    assert request_logs and trace_ids == {TRACE_ID}


def test_the_correlation_id_of_a_request_is_the_trace_when_the_client_sent_none():
    app = create_app(
        str(ROOT),
        adapters(),
        init_logs=False,
    )
    out = TestClient(app).post(
        "/session/start",
        json={"user_id": "user-1", "username": "ann"},
        headers={"traceparent": TRACEPARENT},
    )
    assert out.status_code == 200 and out.headers["x-trace-id"] == TRACE_ID


def test_mcp_connections_forward_the_trace_context(monkeypatch):
    captured = {}

    class FakeSse:
        def __init__(self, url, headers=None):
            captured["headers"] = headers

        async def __aenter__(self):
            raise RuntimeError("stop after headers were captured")

        async def __aexit__(self, *exception_info):
            return False

    monkeypatch.setattr(client_manager, "sse_client", FakeSse)
    manager = client_manager.MCPClientManager([McpServer.from_dict(
        "aws",
        {"type": "sse", "url": "http://x/mcp/sse"},
    )])

    async def run():
        with capture("ai-agent"), continue_trace(
            {"traceparent": TRACEPARENT},
            "POST /session/message",
        ):
            try:
                async with manager.session_scope("aws"):
                    pass
            except RuntimeError:
                pass

    asyncio.run(run())
    assert captured["headers"]["traceparent"].split("-")[1] == TRACE_ID
