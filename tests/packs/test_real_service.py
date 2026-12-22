"""T-15.6 and T-15.7 (ADR-025): the service started on the REAL `packs/` folder of the repository (scripted models, no key, no cost): it starts, answers with the public name of a profile and
refuses a request with no profile and an old name."""
import dataclasses
import json
import pathlib

import pytest
from fastapi.testclient import TestClient

from composition_root.containers.service_container import create_app
from composition_root.startup.startup_errors import StartupError
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from tests.composition_root.helpers import adapters
from tests.support.assembly import ROOT
from tests.support.flow import TRIAGE, ok

PACKS = pathlib.Path(ROOT) / "packs"
ENVIRONMENT = {
    "GOOGLE_API_KEY": "set",
    "ANTHROPIC_API_KEY": "set",
    "DYNAMICS_MCP_URL": "http://placeholder.invalid/mcp",
}


def _out(*script, settings=None):
    out = adapters(
        *script,
        settings={**ENVIRONMENT, **(settings or {})},
    )
    platform = dataclasses.replace(
        out.platform,
        pack_source=PackConfigSource(
            str(PACKS),
            out.settings,
        ),
    )
    return dataclasses.replace(
        out,
        platform=platform,
    )


def _client(out) -> TestClient:
    return TestClient(
        create_app(
            str(ROOT),
            out.platform,
            out.capabilities,
            init_logs=False,
        ),
    )


def _token(pack_name: str, profile_name: str) -> str:
    profile_file = PACKS / pack_name / "profiles" / f"{profile_name}.json"
    return json.loads(profile_file.read_text(encoding="utf-8"))["token"]


def _send(test_client: TestClient, profile=None, token=None):
    session_id = test_client.post(
        "/session/start",
        json={"user_id": "user-1", "username": "ann"},
    ).json()["data"]["session_id"]
    body = {
        "user_id": "user-1",
        "session_id": session_id,
        "message": "hello",
    }
    if profile is not None:
        body["profile"] = profile
    if token is not None:
        body["token"] = token
    return test_client.post(
        "/session/message",
        json=body,
    ).json()["data"]


def test_the_service_starts_on_the_real_packs_and_answers_a_profile_by_its_public_name():
    out = _out(ok(**TRIAGE))
    test_client = _client(out)
    answer = _send(
        test_client,
        "default-identification",
        _token("default", "identification"),
    )
    assert answer["success"] is True
    assert {record.profile for record, _, _, _ in out.usage_reporter.reports} == {"default-identification"}


def test_a_request_with_no_profile_and_an_old_name_are_refused_before_any_model_is_called():
    out = _out()
    test_client = _client(out)
    assert _send(test_client)["error_code"] == "PROFILE_REQUIRED"
    assert _send(
        test_client,
        "identification",
        _token("default", "identification"),
    )["error_code"] == "INVALID_PROFILE"
    assert out.llm.requests == []


@pytest.mark.parametrize(
    "variable_name",
    ["GOOGLE_API_KEY", "ANTHROPIC_API_KEY", "DYNAMICS_MCP_URL"],
)
def test_a_variable_a_real_pack_needs_stops_the_start_and_is_named(variable_name):
    out = _out(settings={variable_name: ""})
    with pytest.raises(StartupError) as refused:
        _client(out)
    assert variable_name in str(refused.value)
