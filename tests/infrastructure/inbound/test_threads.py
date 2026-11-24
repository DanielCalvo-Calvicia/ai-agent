"""The flow runs in a worker thread, never on the event loop (the case of the old `test_agent_behavior.py` about it; T-10.16): a message calls several models one after another, and the loop must
keep serving the other requests. The same for the optional availability check of /available."""
import asyncio

from fastapi.testclient import TestClient

from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.dtos.inbound.start_session.start_session_response_dto import StartSessionResponseDTO
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from composition_root.inbound_adapters import InboundAdapters


def _on_the_loop() -> bool:
    try:
        asyncio.get_running_loop()
        return True
    except RuntimeError:
        return False


class Recorder(SessionInboundPort):
    message_on_loop: bool | None
    start_on_loop: bool | None

    def __init__(self):
        self.message_on_loop = None
        self.start_on_loop = None

    def start_session(self, request):
        self.start_on_loop = _on_the_loop()
        return StartSessionResponseDTO(success=True, session_id="s", message="ok")

    def end_session(self, request):
        raise NotImplementedError

    def message_received(self, request):
        self.message_on_loop = _on_the_loop()
        return MessageReceivedResponseDTO(success=True, response="hi", message="ok", flow="special")

    def is_available(self):
        return True


def test_the_message_flow_runs_off_the_event_loop_thread():
    port = Recorder()
    client = TestClient(InboundAdapters.attach(port))
    assert client.post(
        "/session/message",
        json={"user_id": "user-1", "session_id": "s", "message": "hello"},
    ).json()["data"]["response"] == "hi"
    assert port.message_on_loop is False


def test_starting_a_session_is_quick_and_stays_on_the_loop():
    port = Recorder()
    TestClient(InboundAdapters.attach(port)).post(
        "/session/start",
        json={"user_id": "user-1", "username": "ann"},
    )
    assert port.start_on_loop is True


def test_the_availability_check_runs_off_the_event_loop_thread_and_a_failure_of_it_changes_nothing():
    seen = []

    def check():
        seen.append(_on_the_loop())
        raise RuntimeError("the check failed")

    body = TestClient(InboundAdapters.attach(
        Recorder(),
        check,
    )).get("/available").json()
    assert seen == [False] and body["data"]["is_available"] is True
