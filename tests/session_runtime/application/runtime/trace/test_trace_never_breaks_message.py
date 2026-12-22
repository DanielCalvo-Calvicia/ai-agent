"""ADR-023: the trace is for looking at a message, never for deciding what it answers: a store that cannot begin a trace, or an end that cannot be written, leaves the answer as it was."""
import pytest
from fastapi.testclient import TestClient

from session_runtime.application.runtime.session import message_service
from session_runtime.infrastructure.outbound.trace.memory_trace_store import MemoryTraceStore
from tests.composition_root.helpers import PLAIN, adapters, app_of

TOKEN = "an-admin-token-for-the-tests"
USER = {
    "user_id": "user-1",
    "username": "ann",
    "email": "ann@example.com",
    "session_name": "a chat",
}


def _client():
    settings = {
        "AI_AGENT_INTERNAL_TRACES": "1",
        "AI_AGENT_ADMIN_TOKEN": TOKEN,
    }
    return TestClient(app_of(adapters(
        *PLAIN,
        settings=settings,
        packs=False,
    )))


def _answer(client):
    session_id = client.post("/session/start", json=USER).json()["data"]["session_id"]
    return client.post(
        "/session/message",
        json={
            "user_id": "user-1",
            "session_id": session_id,
            "message": "hola",
            "speak_movements": False,
        },
    ).json()["data"]


def _cannot(*arguments, **keywords):
    raise RuntimeError("the trace cannot do this")


def test_with_the_trace_working_the_message_is_answered():
    answer = _answer(_client())
    assert answer["success"] is True and answer["response"] == "The final answer."


def test_a_store_that_cannot_begin_a_trace_leaves_the_message_answered(monkeypatch):
    monkeypatch.setattr(MemoryTraceStore, "begin", _cannot)
    answer = _answer(_client())
    assert answer["success"] is True and answer["response"] == "The final answer."


def test_an_end_that_cannot_be_written_leaves_the_message_answered(monkeypatch):
    monkeypatch.setattr(message_service, "ended_event_data", _cannot)
    answer = _answer(_client())
    assert answer["success"] is True and answer["response"] == "The final answer."
