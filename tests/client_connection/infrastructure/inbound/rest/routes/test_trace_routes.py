"""T-13.5 (ADR-023): the trace routes. They exist only with the traces switch and the admin token, need the bearer token, list and read the kept messages, follow one live as
server-sent events (replay, then every new event as it is written, a keep-alive, `end` and `lost`) and forget them. The live tests run the real app on a local port, because the test client
of Starlette answers only when a response is complete."""
import json
import socket
import threading
import time
from contextlib import contextmanager

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient

from client_connection.infrastructure.inbound.rest.routes import trace_routes
from tests.composition_root.helpers import PLAIN, adapters, app_of

TOKEN = "an-admin-token-for-the-tests"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
MESSAGE_ID = "7d1f2a3b-0000-4000-8000-000000000001"
ONE_ID = "7d1f2a3b-0000-4000-8000-0000000000a1"
TWO_ID = "7d1f2a3b-0000-4000-8000-0000000000a2"
USER = {"user_id": "user-1", "username": "ann"}


def _app(*script, traces=True, token=True, docs=False):
    settings = {}
    if traces:
        settings["AI_AGENT_INTERNAL_TRACES"] = "1"
    if token:
        settings["AI_AGENT_ADMIN_TOKEN"] = TOKEN
    if docs:
        settings["AI_AGENT_INTERNAL_DOCS"] = "1"
    return app_of(adapters(*script, settings=settings, packs=False))


def _send_message(client, request_id=MESSAGE_ID, message="hello"):
    session_id = client.post("/session/start", json=USER).json()["data"]["session_id"]
    return client.post(
        "/session/message",
        json={
            "user_id": "user-1",
            "session_id": session_id,
            "message": message,
            "request_id": request_id,
        },
    ).json()


def _blocks(text):
    """The server-sent events of a text: (name, id, data) of each, comments (the keep-alive) as ('comment', None, text)."""
    parsed = []
    for block in text.split("\n\n"):
        block = block.strip("\n")
        if not block:
            continue
        name, event_id, payload = "message", None, None
        for line in block.split("\n"):
            if line.startswith(":"):
                name, payload = "comment", line
            elif line.startswith("event: "):
                name = line[len("event: "):]
            elif line.startswith("id: "):
                event_id = int(line[len("id: "):])
            elif line.startswith("data: "):
                payload = json.loads(line[len("data: "):])
        parsed.append((name, event_id, payload))
    return parsed


def _messages(blocks):
    """The events (not the comments, `end` or `lost`) of parsed server-sent events."""
    events = []
    for block in blocks:
        if block[0] == "message":
            events.append(block)
    return events


def _without_comments(blocks):
    kept = []
    for block in blocks:
        if block[0] != "comment":
            kept.append(block)
    return kept


@contextmanager
def _serving(app):
    free = socket.socket()
    free.bind(("127.0.0.1", 0))
    port = free.getsockname()[1]
    free.close()
    server = uvicorn.Server(uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="error",
    ))
    thread = threading.Thread(
        target=server.run,
        daemon=True,
    )
    thread.start()
    deadline = time.monotonic() + 15
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.02)
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=15)


def _write_after(message, gate, outcome):
    """The runner of a live test: one event now, the next ones only when the reader has received the first."""
    time.sleep(0.2)
    message.emit("message_accepted", "message", {"n": 1})
    outcome["gate_was_set"] = gate.wait(10)
    message.emit("step_started", "triage/1", {"n": 2}, step="triage", attempt=1)
    message.emit("message_ended", "message", {"n": 3})


def _begin_later(trace, trace_id):
    time.sleep(0.3)
    message = trace.begin(trace_id, "s-1", "special")
    message.emit("message_accepted", "message")
    message.emit("message_ended", "message")


def _end_later(message, pause_seconds):
    time.sleep(pause_seconds)
    message.emit("message_ended", "message")


def _forget_later(base_url, trace_id, pause_seconds):
    time.sleep(pause_seconds)
    httpx.delete(f"{base_url}/internal/traces/{trace_id}", headers=HEADERS)


# ---- who may call them ----------------------------------------------------------------------------------------------------------------------------------------

ROUTES = (
    ("GET", "/internal/traces"),
    ("GET", "/internal/traces/m-1"),
    ("GET", "/internal/traces/m-1/stream"),
    ("DELETE", "/internal/traces"),
    ("DELETE", "/internal/traces/m-1"),
)


@pytest.mark.parametrize("method, path", ROUTES)
def test_with_the_traces_switch_off_the_routes_do_not_exist_even_with_the_token(method, path):
    client = TestClient(_app(traces=False))
    assert client.request(method, path, headers=HEADERS).status_code == 404


@pytest.mark.parametrize("method, path", ROUTES)
def test_with_the_switch_on_but_no_admin_token_the_routes_do_not_exist(method, path):
    client = TestClient(_app(token=False))
    assert client.request(method, path, headers=HEADERS).status_code == 404


@pytest.mark.parametrize("method, path", ROUTES)
@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer nope"}, {"Authorization": f"Basic {TOKEN}"}],
)
def test_a_call_without_the_token_or_with_a_wrong_one_is_unauthorized(method, path, headers):
    client = TestClient(_app())
    answer = client.request(method, path, headers=headers)
    assert answer.status_code == 401 and TOKEN not in answer.text


def test_the_routes_are_in_the_documentation_only_when_both_the_docs_and_the_traces_are_on():
    with_both = TestClient(_app(docs=True)).get("/openapi.json").json()["paths"]
    assert "/internal/traces" in with_both and "/internal/traces/{trace_id}/stream" in with_both
    traces_off = TestClient(_app(traces=False, docs=True)).get("/openapi.json").json()["paths"]
    assert not [path for path in traces_off if path.startswith("/internal")]


# ---- list and read -----------------------------------------------------------------------------------------------------------------------------------------------

def test_a_message_sent_through_the_public_route_is_listed_and_its_events_are_read():
    client = TestClient(_app(*PLAIN))
    assert _send_message(client)["status"] == "success"
    listing = client.get("/internal/traces", headers=HEADERS).json()
    assert listing["status"] == "success" and listing["data"]["traces"][0]["trace_id"] == MESSAGE_ID
    summary = listing["data"]["traces"][0]
    assert (
        summary["profile"],
        summary["status"],
    ) == (
        "default",
        "ended",
    ) and summary["events"] > 10 and summary["started_at"]
    read = client.get(f"/internal/traces/{MESSAGE_ID}", headers=HEADERS).json()["data"]
    assert read["ended"] is True and read["trace_id"] == MESSAGE_ID and read["last_seq"] == len(read["events"])
    first = read["events"][0]
    assert set(first) == {"trace_id", "seq", "t_ms", "type", "step", "attempt", "node", "data"}
    assert (
        first["seq"],
        first["type"],
        first["data"]["profile"],
    ) == (
        1,
        "message_accepted",
        "default",
    )
    assert read["events"][-1]["type"] == "message_ended"


def test_the_events_after_a_sequence_number_and_the_filter_by_session():
    client = TestClient(_app(*PLAIN, *PLAIN))
    _send_message(client, ONE_ID, "one")
    _send_message(client, TWO_ID, "two")
    after = client.get(f"/internal/traces/{ONE_ID}?after=3", headers=HEADERS).json()["data"]
    assert after["events"][0]["seq"] == 4 and after["last_seq"] > 4
    nothing_new = client.get(
        f"/internal/traces/{ONE_ID}?after={after['last_seq']}",
        headers=HEADERS,
    ).json()["data"]
    assert nothing_new["events"] == [] and nothing_new["ended"] is True
    both = client.get("/internal/traces", headers=HEADERS).json()["data"]["traces"]
    assert [summary["trace_id"] for summary in both] == [TWO_ID, ONE_ID]
    session_id = both[0]["session_id"]
    only_one = client.get(
        f"/internal/traces?session_id={session_id}",
        headers=HEADERS,
    ).json()["data"]["traces"]
    assert [summary["trace_id"] for summary in only_one] == [TWO_ID]
    assert client.get(
        "/internal/traces?session_id=nobody",
        headers=HEADERS,
    ).json()["data"]["traces"] == []


def test_an_unknown_trace_is_a_404_and_a_negative_sequence_is_refused():
    client = TestClient(_app())
    missing = client.get("/internal/traces/nobody", headers=HEADERS)
    assert missing.status_code == 404 and missing.json()["status"] == "error"
    assert client.get("/internal/traces/nobody?after=-1", headers=HEADERS).status_code == 422


# ---- the stream of a message that has ended ----------------------------------------------------------------------------------------------------------------

def test_the_stream_of_a_finished_message_replays_every_event_and_ends():
    client = TestClient(_app(*PLAIN))
    _send_message(client)
    answer = client.get(f"/internal/traces/{MESSAGE_ID}/stream", headers=HEADERS)
    assert answer.status_code == 200 and answer.headers["content-type"].startswith("text/event-stream")
    assert answer.headers["cache-control"] == "no-cache"
    blocks = _blocks(answer.text)
    events = _messages(blocks)
    assert [block[1] for block in events] == list(range(
        1,
        len(events) + 1,
    ))
    assert events[0][2]["type"] == "message_accepted" and events[-1][2]["type"] == "message_ended" and events[0][2]["seq"] == events[0][1]
    assert blocks[-1][0] == "end" and blocks[-1][2] == {
        "trace_id": MESSAGE_ID,
        "last_seq": len(events),
    }


def test_a_stream_continues_after_the_query_value_or_the_last_event_id_of_a_client_that_came_back():
    client = TestClient(_app(*PLAIN))
    _send_message(client)
    total = len([block for block in _blocks(client.get(
        f"/internal/traces/{MESSAGE_ID}/stream",
        headers=HEADERS,
    ).text) if block[0] == "message"])
    by_query = _blocks(client.get(
        f"/internal/traces/{MESSAGE_ID}/stream?after=5",
        headers=HEADERS,
    ).text)
    assert [block[1] for block in _messages(by_query)] == list(range(6, total + 1))
    by_header = _blocks(client.get(
        f"/internal/traces/{MESSAGE_ID}/stream",
        headers={**HEADERS, "Last-Event-ID": "7"},
    ).text)
    assert [block[1] for block in _messages(by_header)] == list(range(8, total + 1))
    caught_up = _blocks(client.get(
        f"/internal/traces/{MESSAGE_ID}/stream?after={total}",
        headers=HEADERS,
    ).text)
    assert [block[0] for block in caught_up] == ["end"]


def test_a_stream_for_a_message_that_never_begins_is_a_404_after_the_wait(monkeypatch):
    monkeypatch.setattr(trace_routes, "START_WAIT_SECONDS", 0.2)
    client = TestClient(_app())
    started = time.monotonic()
    answer = client.get("/internal/traces/nobody/stream", headers=HEADERS)
    assert answer.status_code == 404 and time.monotonic() - started < 5


def test_a_stream_opened_before_the_message_begins_gets_it_when_it_does(monkeypatch):
    monkeypatch.setattr(trace_routes, "START_WAIT_SECONDS", 10.0)
    app = _app()
    client = TestClient(app)
    beginner = threading.Thread(
        target=_begin_later,
        args=(app.state.trace_port, "late-1"),
    )
    beginner.start()
    answer = client.get("/internal/traces/late-1/stream", headers=HEADERS)
    beginner.join()
    blocks = _blocks(answer.text)
    assert answer.status_code == 200 and [block[0] for block in blocks] == [
        "message",
        "message",
        "end",
    ]


# ---- the stream of a message that is running --------------------------------------------------------------------------------------------------------------

def test_the_first_event_reaches_the_reader_before_the_runner_writes_the_next_ones():
    app = _app()
    message = app.state.trace_port.begin("live-1", "s-1", "special")
    gate = threading.Event()
    outcome = {}
    runner = threading.Thread(
        target=_write_after,
        args=(message, gate, outcome),
    )
    runner.start()
    received = []
    with _serving(app) as base_url:
        with httpx.Client(timeout=30) as client:
            with client.stream(
                "GET",
                f"{base_url}/internal/traces/live-1/stream",
                headers=HEADERS,
            ) as response:
                assert response.status_code == 200
                for line in response.iter_lines():
                    received.append(line)
                    if line.startswith("data: ") and not gate.is_set():
                        gate.set()
    runner.join()
    assert outcome["gate_was_set"] is True
    blocks = _blocks("\n".join(received) + "\n\n")
    assert [block[1] for block in _messages(blocks)] == [
        1,
        2,
        3,
    ] and blocks[-1][0] == "end"


def test_a_quiet_message_gets_a_keep_alive_and_the_stream_ends_when_the_message_does(monkeypatch):
    monkeypatch.setattr(trace_routes, "WAIT_SLICE_SECONDS", 0.05)
    monkeypatch.setattr(trace_routes, "SILENT_SLICES_PER_KEEP_ALIVE", 2)
    app = _app()
    message = app.state.trace_port.begin("quiet-1", "s-1", "special")
    message.emit("message_accepted", "message")
    runner = threading.Thread(
        target=_end_later,
        args=(message, 2.5),
    )
    runner.start()
    with _serving(app) as base_url:
        text = httpx.get(
            f"{base_url}/internal/traces/quiet-1/stream",
            headers=HEADERS,
            timeout=30,
        ).text
    runner.join()
    blocks = _blocks(text)
    names = [block[0] for block in blocks]
    assert names[0] == "message" and "comment" in names and names[-2:] == ["message", "end"]


def test_a_message_forgotten_while_it_is_read_ends_the_stream_with_lost(monkeypatch):
    monkeypatch.setattr(trace_routes, "WAIT_SLICE_SECONDS", 0.05)
    app = _app()
    message = app.state.trace_port.begin("gone-1", "s-1", "special")
    message.emit("message_accepted", "message")
    with _serving(app) as base_url:
        forgetter = threading.Thread(
            target=_forget_later,
            args=(base_url, "gone-1", 0.5),
        )
        forgetter.start()
        text = httpx.get(
            f"{base_url}/internal/traces/gone-1/stream",
            headers=HEADERS,
            timeout=30,
        ).text
        forgetter.join()
    blocks = _without_comments(_blocks(text))
    assert [block[0] for block in blocks] == [
        "message",
        "lost",
    ] and blocks[-1][2]["trace_id"] == "gone-1"


# ---- forgetting ---------------------------------------------------------------------------------------------------------------------------------------------------

def test_one_trace_or_all_of_them_are_forgotten_and_forgetting_what_is_not_there_counts_zero():
    client = TestClient(_app(*PLAIN, *PLAIN))
    _send_message(client, ONE_ID, "one")
    _send_message(client, TWO_ID, "two")
    assert client.delete(
        f"/internal/traces/{ONE_ID}",
        headers=HEADERS,
    ).json()["data"] == {"count": 1}
    assert client.get(f"/internal/traces/{ONE_ID}", headers=HEADERS).status_code == 404
    assert client.delete(
        f"/internal/traces/{ONE_ID}",
        headers=HEADERS,
    ).json()["data"] == {"count": 0}
    assert client.delete("/internal/traces", headers=HEADERS).json()["data"] == {"count": 1}
    assert client.get("/internal/traces", headers=HEADERS).json()["data"]["traces"] == []


def test_the_public_routes_do_not_change_when_the_trace_routes_exist():
    client = TestClient(_app(*PLAIN))
    body = _send_message(client)
    assert body["status"] == "success" and set(body["data"]) >= {
        "response",
        "flow",
        "awaiting_user_input",
    }
    assert "trace" not in json.dumps(body).lower()
