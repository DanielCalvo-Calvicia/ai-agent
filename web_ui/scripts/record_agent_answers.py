"""Records the answers of the real service app (real files, scripted models, no network, no real model) for the contract tests of web_ui.

Run from the repository root:  windows\Scripts\python.exe web_ui\scriptsecord_agent_answers.py
The answers are written to web_ui/tests/contracts/recorded/. Nothing here calls a real model or a running service."""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import glob
for wheel in sorted(glob.glob("vendor/shared_logging-*.whl"))[:1]:
    sys.path.append(os.path.abspath(wheel))

from fastapi.testclient import TestClient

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
client = TestClient(app_of(adapters(*PLAIN, settings=settings)))

save("health", client.get("/health"))
started = save("session-start", client.post("/session/start", json={"user_id": "user-1", "username": "ann", "session_name": "web ui"}))
session_id = started["data"]["session_id"]
save(
    "session-message",
    client.post(
        "/session/message",
        json={"user_id": "user-1", "session_id": session_id, "message": "hola", "speak_movements": False, "client": "web_ui", "request_id": "3f2b8c1e-0000-4000-8000-000000000001"},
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
save("dashboard-profile-entry", client.get("/internal/dashboard/profiles/chat", headers=HEADERS))
save("dashboard-prompt-preview", client.get("/internal/dashboard/prompts/preview?profile=chat&step=draft_writer", headers=HEADERS))
save("admin-list-profile", client.get("/admin/definitions/profile", headers=HEADERS))
save("admin-read-profile", client.get("/admin/definitions/profile/chat", headers=HEADERS))
save("admin-read-prompt", client.get("/admin/definitions/prompt/prompts/7_drawf_writter.txt", headers=HEADERS))
save("admin-dependents", client.get("/admin/definitions/flow/conversation/dependents", headers=HEADERS))
chat = client.get("/admin/definitions/profile/chat", headers=HEADERS).json()["data"]["content"]
chat["name"] = "chat_v1-0"
create_headers = {**HEADERS, "If-None-Match": "*"}
save("admin-create", client.put("/admin/definitions/profile/chat_v1-0", json={"content": chat}, headers=create_headers))
save("admin-create-exists", client.put("/admin/definitions/profile/chat_v1-0", json={"content": chat}, headers=create_headers))
save("admin-remove", client.delete("/admin/definitions/profile/chat_v1-0", headers=HEADERS))
save("admin-wrong-token", client.get("/admin/definitions/profile", headers={"Authorization": "Bearer nope"}))
save("session-end", client.post("/session/end", json={"user_id": "user-1", "session_id": session_id}))
save("traces-forget-one", client.delete("/internal/traces/3f2b8c1e-0000-4000-8000-000000000001", headers=HEADERS))

off = TestClient(app_of(adapters(*PLAIN, settings={})))
save("off-traces", off.get("/internal/traces"))
save("off-dashboard", off.get("/internal/dashboard/configuration"))
save("off-admin", off.get("/admin/definitions/profile"))
save("off-openapi", off.get("/openapi.json"))
print("recorded", len(os.listdir(OUT)))
