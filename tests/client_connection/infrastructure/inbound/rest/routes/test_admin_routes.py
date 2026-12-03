"""T-12.20: the admin door over HTTP, through the whole chain (routes, client port, runtime door, admin service, engine definitions door) over a copy of `resources/`: a definition added,
changed or removed is used by the next message; one that does not validate changes nothing; without the token the routes do not exist."""
import hashlib
import json
import pathlib
import shutil

import pytest
from fastapi.testclient import TestClient

from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.service_container import create_app
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from engine.infrastructure.outbound.config.file_resources import FileResources
from tests.support.assembly import ROOT
from tests.support.flow import TRIAGE, ok
from tests.support.fakes import FakeClock, FakeIds, FakeRandom, FakeSettings, RecordingUsageReporter, ScriptedLLM

TOKEN = "an-admin-token-for-the-tests"
PROFILE_TOKEN = "a-profile-token"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}


class World:
    folder: pathlib.Path
    client: TestClient
    llm: ScriptedLLM

    def __init__(self, tmp_path, admin_token=TOKEN, script=()):
        self.folder = tmp_path / "resources"
        shutil.copytree(ROOT / "resources", self.folder)
        settings = FakeSettings({
            "AI_AGENT_RETRY_WAIT_SECONDS": "0",
            "AI_AGENT_INTERNAL_ADMIN": "1",
            "AI_AGENT_INTERNAL_DOCS": "1",
        })
        if admin_token:
            settings.set("AI_AGENT_ADMIN_TOKEN", admin_token)
        self.llm = ScriptedLLM(*script)
        platform = PlatformContainer(
            settings=settings,
            resources=FileResources(str(self.folder)),
            config_source=FileConfigSource(
                str(self.folder),
                settings,
            ),
            clock=FakeClock(),
            ids=FakeIds(),
            random=FakeRandom(1),
        )
        capabilities = CapabilitiesContainer(
            llm=self.llm,
            usage_reporter=RecordingUsageReporter(),
        )
        self.client = TestClient(create_app(
            str(ROOT),
            platform,
            capabilities,
            init_logs=False,
        ))

    def put(self, kind, name, content, headers=HEADERS):
        return self.client.put(
            f"/admin/definitions/{kind}/{name}",
            json={"content": content},
            headers=headers,
        )

    def stored(self, *parts):
        return json.loads(self.folder.joinpath(*parts).read_text(encoding="utf-8"))

    def message(self, profile, token):
        session = self.client.post(
            "/session/start",
            json={"user_id": "user-1", "username": "ann"},
        ).json()["data"]["session_id"]
        return self.client.post(
            "/session/message",
            json={
                "user_id": "user-1",
                "session_id": session,
                "message": "hello",
                "profile": profile,
                "token": token,
            },
        ).json()


def _identification_copy(world, name):
    profile = world.stored("profiles", "identification.json")
    return {
        **profile,
        "name": name,
        "token_sha256": hashlib.sha256(PROFILE_TOKEN.encode("utf-8")).hexdigest(),
        "token": PROFILE_TOKEN,
    }


# ---- who may call it --------------------------------------------------------------------------------------------------------------------

def test_without_the_admin_token_set_the_routes_do_not_exist(tmp_path):
    world = World(tmp_path, admin_token="")
    assert world.client.get("/admin/definitions/profile", headers=HEADERS).status_code == 404
    assert world.put("profile", "x", {}).status_code == 404
    assert not [path for path in world.client.get("/openapi.json").json()["paths"] if path.startswith("/admin")]


def test_a_call_without_the_token_or_with_a_wrong_one_is_unauthorized(tmp_path):
    world = World(tmp_path)
    assert world.client.get("/admin/definitions/profile").status_code == 401
    assert world.client.get(
        "/admin/definitions/profile",
        headers={"Authorization": "Bearer nope"},
    ).status_code == 401
    assert world.client.get(
        "/admin/definitions/profile",
        headers={"Authorization": f"Basic {TOKEN}"},
    ).status_code == 401
    assert world.put("profile", "x", {}, headers={}).status_code == 401
    assert TOKEN not in world.client.get("/admin/definitions/profile").text


# ---- a definition used by the next message --------------------------------------------------------------------------------------------------

def test_a_profile_added_while_the_service_runs_is_served_by_the_next_message_and_refused_once_removed(tmp_path):
    world = World(
        tmp_path,
        script=[ok(**TRIAGE)],
    )
    assert world.message("ident2", PROFILE_TOKEN)["data"]["error_code"] == "INVALID_PROFILE"
    added = world.put(
        "profile",
        "ident2",
        _identification_copy(world, "ident2"),
    ).json()
    assert added["status"] == "success" and added["data"]["success"] is True and added["data"]["version"] == 2
    assert world.stored("profiles", "ident2.json")["name"] == "ident2"
    served = world.message("ident2", PROFILE_TOKEN)
    assert served["status"] == "success" and served["data"]["profile"] == "ident2"
    removed = world.client.delete("/admin/definitions/profile/ident2", headers=HEADERS).json()
    assert removed["data"]["success"] is True and not (world.folder / "profiles" / "ident2.json").exists()
    assert world.message("ident2", PROFILE_TOKEN)["data"]["error_code"] == "INVALID_PROFILE"


def test_an_edited_prompt_is_served_by_the_next_message(tmp_path):
    world = World(
        tmp_path,
        script=[ok(**TRIAGE)],
    )
    changed = world.put(
        "prompt",
        "prompts/1_triage_specialist.txt",
        "A new triage prompt: answer with the JSON object only.",
    ).json()
    assert changed["data"]["success"] is True and changed["data"]["version"] == 2
    answer = world.message("identification", "unused")
    assert answer["data"]["error_code"] == "INVALID_PROFILE"                         # the token above is not the profile's: no model was asked
    world.client.put(
        "/admin/definitions/profile/ident2",
        json={"content": _identification_copy(world, "ident2")},
        headers=HEADERS,
    )
    assert world.message("ident2", PROFILE_TOKEN)["status"] == "success"
    assert "A new triage prompt" in world.llm.requests[0].system_prompt.content.value


# ---- a definition that does not validate --------------------------------------------------------------------------------------------------------

def test_a_definition_that_does_not_validate_is_an_error_with_its_problems_and_changes_nothing(tmp_path):
    world = World(tmp_path)
    bad = {**_identification_copy(world, "broken"), "flow": "no_such_flow"}
    answer = world.put("profile", "broken", bad).json()
    assert answer["status"] == "error" and answer["data"]["success"] is False and answer["data"]["error_code"] == "INVALID_DEFINITION"
    assert answer["data"]["problems"] and not (world.folder / "profiles" / "broken.json").exists() and answer["data"]["version"] == 1


def test_what_something_still_needs_cannot_be_removed(tmp_path):
    world = World(tmp_path)
    for kind, name in (("flow", "conversation"), ("profile", "default"), ("model_set", "proven")):
        answer = world.client.delete(f"/admin/definitions/{kind}/{name}", headers=HEADERS).json()
        assert answer["data"]["success"] is False and answer["data"]["error_code"] == "INVALID_DEFINITION", (
            kind,
            name,
        )
    assert (world.folder / "flows" / "conversation.json").is_file() and (world.folder / "profiles" / "default.json").is_file()


def test_an_unknown_kind_and_a_missing_definition_say_so(tmp_path):
    world = World(tmp_path)
    assert world.client.get(
        "/admin/definitions/cheese",
        headers=HEADERS,
    ).json()["data"]["error_code"] == "UNKNOWN_KIND"
    missing = world.client.delete("/admin/definitions/profile/nobody", headers=HEADERS).json()
    assert missing["data"]["error_code"] == "DEFINITION_NOT_FOUND"


# ---- reading, listing and reloading ---------------------------------------------------------------------------------------------------------------

def test_a_definition_is_read_a_kind_is_listed_and_the_files_are_reloaded(tmp_path):
    world = World(tmp_path)
    listed = world.client.get("/admin/definitions/profile", headers=HEADERS).json()["data"]
    assert listed["success"] is True and "default" in listed["names"]
    read = world.client.get("/admin/definitions/profile/chat", headers=HEADERS).json()["data"]
    assert read["content"]["name"] == "chat"
    prompt = world.client.get(
        "/admin/definitions/prompt/prompts/7_drawf_writter.txt",
        headers=HEADERS,
    ).json()["data"]
    assert prompt["success"] is True and "DRAFT WRITER" in prompt["content"]
    unchanged = world.client.post("/admin/reload", headers=HEADERS).json()["data"]
    assert unchanged["success"] is True and unchanged["status"] == "unchanged" and unchanged["version"] == 1
    profile = world.stored("profiles", "chat.json")
    (world.folder / "profiles" / "chat.json").write_text(
        json.dumps({**profile, "models": "claude_sonnet"}),
        encoding="utf-8",
    )
    swapped = world.client.post("/admin/reload", headers=HEADERS).json()["data"]
    assert swapped["status"] == "swapped" and swapped["version"] == 2
    (world.folder / "profiles" / "default.json").write_text("{ broken", encoding="utf-8")
    refused = world.client.post("/admin/reload", headers=HEADERS).json()
    assert refused["status"] == "error" and refused["data"]["error_code"] == "RELOAD_REFUSED" and refused["data"]["version"] == 2


@pytest.mark.parametrize(
    "kind, name, content",
    [
        ("flow", "conversation_copy", None),
        ("step", "draft_writer_copy", None),
        ("model_set", "proven_copy", None),
    ],
)
def test_a_flow_a_step_and_a_model_set_are_added_changed_and_removed_over_http(tmp_path, kind, name, content):
    world = World(tmp_path)
    source = {"flow": "conversation", "step": "draft_writer", "model_set": "proven"}[kind]
    folder = {"flow": "flows", "step": "step_defs", "model_set": "model_sets"}[kind]
    original = world.stored(folder, f"{source}.json")
    body = {**original, "name": name}
    assert world.put(kind, name, body).json()["data"]["success"] is True
    assert world.stored(folder, f"{name}.json")["name"] == name
    note_key = "_about" if kind == "model_set" else "about"
    edited = {**body, note_key: "Edited."}
    assert world.put(
        kind,
        name,
        edited,
    ).json()["data"]["success"] is True and world.stored(
        folder,
        f"{name}.json",
    )[note_key] == "Edited."
    assert world.client.delete(
        f"/admin/definitions/{kind}/{name}",
        headers=HEADERS,
    ).json()["data"]["success"] is True
    assert not (world.folder / folder / f"{name}.json").exists()


# ---- T-13.7: create-only (`If-None-Match: *`) and the dependents of a definition -----------------------------------------------------------------------------

CREATE_ONLY = {**HEADERS, "If-None-Match": "*"}


def _create(world, kind, name, content, headers=CREATE_ONLY):
    return world.client.put(
        f"/admin/definitions/{kind}/{name}",
        json={"content": content},
        headers=headers,
    )


def _dependents(world, kind, name):
    answer = world.client.get(f"/admin/definitions/{kind}/{name}/dependents", headers=HEADERS)
    assert answer.status_code == 200, (kind, name, answer.text[:200])
    return answer.json()["data"]


def test_a_create_only_request_creates_a_new_definition_and_never_replaces_one(tmp_path):
    world = World(tmp_path)
    content = _identification_copy(world, "ident_v1-0")
    created = _create(world, "profile", "ident_v1-0", content)
    assert created.status_code == 200 and created.json()["data"]["success"] is True and created.json()["data"]["version"] == 2
    assert world.stored("profiles", "ident_v1-0.json")["name"] == "ident_v1-0"
    changed = {**content, "about": "A second try."}
    refused = _create(world, "profile", "ident_v1-0", changed)
    body = refused.json()
    assert refused.status_code == 409 and body["status"] == "error" and body["data"]["error_code"] == "DEFINITION_EXISTS"
    assert body["data"]["success"] is False and body["data"]["version"] == 2 and "already" in body["data"]["message"]
    assert world.stored("profiles", "ident_v1-0.json") == content


def test_an_existing_original_is_never_overwritten_by_a_create_only_request(tmp_path):
    world = World(tmp_path)
    before = world.stored("profiles", "chat.json")
    refused = _create(world, "profile", "chat", {**before, "about": "Overwritten?"})
    assert refused.status_code == 409 and refused.json()["data"]["error_code"] == "DEFINITION_EXISTS"
    assert world.stored("profiles", "chat.json") == before
    for kind, name in (("flow", "conversation"), ("step", "draft_writer"), ("model_set", "proven")):
        assert _create(world, kind, name, {}).status_code == 409, (kind, name)
    prompt = _create(
        world,
        "prompt",
        "prompts/7_drawf_writter.txt",
        "A different draft writer prompt.",
    )
    assert prompt.status_code == 409 and "DRAFT WRITER" in (world.folder / "prompts" / "7_drawf_writter.txt").read_text(encoding="utf-8")


def test_without_the_header_or_with_another_value_the_request_still_replaces_as_before(tmp_path):
    world = World(tmp_path)
    content = _identification_copy(world, "ident2")
    assert world.put("profile", "ident2", content).json()["data"]["success"] is True
    again = {**content, "about": "Replaced."}
    assert world.put("profile", "ident2", again).json()["data"]["success"] is True
    assert world.stored("profiles", "ident2.json")["about"] == "Replaced."
    other = _create(
        world,
        "profile",
        "ident2",
        {**content, "about": "Replaced again."},
        headers={**HEADERS, "If-None-Match": '"some-etag"'},
    )
    assert other.status_code == 200 and world.stored(
        "profiles",
        "ident2.json",
    )["about"] == "Replaced again."


def test_a_create_only_request_that_does_not_validate_is_refused_for_its_problems_not_as_existing(tmp_path):
    world = World(tmp_path)
    bad = {**_identification_copy(world, "broken_v1-0"), "flow": "no_such_flow"}
    answer = _create(world, "profile", "broken_v1-0", bad).json()
    assert answer["data"]["error_code"] == "INVALID_DEFINITION" and answer["data"]["problems"]
    assert not (world.folder / "profiles" / "broken_v1-0.json").exists()


def test_create_only_needs_the_token_like_every_admin_route(tmp_path):
    world = World(tmp_path)
    content = _identification_copy(world, "ident_v1-0")
    denied = _create(world, "profile", "ident_v1-0", content, headers={"If-None-Match": "*"})
    assert denied.status_code == 401 and not (world.folder / "profiles" / "ident_v1-0.json").exists()


def test_the_dependents_of_each_kind_are_listed_through_the_admin_route(tmp_path):
    world = World(tmp_path)
    step = _dependents(world, "step", "triage_specialist")
    assert step["success"] is True and "flow/special" in step["names"] and "flow/identification" in step["names"] and step["names"] == sorted(step["names"])
    assert _dependents(world, "flow", "conversation")["names"] == ["profile/chat"]
    sets = _dependents(world, "model_set", "proven")["names"]
    assert "profile/default" in sets and "profile/identification" in sets
    assert "profile/dynamics" in _dependents(world, "mcp_server", "dynamics_microservice")["names"]
    assert _dependents(
        world,
        "prompt",
        "prompts/1_triage_specialist.txt",
    )["names"] == ["step/triage_specialist"]
    assert _dependents(
        world,
        "profile",
        "chat",
    )["names"] == [] and _dependents(
        world,
        "state_fields",
        "state_fields",
    )["names"] == []


def test_the_dependents_of_something_that_is_not_there_or_of_an_unknown_kind_say_so(tmp_path):
    world = World(tmp_path)
    missing = world.client.get("/admin/definitions/step/nothing/dependents", headers=HEADERS).json()
    assert missing["data"]["error_code"] == "DEFINITION_NOT_FOUND"
    unknown = world.client.get("/admin/definitions/cheese/x/dependents", headers=HEADERS).json()
    assert unknown["data"]["error_code"] == "UNKNOWN_KIND"
    assert world.client.get("/admin/definitions/step/triage_specialist/dependents").status_code == 401


def test_the_dependents_route_does_not_swallow_the_read_of_a_definition_with_a_path_for_a_name(tmp_path):
    world = World(tmp_path)
    read = world.client.get("/admin/definitions/profile/chat", headers=HEADERS).json()["data"]
    assert read["success"] is True and read["content"]["name"] == "chat"
    prompt = world.client.get(
        "/admin/definitions/prompt/prompts/7_drawf_writter.txt",
        headers=HEADERS,
    ).json()["data"]
    assert prompt["success"] is True and "DRAFT WRITER" in prompt["content"]
    assert _dependents(
        world,
        "prompt",
        "prompts/7_drawf_writter.txt",
    )["names"] == ["step/draft_writer"]
