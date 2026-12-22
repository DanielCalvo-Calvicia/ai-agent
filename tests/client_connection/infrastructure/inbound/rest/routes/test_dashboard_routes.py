"""T-13.6 (ADR-023): the dashboard routes. They exist only with the dashboard switch and the admin token, need the bearer token, and show everything the service is configured with and has
running, read-only, through the real app over the real files of the repository, and **never a key, an address, a token or its hash, an email or a word of a user's message**."""
import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from tests.composition_root.helpers import PLAIN, adapters, app_of
from tests.support.flow import ASK, TRIAGE, ok, text

TOKEN = "an-admin-token-for-the-tests"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
USER = {
    "user_id": "user-1",
    "username": "ann",
    "email": "ann@example.com",
    "session_name": "a chat",
}
VIEWS = (
    "sessions",
    "profiles",
    "flows",
    "steps",
    "models",
    "prompts",
    "schemas",
    "mcp",
    "configuration",
    "usage",
)
THE_WORDS_OF_THE_USER = "mi número secreto es 12345 y vivo en Girona"


def _app(*script, dashboard=True, traces=False, token=True, docs=False):
    settings = {"DYNAMICS_MCP_URL": ""}
    if dashboard:
        settings["AI_AGENT_INTERNAL_DASHBOARD"] = "1"
    if traces:
        settings["AI_AGENT_INTERNAL_TRACES"] = "1"
    if token:
        settings["AI_AGENT_ADMIN_TOKEN"] = TOKEN
    if docs:
        settings["AI_AGENT_INTERNAL_DOCS"] = "1"
    return app_of(adapters(*script, settings=settings, packs=False))


def _view(client, view, name=None):
    path = f"/internal/dashboard/{view}"
    if name is not None:
        path += f"/{name}"
    return client.get(path, headers=HEADERS)


def _content(client, view, name=None):
    answer = _view(client, view, name)
    assert answer.status_code == 200, (view, answer.text[:300])
    body = answer.json()
    assert body["status"] == "success" and body["data"]["view"] == view
    return body["data"]["content"]


def _send(client, session_id, message, request_id=None, **fields):
    body = {
        "user_id": "user-1",
        "session_id": session_id,
        "message": message,
        **fields,
    }
    if request_id is not None:
        body["request_id"] = request_id
    return client.post("/session/message", json=body).json()


def _start(client):
    return client.post("/session/start", json=USER).json()["data"]["session_id"]


# ---- who may call them ----------------------------------------------------------------------------------------------------------------------------------------

ROUTES = (
    "/internal/dashboard/sessions",
    "/internal/dashboard/profiles",
    "/internal/dashboard/profiles/default",
    "/internal/dashboard/usage",
    "/internal/dashboard/prompts/preview?profile=default&step=triage_specialist",
)


@pytest.mark.parametrize("path", ROUTES)
def test_with_the_dashboard_switch_off_the_routes_do_not_exist_even_with_the_token(path):
    client = TestClient(_app(dashboard=False))
    assert client.get(path, headers=HEADERS).status_code == 404


@pytest.mark.parametrize("path", ROUTES)
def test_with_the_switch_on_but_no_admin_token_the_routes_do_not_exist(path):
    client = TestClient(_app(token=False))
    assert client.get(path, headers=HEADERS).status_code == 404


@pytest.mark.parametrize("path", ROUTES)
@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer nope"}, {"Authorization": f"Basic {TOKEN}"}],
)
def test_a_call_without_the_token_or_with_a_wrong_one_is_unauthorized(path, headers):
    answer = TestClient(_app()).get(path, headers=headers)
    assert answer.status_code == 401 and TOKEN not in answer.text


def test_the_routes_are_in_the_documentation_only_when_the_docs_and_the_dashboard_are_on():
    with_both = TestClient(_app(docs=True)).get("/openapi.json").json()["paths"]
    assert "/internal/dashboard/{view}" in with_both and "/internal/dashboard/prompts/preview" in with_both
    off = TestClient(_app(dashboard=False, docs=True)).get("/openapi.json").json()["paths"]
    assert not [path for path in off if path.startswith("/internal/dashboard")]


def test_an_unknown_view_or_entry_is_a_404_and_a_view_with_no_entries_by_name_too():
    client = TestClient(_app())
    assert _view(client, "cheese").status_code == 404
    assert _view(client, "profiles", "nobody").status_code == 404
    assert _view(client, "flows", "nobody").status_code == 404
    assert _view(client, "usage", "anything").status_code == 404
    missing = _view(client, "cheese").json()
    assert missing["status"] == "error" and "sessions" in missing["message"]


# ---- every view ---------------------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("view", VIEWS)
def test_every_view_answers_and_holds_no_secret_and_no_address(view):
    client = TestClient(_app())
    answer = _view(client, view)
    assert answer.status_code == 200
    text_of_the_view = answer.text
    assert TOKEN not in text_of_the_view and "ann@example.com" not in text_of_the_view
    assert '"url"' not in text_of_the_view and "https://" not in text_of_the_view.replace(
        "https://json-schema.org",
        "",
    )


def test_the_profiles_are_the_nine_of_the_repository_with_their_flow_hash_and_declaration():
    client = TestClient(_app())
    profiles = _content(client, "profiles")
    names = [profile["name"] for profile in profiles]
    assert names == sorted(names) and {
        "default",
        "identification",
        "chat",
        "special",
        "dynamics",
        "movement",
        "gesture",
    } <= set(names)
    default = [profile for profile in profiles if profile["name"] == "default"][0]
    assert default["enabled"] is True and default["flow"] == "special" and len(default["profile_hash"]) == 64 and default["needs_token"] is False
    assert default["declaration"]["name"] == "default" and "token_sha256" not in default["declaration"] and "token" not in default["declaration"]
    chat = _content(client, "profiles", "chat")
    assert chat["declaration"]["models"] and chat["flow"] == "conversation"
    for profile in profiles:
        if profile["enabled"] and profile["needs_token"]:
            declaration = profile["declaration"]
            assert hashlib.sha256(declaration["token"].encode("utf-8")).hexdigest() == declaration["token_sha256"]


def test_the_flows_say_which_step_wrote_what_each_step_reads():
    client = TestClient(_app())
    flows = _content(client, "flows")
    special = [flow for flow in flows if flow["name"] == "special"][0]
    assert special["steps"][0] == "triage_specialist" and special["steps"][-1] == "editor_in_chief"
    by_step = {entry["step"]: entry for entry in special["data_flow"]}
    triage_reads = by_step["triage_specialist"]["reads"]
    assert triage_reads and all(read["from"] == "input" for read in triage_reads)
    manager_reads = by_step["project_manager"]["reads"]
    assert any(read["from"] == "triage_specialist" for read in manager_reads)
    assert by_step["triage_specialist"]["writes"] and special["declaration"]["steps"]
    assert _content(client, "flows", "special")["name"] == "special"


def test_the_steps_say_their_kind_reads_writes_prompt_file_and_the_flows_that_use_them():
    client = TestClient(_app())
    steps = {step["name"]: step for step in _content(client, "steps")}
    kinds = {step["kind"] for step in steps.values()}
    assert {"llm", "code"} <= kinds and len(steps) == 16
    triage = steps["triage_specialist"]
    assert triage["kind"] == "llm" and triage["prompt_file"].startswith("prompts/") and triage["has_schema"] is True and "special" in triage["used_by_flows"]
    assert triage["writes"] and triage["reads"] is not None
    executor = [step for step in steps.values() if step["kind"] == "code"][0]
    assert executor["prompt_file"] is None and executor["has_schema"] is False
    assert _content(client, "steps", "triage_specialist")["name"] == "triage_specialist"


def test_the_models_are_listed_by_profile_and_step_with_the_level_the_choice_comes_from():
    client = TestClient(_app())
    models = _content(client, "models")
    chat = [profile for profile in models["profiles"] if profile["profile"] == "chat"][0]
    assert chat["flow"] == "conversation" and chat["steps"]
    for step in chat["steps"]:
        assert step["models"] and step["source"] and "error" not in step
    default = [profile for profile in models["profiles"] if profile["profile"] == "default"][0]
    assert any(step["source"].startswith("models") for step in default["steps"]) and all(len(step["models"]) >= 2 for step in default["steps"])
    assert "proven" in models["model_sets"] and models["retries"]["max_attempts"] == 3 and models["retries"]["retry_wait_seconds"] == 0.0
    assert isinstance(models["budget"], dict)
    for model_id, price in models["prices"].items():
        assert price["input_per_million"] >= 0 and price["output_per_million"] >= 0 and model_id


def test_the_prompts_are_shown_in_full_with_what_each_profile_does_to_them():
    client = TestClient(_app())
    prompts = _content(client, "prompts")
    assert len(prompts["generic"]) > 200 and len(prompts["capabilities"]) > 50
    by_step = {entry["step"]: entry for entry in prompts["steps"]}
    assert by_step["triage_specialist"]["file"].startswith("prompts/") and len(by_step["triage_specialist"]["text"]) > 200
    changes = [change for change in prompts["profile_changes"] if change["profile"] == "special" and change["step"] == "project_manager"]
    assert changes and changes[0]["append"]


def test_the_final_prompt_of_a_step_is_what_the_model_would_receive_and_has_no_user_data():
    client = TestClient(_app())
    preview = client.get(
        "/internal/dashboard/prompts/preview?profile=special&step=project_manager",
        headers=HEADERS,
    ).json()["data"]["content"]
    prompts = _content(client, "prompts")
    generic = prompts["generic"]
    manager_text = [entry for entry in prompts["steps"] if entry["step"] == "project_manager"][0]["text"]
    append = [change for change in prompts["profile_changes"] if change["profile"] == "special" and change["step"] == "project_manager"][0]["append"]
    assert preview["changed_by_profile"] is True and preview["prompt"].startswith(generic.strip()[:50]) and manager_text.strip()[:80] in preview["prompt"]
    assert append.strip()[:60] in preview["prompt"] and preview["prompt_file"].startswith("prompts/")
    plain = client.get(
        "/internal/dashboard/prompts/preview?profile=chat&step=draft_writer",
        headers=HEADERS,
    ).json()["data"]["content"]
    assert plain["prompt"] and plain["profile"] == "chat" and plain["step"] == "draft_writer"


def test_a_preview_of_a_profile_or_step_that_is_not_there_is_a_404_and_missing_names_are_a_422():
    client = TestClient(_app())
    assert client.get(
        "/internal/dashboard/prompts/preview?profile=nobody&step=triage_specialist",
        headers=HEADERS,
    ).status_code == 404
    assert client.get(
        "/internal/dashboard/prompts/preview?profile=default&step=nothing",
        headers=HEADERS,
    ).status_code == 404
    code_step = ""
    for step in _content(client, "steps"):
        if step["kind"] == "code":
            code_step = step["name"]
            break
    assert client.get(
        f"/internal/dashboard/prompts/preview?profile=default&step={code_step}",
        headers=HEADERS,
    ).status_code == 404
    assert client.get(
        "/internal/dashboard/prompts/preview?profile=default",
        headers=HEADERS,
    ).status_code == 422
    assert client.get("/internal/dashboard/prompts/preview", headers=HEADERS).status_code == 422


def test_the_schema_of_each_step_that_asks_for_a_structured_answer_is_shown():
    client = TestClient(_app())
    schemas = _content(client, "schemas")
    assert "triage_specialist" in schemas and isinstance(
        schemas["triage_specialist"],
        dict,
    ) and "error" not in schemas["triage_specialist"]
    assert all("error" not in schema for schema in schemas.values()) and len(schemas) >= 8
    assert json.dumps(schemas["triage_specialist"])


def test_the_mcp_view_has_the_servers_with_no_address_and_the_tools_each_profile_and_step_may_use():
    client = TestClient(_app())
    mcp = _content(client, "mcp")
    servers = {server["name"]: server for server in mcp["servers"]}
    dynamics = servers["dynamics_microservice"]
    assert dynamics["job_protocol"] == "dynamics_v1" and "customer_orders" in dynamics["allowed_tools"] and dynamics["host"] == ""
    assert set(dynamics) == {"name", "transport", "host", "allowed_tools", "job_protocol"}
    profiles = {profile["profile"]: profile for profile in mcp["profiles"]}
    assert profiles["default"]["servers"] == {} and "dynamics_microservice" in profiles["dynamics"]["servers"]
    assert "customer_orders" in profiles["dynamics"]["servers"]["dynamics_microservice"]
    manager = [step for step in profiles["dynamics"]["steps"] if step["step"] == "project_manager"][0]
    assert "dynamics_microservice" in manager["servers"]
    assert all(step["servers"] == {} for step in profiles["chat"]["steps"])


def test_the_configuration_view_says_the_version_the_settings_and_which_groups_are_on():
    client = TestClient(_app(traces=True))
    state = _content(client, "configuration")
    assert state["version"] == 1 and state["kept_versions"] == [1] and state["pinned"] == [] and state["loaded_at"].startswith("2026-11-18")
    assert state["fingerprint"] is not None and state["problems"] == 0 and state["disabled_profiles"] == [] and "default" in state["profiles_running"]
    assert state["settings"]["max_attempts"] == 3 and state["settings"]["history_turns"] == 6 and state["settings"]["parallel_actions"] == 1
    assert state["internal_groups"] == {
        "admin": False,
        "docs": False,
        "dashboard": True,
        "traces": True,
    }
    assert "AI_AGENT_ADMIN_TOKEN" not in json.dumps(state) and TOKEN not in json.dumps(state)


# ---- sessions and usage ----------------------------------------------------------------------------------------------------------------------------------------

def test_an_open_session_shows_its_user_name_messages_profile_and_tokens_and_never_the_email_or_the_words():
    client = TestClient(_app(*PLAIN))
    session_id = _start(client)
    before = _content(client, "sessions")
    assert [session["session_id"] for session in before] == [session_id] and before[0]["messages"] == 0 and before[0]["profiles"] == []
    assert _send(client, session_id, THE_WORDS_OF_THE_USER)["status"] == "success"
    answer = _view(client, "sessions")
    text_of_the_view = answer.text
    session = answer.json()["data"]["content"][0]
    assert session["user_name"] == "ann" and session["session_name"] == "a chat" and session["waiting_for_an_answer"] is False
    assert session["messages"] == 1 and session["failed_messages"] == 0 and session["profiles"] == ["default"]
    assert (
        session["prompt_tokens"],
        session["completion_tokens"],
        session["total_tokens"],
    ) == (
        50,
        25,
        75,
    ) and session["started_at"].startswith("2026-11-18")
    assert "ann@example.com" not in text_of_the_view and "Girona" not in text_of_the_view and "12345" not in text_of_the_view


def test_a_session_that_waits_for_an_answer_says_so_and_a_session_that_ended_is_gone():
    client = TestClient(_app(
        ok(**{**TRIAGE, **ASK}),
        text("Which customer do you mean?"),
    ))
    session_id = _start(client)
    other = _start(client)
    _send(client, session_id, "what are the orders?")
    sessions = {session["session_id"]: session for session in _content(client, "sessions")}
    assert sessions[session_id]["waiting_for_an_answer"] is True and sessions[session_id]["waiting_profile"] == "default"
    assert sessions[other]["waiting_for_an_answer"] is False and sessions[other]["waiting_profile"] is None
    client.post("/session/end", json={"user_id": "user-1", "session_id": other})
    assert [session["session_id"] for session in _content(client, "sessions")] == [session_id]
    pinned = _content(client, "configuration")["pinned"]
    assert pinned == [{"version": 1, "references": 1}]


def test_the_usage_totals_equal_the_sum_of_the_model_calls_the_trace_recorded():
    client = TestClient(_app(*PLAIN, *PLAIN, traces=True))
    app = client.app
    session_id = _start(client)
    _send(client, session_id, "one", "7d1f2a3b-0000-4000-8000-0000000000b1")
    _send(client, session_id, "two", "7d1f2a3b-0000-4000-8000-0000000000b2")
    usage = _content(client, "usage")
    traced_tokens = 0
    traced_calls = 0
    for trace_id in (
        "7d1f2a3b-0000-4000-8000-0000000000b1",
        "7d1f2a3b-0000-4000-8000-0000000000b2",
    ):
        for event in app.state.trace_reader.read_events(trace_id, 0).events:
            if event.event_type == "model_call_ended":
                traced_calls += 1
                traced_tokens += event.data["total_tokens"]
    assert usage["total"]["calls"] == traced_calls == 10 and usage["total"]["total_tokens"] == traced_tokens == 150
    assert usage["by_profile"]["default"]["calls"] == 10 and usage["by_flow"]["special"]["calls"] == 10
    assert usage["by_step"]["triage_specialist"]["calls"] == 2 and sum(model["calls"] for model in usage["by_model"].values()) == 10
    assert usage["total"]["prompt_tokens"] == 100 and usage["total"]["completion_tokens"] == 50


def test_a_message_that_fails_is_counted_as_failed_and_its_calls_too():
    client = TestClient(_app(
        RuntimeError("boom"),
        RuntimeError("boom"),
        RuntimeError("boom"),
    ))
    session_id = _start(client)
    assert _send(client, session_id, "hello")["status"] == "error"
    session = _content(client, "sessions")[0]
    assert session["messages"] == 1 and session["failed_messages"] == 1
    assert _content(client, "usage")["total"]["calls"] == 0


def test_the_public_routes_do_not_change_when_the_dashboard_routes_exist():
    client = TestClient(_app(*PLAIN))
    body = _send(
        client,
        _start(client),
        "hello",
    )
    assert body["status"] == "success" and set(body["data"]) >= {
        "response",
        "flow",
        "awaiting_user_input",
    }
    assert "dashboard" not in json.dumps(body).lower()
