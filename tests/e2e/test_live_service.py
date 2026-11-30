"""End-to-end test of a RUNNING ai-agent: it only talks HTTP, it never imports the service.

Start the service by hand (VS Code: "ai-agent: debug (uvicorn, no reload)"), then run or debug this file from another window.
Everything you may want to change is in `e2e_settings.json` (or the file named by E2E_SETTINGS_FILE); E2E_BASE_URL overrides the address.
The token of a profile is never written in the file: `token_env` names the environment variable that holds it.
With the service not running every test here is skipped, so the normal suite is not affected. Real models cost money.
"""
import json
import os
from pathlib import Path
from typing import Any, Dict, Iterator, List

import httpx
import pytest

DEFAULT_SETTINGS_FILE = Path(__file__).with_name("e2e_settings.json")


def load_settings() -> Dict[str, Any]:
    settings_path = Path(os.environ.get("E2E_SETTINGS_FILE", DEFAULT_SETTINGS_FILE))
    with open(settings_path, encoding="utf-8") as settings_file:
        return json.load(settings_file)


SETTINGS = load_settings()
STEPS: List[Dict[str, Any]] = SETTINGS["steps"]


def step_ids() -> List[str]:
    labels = []
    for step in STEPS:
        labels.append(step["label"])
    return labels


@pytest.fixture(scope="module")
def client() -> Iterator[httpx.Client]:
    base_url = os.environ.get("E2E_BASE_URL", SETTINGS["base_url"])
    http_client = httpx.Client(
        base_url=base_url,
        timeout=SETTINGS["timeout_seconds"],
    )
    try:
        http_client.get("/health")
    except httpx.TransportError:
        http_client.close()
        pytest.skip(f"ai-agent is not running at {base_url}")
    yield http_client
    http_client.close()


@pytest.fixture(scope="module")
def session_id(client: httpx.Client) -> Iterator[str]:
    start_body: Dict[str, Any] = {
        "username": SETTINGS["username"],
        "session_name": SETTINGS["session_name"],
    }
    if SETTINGS["email"]:
        start_body["email"] = SETTINGS["email"]
    start_reply = client.post(
        "/session/start",
        json=start_body,
    )
    start_data = start_reply.json()["data"]
    assert start_data["success"], start_data
    started_session_id = start_data["session_id"]
    yield started_session_id
    client.post(
        "/session/end",
        json={"session_id": started_session_id},
    )


def message_body(step: Dict[str, Any], session_id: str) -> Dict[str, Any]:
    body: Dict[str, Any] = {
        "session_id": session_id,
        "message": step["message"],
        "speak_movements": SETTINGS["speak_movements"],
        "client": SETTINGS["client"],
    }
    if step["profile"]:
        body["profile"] = step["profile"]
    if step["token_env"]:
        body["token"] = os.environ[step["token_env"]]
    if step["return"]:
        body["return"] = step["return"]
    if step["inputs"]:
        body["inputs"] = step["inputs"]
    return body


def test_health(client: httpx.Client) -> None:
    health_reply = client.get("/health")
    assert health_reply.status_code == 200


@pytest.mark.parametrize(
    "step",
    STEPS,
    ids=step_ids(),
)
def test_step(client: httpx.Client, session_id: str, step: Dict[str, Any]) -> None:
    reply = client.post(
        "/session/message",
        json=message_body(step, session_id),
    )
    assert reply.status_code == 200
    answer = reply.json()["data"]
    assert answer["success"] is step["expect_success"], answer
    if step["expect_response"]:
        assert answer["response"].strip(), answer
