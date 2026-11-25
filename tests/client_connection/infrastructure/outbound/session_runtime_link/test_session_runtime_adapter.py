"""T-12.19: the HTTP side reaches the session runtime only through its own port and the runtime's door; the HTTP contract does not change."""
from fastapi.testclient import TestClient

from client_connection.application.ports.outbound.session_runtime_port import SessionRuntimePort
from client_connection.infrastructure.outbound.session_runtime_link.session_runtime_adapter import SessionRuntimeAdapter
from composition_root.containers.client_connection.http_container import http_app
from session_runtime.infrastructure.inbound.client_link.session_adapter import SessionLinkAdapter
from tests.application.engine.flow.helpers import TRIAGE, ok
from tests.application.engine.session.helpers import Stack


def _port(stack):
    return SessionRuntimeAdapter(SessionLinkAdapter(stack.service))


def test_the_port_of_the_client_is_answered_by_the_door_of_the_runtime():
    stack = Stack(available=True)
    port = _port(stack)
    assert isinstance(port, SessionRuntimePort) and port.is_available() is True


def test_the_http_routes_work_through_the_link_with_the_same_envelope_as_always():
    stack = Stack(ok(**TRIAGE))
    client = TestClient(http_app(_port(stack)))
    started = client.post("/session/start", json={"user_id": "user-1", "username": "ann"}).json()
    assert started["action"] == "start_session" and started["status"] == "success" and started["data"]["success"] is True
    session_id = started["data"]["session_id"]
    message = client.post(
        "/session/message",
        json={
            "user_id": "user-1",
            "session_id": session_id,
            "message": "hello",
            "profile": "identification",
            "token": "the-secret-token-123",
        },
    ).json()
    assert message["action"] == "message_received" and message["status"] == "success" and message["data"]["profile"] == "identification"
    ended = client.post("/session/end", json={"user_id": "user-1", "session_id": session_id}).json()
    assert ended["status"] == "success" and ended["data"]["success"] is True
    assert client.get("/available").json()["data"]["is_available"] is True
    assert client.get("/health").json()["data"]["healthy"] is True


def test_a_service_with_no_provider_says_so_on_available():
    client = TestClient(http_app(_port(Stack(available=False))))
    body = client.get("/available").json()
    assert body["data"]["is_available"] is False and body["data"]["reason"] == "no language model provider is configured"
