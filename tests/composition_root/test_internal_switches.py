"""T-13.2 (ADR-023): every internal route is off unless its own variable is `1` (and, for a group that holds data, the admin token is set); production refuses a switch that is on;
no deployment file sets one."""
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from composition_root.startup.internal_switches import InternalSwitches
from composition_root.startup.startup_errors import StartupError
from engine.application.services.settings.agent_settings import AgentSettings
from tests.composition_root.helpers import adapters, app_of
from tests.support.assembly import ROOT
from tests.support.fakes import FakeSettings

ADMIN = "AI_AGENT_INTERNAL_ADMIN"
DOCS = "AI_AGENT_INTERNAL_DOCS"
DASHBOARD = "AI_AGENT_INTERNAL_DASHBOARD"
TRACES = "AI_AGENT_INTERNAL_TRACES"
ALL_SWITCHES = (ADMIN, DOCS, DASHBOARD, TRACES)
TOKEN = "an-admin-token-for-the-tests"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}


def _client(settings):
    return TestClient(app_of(adapters(settings=settings)))


def _switches(values, token=""):
    return InternalSwitches.from_settings(
        AgentSettings(FakeSettings(values)),
        token,
    )


# ---- with every switch unset the service is as before, minus the internal routes --------------------------------------------------------------------

def test_with_every_switch_unset_the_documentation_and_admin_routes_do_not_exist():
    client = _client({"AI_AGENT_ADMIN_TOKEN": TOKEN})                    # a token alone enables nothing
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404, path
    assert client.get("/admin/definitions/default/profile", headers=HEADERS).status_code == 404
    assert client.post("/admin/reload", headers=HEADERS).status_code == 404
    assert client.get("/health").status_code == 200


def test_with_every_switch_unset_nothing_is_requested_and_nothing_is_said():
    switches = _switches({}, token=TOKEN)
    assert (
        switches.admin,
        switches.docs,
        switches.dashboard,
        switches.traces,
    ) == (
        False,
        False,
        False,
        False,
    )
    assert switches.requested == () and switches.without_token == () and switches.warnings() == []


def test_the_public_routes_work_with_every_switch_unset():
    client = _client({})
    started = client.post(
        "/session/start",
        json={"user_id": "user-1", "username": "ann"},
    )
    assert started.status_code == 200 and started.json()["status"] == "success"
    assert client.get("/available").status_code == 200


# ---- each switch turns on only its own group ----------------------------------------------------------------------------------------------------------

def test_the_docs_switch_alone_gives_the_documentation_and_no_admin_route():
    client = _client({DOCS: "1"})
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert "/session/message" in paths and not [path for path in paths if path.startswith("/admin")]


def test_the_admin_switch_with_a_token_gives_the_admin_routes_and_not_the_documentation():
    client = _client({
        ADMIN: "1",
        "AI_AGENT_ADMIN_TOKEN": TOKEN,
    })
    assert client.get("/admin/definitions/default/profile").status_code == 401                       # exists, and needs the bearer token
    assert client.get("/admin/definitions/default/profile", headers=HEADERS).status_code == 200
    assert client.get("/docs").status_code == 404 and client.get("/openapi.json").status_code == 404


def test_the_admin_switch_without_a_token_gives_nothing():
    client = _client({ADMIN: "1"})
    assert client.get("/admin/definitions/default/profile", headers=HEADERS).status_code == 404
    assert client.get("/admin/definitions/default/profile").status_code == 404


@pytest.mark.parametrize("switch_value", ["", "0", "true", "yes", "on", " 2 ", "enabled"])
def test_only_the_value_one_turns_a_switch_on(switch_value):
    switches = _switches(
        {variable: switch_value for variable in ALL_SWITCHES},
        token=TOKEN,
    )
    assert (
        switches.admin,
        switches.docs,
        switches.dashboard,
        switches.traces,
    ) == (
        False,
        False,
        False,
        False,
    )


def test_a_value_of_one_with_spaces_turns_a_switch_on():
    assert _switches({ADMIN: " 1 "}, token=TOKEN).admin is True


@pytest.mark.parametrize(
    "variable, group",
    [
        (ADMIN, "admin"),
        (DASHBOARD, "dashboard"),
        (TRACES, "traces"),
    ],
)
def test_a_group_that_holds_data_needs_its_own_switch_and_the_token(variable, group):
    with_both = _switches({variable: "1"}, token=TOKEN)
    assert getattr(with_both, group) is True
    others = [name for name in ("admin", "dashboard", "traces") if name != group]
    assert [getattr(with_both, name) for name in others] == [False, False]
    without_token = _switches({variable: "1"}, token="  ")
    assert getattr(without_token, group) is False and without_token.without_token == (variable,)
    assert _switches({}, token=TOKEN).requested == ()


def test_the_docs_group_needs_no_token_because_a_browser_cannot_send_one():
    switches = _switches({DOCS: "1"})
    assert switches.docs is True and switches.without_token == ()


# ---- what the start says: names only -----------------------------------------------------------------------------------------------------------------

def test_the_warnings_name_the_switches_that_are_on_and_those_ignored_and_never_a_value():
    switches = _switches(
        {
            ADMIN: "1",
            DOCS: "1",
            TRACES: "1",
        },
        token="",
    )
    lines = dict(switches.warnings())
    assert lines["Internal routes are switched on"] == (ADMIN, DOCS, TRACES)
    assert lines["Internal route switch ignored: AI_AGENT_ADMIN_TOKEN is not set"] == (
        ADMIN,
        TRACES,
    )
    secret = _switches({ADMIN: "1"}, token=TOKEN)
    assert TOKEN not in repr(secret.warnings()) and TOKEN not in repr(vars(secret))


def test_the_start_logs_one_line_that_names_the_switches(monkeypatch):
    from composition_root.startup import internal_switches
    from tests.engine.infrastructure.outbound.mcp.test_executor import Recorder

    log = Recorder()
    monkeypatch.setattr(internal_switches, "logger", log)
    _switches({DOCS: "1"}).log()
    assert log.records == [("warning", "Internal routes are switched on", {"switches": DOCS})]
    log.records.clear()
    _switches({}).log()
    assert log.records == []


# ---- production -------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("variable", ALL_SWITCHES)
def test_production_refuses_to_start_with_a_switch_on(variable):
    with pytest.raises(StartupError, match=variable) as refusal:
        app_of(adapters(settings={
            "APP_ENV": "production",
            variable: "1",
            "AI_AGENT_ADMIN_TOKEN": TOKEN,
        }))
    assert TOKEN not in str(refusal.value)


def test_production_with_no_switch_starts_as_before():
    client = _client({"APP_ENV": "production"})
    assert client.get("/health").status_code == 200 and client.get("/docs").status_code == 404


def test_production_is_read_in_any_case_and_a_switch_ignored_for_lack_of_a_token_still_refuses():
    with pytest.raises(StartupError, match=TRACES):
        app_of(adapters(settings={
            "APP_ENV": " Production ",
            TRACES: "1",
        }))


def test_development_starts_with_the_switches_on():
    client = _client({
        "APP_ENV": "development",
        DOCS: "1",
    })
    assert client.get("/docs").status_code == 200


# ---- the trace bounds and the environment ------------------------------------------------------------------------------------------------------------

def test_the_trace_bounds_and_the_environment_are_read_with_their_defaults():
    settings = AgentSettings(FakeSettings({}))
    assert (
        settings.trace_max_messages(),
        settings.trace_max_bytes(),
        settings.environment(),
    ) == (
        50,
        2_000_000,
        "",
    )
    given = AgentSettings(FakeSettings({
        "AI_AGENT_TRACE_MAX_MESSAGES": "7",
        "AI_AGENT_TRACE_MAX_BYTES": "1000",
        "APP_ENV": "Development",
    }))
    assert (
        given.trace_max_messages(),
        given.trace_max_bytes(),
        given.environment(),
    ) == (
        7,
        1000,
        "development",
    )


@pytest.mark.parametrize("bound_text", ["", "abc", "0", "-5", "1.5"])
def test_a_trace_bound_that_is_not_a_positive_whole_number_is_the_default(bound_text):
    settings = AgentSettings(FakeSettings({
        "AI_AGENT_TRACE_MAX_MESSAGES": bound_text,
        "AI_AGENT_TRACE_MAX_BYTES": bound_text,
    }))
    assert (settings.trace_max_messages(), settings.trace_max_bytes()) == (50, 2_000_000)


# ---- no deployment file sets a switch ----------------------------------------------------------------------------------------------------------------

def _deployment_files():
    files = [
        ROOT / ".env.github",
        ROOT / "Dockerfile",
        ROOT / ".github" / "workflows" / "~step-6-deploy.yml",
    ]
    files.extend(sorted((ROOT / "k8s").glob("*.yaml")))
    return files


def test_no_deployment_file_names_a_switch_outside_a_comment():
    pattern = re.compile("AI_AGENT_INTERNAL_|AI_AGENT_TRACE_")
    offending = []
    for path in _deployment_files():
        assert path.is_file(), path
        for number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(),
            start=1,
        ):
            is_comment = line.strip().startswith("#")
            if pattern.search(line) and not is_comment:
                offending.append(f"{path.name}:{number}")
    assert offending == []


def test_the_example_file_documents_every_switch_off_by_default():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    for variable in ALL_SWITCHES:
        match = re.search(rf"^#?\s*{variable}=(\S*)", text, re.MULTILINE)
        assert match is not None, variable
        assert match.group(1) in ("", "0"), variable


def test_the_deploy_workflow_does_not_pass_the_internal_variables():
    workflow = pathlib.Path(ROOT / ".github" / "workflows" / "~step-6-deploy.yml").read_text(encoding="utf-8")
    code_lines = [line for line in workflow.splitlines() if not line.strip().startswith("#")]
    assert not [line for line in code_lines if "AI_AGENT_INTERNAL" in line]
