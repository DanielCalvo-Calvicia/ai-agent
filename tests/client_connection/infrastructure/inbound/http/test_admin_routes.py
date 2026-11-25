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
from tests.application.engine.assembly.helpers import ROOT
from tests.application.engine.flow.helpers import TRIAGE, ok
from tests.application.fakes import FakeClock, FakeIds, FakeRandom, FakeSettings, RecordingUsageReporter, ScriptedLLM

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
        settings = FakeSettings({"AI_AGENT_RETRY_WAIT_SECONDS": "0"})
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
