"""T-15.14 (ADR-025): the service runs on packs. Each pack is its own configuration with its own files; a message to `<pack>-<profile>` runs the profile of that pack, the metrics carry
the public name, and a request with no profile, an old name or a wrong token is refused before any model is called."""
import dataclasses
import json
import pathlib
import shutil

import pytest
from fastapi.testclient import TestClient

from composition_root.containers.service_container import create_app
from composition_root.startup.startup_errors import StartupError
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from tests.composition_root.helpers import adapters
from tests.support.assembly import ROOT
from tests.support.flow import TRIAGE, ok
from tests.support.flat_resources import RESOURCES_VIEW

MARKER = "A-LINE-ONLY-THE-EXTRA-PACK-HAS"
TRIAGE_PROMPT = "prompts/1_triage_specialist.txt"


def _packs(tmp_path: pathlib.Path) -> pathlib.Path:
    """`default` and `extra`: two packs that are each a copy of the repository's files, so both have a step called `triage_specialist` and a profile called `identification`. The prompt
    of that step in `extra` has one line more, which is how a test tells which pack answered."""
    packs_folder = tmp_path / "packs"
    for pack_name in ("default", "extra"):
        shutil.copytree(
            RESOURCES_VIEW,
            packs_folder / pack_name,
        )
    prompt = packs_folder / "extra" / TRIAGE_PROMPT
    prompt.write_text(
        prompt.read_text(encoding="utf-8") + "\n" + MARKER + "\n",
        encoding="utf-8",
    )
    return packs_folder


def _token_of(packs_folder: pathlib.Path, pack_name: str, profile_name: str) -> str:
    profile_file = packs_folder / pack_name / "profiles" / f"{profile_name}.json"
    return json.loads(profile_file.read_text(encoding="utf-8"))["token"]


def _out(packs_folder: pathlib.Path, *script, settings=None):
    """The fakes of the wiring tests, with the packs folder as the source of the packs."""
    out = adapters(
        *script,
        settings=settings,
    )
    platform = dataclasses.replace(
        out.platform,
        pack_source=PackConfigSource(
            str(packs_folder),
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


def _send(test_client: TestClient, profile=None, token=None, message="hello"):
    session_id = test_client.post(
        "/session/start",
        json={"user_id": "user-1", "username": "ann"},
    ).json()["data"]["session_id"]
    body = {
        "user_id": "user-1",
        "session_id": session_id,
        "message": message,
    }
    if profile is not None:
        body["profile"] = profile
    if token is not None:
        body["token"] = token
    return test_client.post(
        "/session/message",
        json=body,
    ).json()["data"]


def _prompts_sent(out):
    return [str(request) for request in out.llm.requests]


def test_a_message_to_a_pack_runs_the_profile_of_that_pack_with_its_own_files(tmp_path):
    packs_folder = _packs(tmp_path)
    out = _out(
        packs_folder,
        ok(**TRIAGE),
        ok(**TRIAGE),
    )
    test_client = _client(out)
    extra = _send(
        test_client,
        "extra-identification",
        _token_of(packs_folder, "extra", "identification"),
    )
    default = _send(
        test_client,
        "default-identification",
        _token_of(packs_folder, "default", "identification"),
    )
    assert extra["success"] is True and default["success"] is True
    sent = _prompts_sent(out)
    assert len(sent) == 2
    assert MARKER in sent[0] and MARKER not in sent[1]


def test_the_metrics_carry_the_public_name_of_the_profile(tmp_path):
    packs_folder = _packs(tmp_path)
    out = _out(
        packs_folder,
        ok(**TRIAGE),
    )
    _send(
        _client(out),
        "extra-identification",
        _token_of(packs_folder, "extra", "identification"),
    )
    profiles = {record.profile for record, _, _, _ in out.usage_reporter.reports}
    assert profiles == {"extra-identification"}


def test_a_request_with_no_profile_is_refused_before_any_model_is_called(tmp_path):
    out = _out(_packs(tmp_path))
    answer = _send(_client(out))
    assert answer["success"] is False and answer["error_code"] == "PROFILE_REQUIRED"
    assert out.llm.requests == []


@pytest.mark.parametrize(
    "profile",
    [
        "identification",
        "special",
        "extra",
        "nope-identification",
        "extra-nope",
        "Extra-Identification",
        "-identification",
    ],
)
def test_an_old_name_an_unknown_pack_or_an_unknown_profile_is_the_one_generic_refusal(tmp_path, profile):
    out = _out(_packs(tmp_path))
    answer = _send(
        _client(out),
        profile,
        "whatever",
    )
    assert answer["success"] is False and answer["error_code"] == "INVALID_PROFILE"
    assert out.llm.requests == []


def test_a_wrong_token_is_the_same_refusal(tmp_path):
    out = _out(_packs(tmp_path))
    answer = _send(
        _client(out),
        "extra-identification",
        "not-the-token",
    )
    assert answer["error_code"] == "INVALID_PROFILE" and out.llm.requests == []


def test_the_token_of_one_pack_is_checked_against_the_profile_of_that_pack(tmp_path):
    packs_folder = _packs(tmp_path)
    profile_file = packs_folder / "extra" / "profiles" / "identification.json"
    profile = json.loads(profile_file.read_text(encoding="utf-8"))
    profile.pop("token")
    profile["token_sha256"] = "0" * 63 + "1"
    profile_file.write_text(
        json.dumps(profile),
        encoding="utf-8",
    )
    out = _out(
        packs_folder,
        ok(**TRIAGE),
    )
    test_client = _client(out)
    refused = _send(
        test_client,
        "extra-identification",
        _token_of(packs_folder, "default", "identification"),
    )
    accepted = _send(
        test_client,
        "default-identification",
        _token_of(packs_folder, "default", "identification"),
    )
    assert refused["error_code"] == "INVALID_PROFILE" and accepted["success"] is True


def test_the_profile_default_of_a_pack_needs_no_token_as_before(tmp_path):
    out = _out(
        _packs(tmp_path),
        ok(**TRIAGE),
    )
    answer = _send(
        _client(out),
        "default-default",
    )
    assert answer["error_code"] != "INVALID_PROFILE"


def test_a_broken_pack_stops_the_service_at_start(tmp_path):
    packs_folder = _packs(tmp_path)
    (packs_folder / "extra" / "profiles" / "chat.json").write_text("{ broken", encoding="utf-8")
    with pytest.raises(StartupError) as stopped:
        _client(_out(packs_folder))
    assert "packs/extra/profiles/chat" in str(stopped.value)


def test_a_missing_variable_a_pack_needs_stops_the_service_at_start(tmp_path):
    packs_folder = _packs(tmp_path)
    (packs_folder / "extra" / "pack.json").write_text(
        json.dumps({"requires_env": ["EXTRA_PACK_NEEDS_THIS"]}),
        encoding="utf-8",
    )
    with pytest.raises(StartupError) as stopped:
        _client(_out(packs_folder))
    assert "EXTRA_PACK_NEEDS_THIS" in str(stopped.value)


def test_without_a_packs_folder_the_service_runs_on_resources_as_before():
    out = adapters(
        ok(**TRIAGE),
        packs=False,
    )
    answer = _send(
        _client(out),
        "identification",
        json.loads((RESOURCES_VIEW / "profiles" / "identification.json").read_text(encoding="utf-8"))["token"],
    )
    assert answer["success"] is True


# ---- the dashboard and the description of a service that runs on packs ---------------------------------------------------------------------------

ADMIN_TOKEN = "an-admin-token-for-the-pack-tests"
HEADERS = {"Authorization": f"Bearer {ADMIN_TOKEN}"}


def _dashboard(tmp_path):
    packs_folder = _packs(tmp_path)
    out = _out(
        packs_folder,
        settings={
            "AI_AGENT_INTERNAL_DASHBOARD": "1",
            "AI_AGENT_ADMIN_TOKEN": ADMIN_TOKEN,
        },
    )
    return _client(out)


def _content(test_client: TestClient, path: str):
    answer = test_client.get(
        path,
        headers=HEADERS,
    )
    assert answer.status_code == 200, (path, answer.text[:300])
    return answer.json()["data"]["content"]


def test_the_dashboard_lists_the_profiles_of_every_pack_by_public_name_with_their_pack(tmp_path):
    test_client = _dashboard(tmp_path)
    profiles = _content(
        test_client,
        "/internal/dashboard/profiles",
    )
    by_name = {entry["name"]: entry for entry in profiles}
    assert "default-chat" in by_name and "extra-chat" in by_name
    assert by_name["extra-chat"]["pack"] == "extra" and by_name["extra-chat"]["local_name"] == "chat"
    assert "chat" not in by_name


def test_a_flow_or_a_step_of_the_dashboard_is_named_by_its_pack_so_two_packs_do_not_clash(tmp_path):
    test_client = _dashboard(tmp_path)
    flows = {entry["name"] for entry in _content(test_client, "/internal/dashboard/flows")}
    steps = {entry["name"] for entry in _content(test_client, "/internal/dashboard/steps")}
    assert {"default/conversation", "extra/conversation"} <= flows
    assert {"default/triage_specialist", "extra/triage_specialist"} <= steps


def test_the_configuration_view_says_the_packs_and_the_profiles_that_run(tmp_path):
    test_client = _dashboard(tmp_path)
    state = _content(
        test_client,
        "/internal/dashboard/configuration",
    )
    assert state["packs"] == ["default", "extra"]
    assert "extra-special" in state["profiles_running"] and "special" not in state["profiles_running"]


def test_the_prompts_and_schemas_views_are_one_per_pack(tmp_path):
    test_client = _dashboard(tmp_path)
    for view in ("prompts", "schemas", "models"):
        content = _content(
            test_client,
            f"/internal/dashboard/{view}",
        )
        assert sorted(content["by_pack"]) == ["default", "extra"], view


def test_the_prompt_preview_of_a_profile_of_a_pack_reads_the_files_of_that_pack(tmp_path):
    test_client = _dashboard(tmp_path)
    previews = {}
    for public_name in ("extra-identification", "default-identification"):
        answer = test_client.get(
            "/internal/dashboard/prompts/preview",
            params={"profile": public_name, "step": "triage_specialist"},
            headers=HEADERS,
        )
        assert answer.status_code == 200 and answer.json()["data"].get("content") is not None, (
            public_name,
            answer.text[:300],
        )
        previews[public_name] = answer.json()["data"]["content"]["prompt"]
    assert MARKER in previews["extra-identification"] and MARKER not in previews["default-identification"]
    missing = test_client.get(
        "/internal/dashboard/prompts/preview",
        params={"profile": "identification", "step": "triage_specialist"},
        headers=HEADERS,
    )
    assert missing.status_code == 404 and missing.json()["message"] == "No such profile."
