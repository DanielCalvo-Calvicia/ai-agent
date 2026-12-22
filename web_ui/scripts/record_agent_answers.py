"""Records the answers of the real service app (real files, scripted models, no network, no real model) for the contract tests of web_ui.

Run from the repository root:  windows/Scripts/python.exe web_ui/scripts/record_agent_answers.py
The service runs on PACKS (ADR-025): the answers are those of a copy of the real `packs/` folder made in a temporary folder (the admin writes of the recording never touch the repository).
The answers are written to web_ui/tests/contracts/recorded/. Nothing here calls a real model or a running service."""
import dataclasses
import hashlib
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import glob
for wheel in sorted(glob.glob("vendor/shared_logging-*.whl"))[:1]:
    sys.path.append(os.path.abspath(wheel))

from fastapi.testclient import TestClient

from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from tests.composition_root.helpers import PLAIN, adapters, app_of

TOKEN = "recording-token"
OUT = os.path.join(ROOT, "web_ui", "tests", "contracts", "recorded")
os.makedirs(OUT, exist_ok=True)
HEADERS = {"Authorization": f"Bearer {TOKEN}"}


def save(name, answer):
    try:
        body = answer.json()
    except Exception:
        body = None
    record = {"status": answer.status_code, "json": body}
    if body is None:
        record["text"] = answer.text
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(record, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return body


settings = {
    "AI_AGENT_INTERNAL_ADMIN": "1",
    "AI_AGENT_INTERNAL_DASHBOARD": "1",
    "AI_AGENT_INTERNAL_TRACES": "1",
    "AI_AGENT_INTERNAL_DOCS": "1",
    "AI_AGENT_ADMIN_TOKEN": TOKEN,
}
PACKS_COPY = os.path.join(tempfile.mkdtemp(prefix="web_ui_packs_"), "packs")
shutil.copytree(os.path.join(ROOT, "packs"), PACKS_COPY)


def packs_app(app_settings):
    """The real app over a copy of the real packs, with scripted models."""
    fake = adapters(*PLAIN, settings=app_settings)
    platform = dataclasses.replace(fake.platform, pack_source=PackConfigSource(PACKS_COPY, fake.settings))
    return app_of(dataclasses.replace(fake, platform=platform))


client = TestClient(packs_app(settings))

save("health", client.get("/health"))
started = save("session-start", client.post("/session/start", json={"user_id": "user-1", "username": "ann", "session_name": "web ui"}))
session_id = started["data"]["session_id"]
save(
    "session-message",
    client.post(
        "/session/message",
        json={"user_id": "user-1", "session_id": session_id, "message": "hola", "speak_movements": False, "client": "web_ui", "request_id": "3f2b8c1e-0000-4000-8000-000000000001", "profile": "default-default"},
    ),
)
save("traces-list", client.get("/internal/traces", headers=HEADERS))
save("trace-events", client.get("/internal/traces/3f2b8c1e-0000-4000-8000-000000000001", headers=HEADERS))
save("trace-events-after", client.get("/internal/traces/3f2b8c1e-0000-4000-8000-000000000001?after=3", headers=HEADERS))
stream = client.get("/internal/traces/3f2b8c1e-0000-4000-8000-000000000001/stream", headers=HEADERS)
with open(os.path.join(OUT, "trace-stream.txt"), "w", encoding="utf-8", newline="\n") as handle:
    handle.write(stream.text)
for view in ("sessions", "profiles", "flows", "steps", "models", "prompts", "schemas", "mcp", "configuration", "usage"):
    save("dashboard-" + view, client.get(f"/internal/dashboard/{view}", headers=HEADERS))
save("dashboard-profile-entry", client.get("/internal/dashboard/profiles/default-default", headers=HEADERS))
save("dashboard-prompt-preview", client.get("/internal/dashboard/prompts/preview?profile=default-default&step=draft_writer", headers=HEADERS))
save("admin-list-profile", client.get("/admin/definitions/default/profile", headers=HEADERS))
save("admin-read-profile", client.get("/admin/definitions/default/profile/chat", headers=HEADERS))
save("admin-read-prompt", client.get("/admin/definitions/default/prompt/prompts/7_drawf_writter.txt", headers=HEADERS))
save("admin-dependents", client.get("/admin/definitions/default/flow/conversation/dependents", headers=HEADERS))
chat = client.get("/admin/definitions/default/profile/chat", headers=HEADERS).json()["data"]["content"]
chat["name"] = "chat_v1_0"
chat["token"] = "recording-token-of-the-copy"          # another profile may not share a token
chat["token_sha256"] = hashlib.sha256(chat["token"].encode("utf-8")).hexdigest()
create_headers = {**HEADERS, "If-None-Match": "*"}
save("admin-create", client.put("/admin/definitions/default/profile/chat_v1_0", json={"content": chat}, headers=create_headers))
save("admin-create-exists", client.put("/admin/definitions/default/profile/chat_v1_0", json={"content": chat}, headers=create_headers))
save("admin-remove", client.delete("/admin/definitions/default/profile/chat_v1_0", headers=HEADERS))
save("admin-pack-not-found", client.get("/admin/definitions/nowhere/profile", headers=HEADERS))
save("admin-wrong-token", client.get("/admin/definitions/default/profile", headers={"Authorization": "Bearer nope"}))
save("session-message-no-profile", client.post("/session/message", json={"user_id": "user-1", "session_id": session_id, "message": "hola", "speak_movements": False, "client": "web_ui"}))
save("session-end", client.post("/session/end", json={"user_id": "user-1", "session_id": session_id}))
save("traces-forget-one", client.delete("/internal/traces/3f2b8c1e-0000-4000-8000-000000000001", headers=HEADERS))

off = TestClient(packs_app({}))
save("off-traces", off.get("/internal/traces"))
save("off-dashboard", off.get("/internal/dashboard/configuration"))
save("off-admin", off.get("/admin/definitions/default/profile"))
save("off-openapi", off.get("/openapi.json"))
shutil.rmtree(os.path.dirname(PACKS_COPY), ignore_errors=True)
print("recorded", len(os.listdir(OUT)))
