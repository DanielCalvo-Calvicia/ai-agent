"""The start: a profile with a problem is disabled and the others serve; `default` unusable stops the service; the report says files and counts, never text."""
import pytest

from composition_root.containers.engine import mcp_adapters
from composition_root.containers.engine.configuration_container import assemble_configuration
from composition_root.containers.session_runtime.known_names_container import known_names
from composition_root.dependencies.engine import mcp_dependencies
from composition_root.startup import startup_report
from composition_root.startup.startup_errors import StartupError
from composition_root.startup.startup_report import StartupReport
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from tests.support.assembly import ROOT
from tests.composition_root.helpers import WithoutDefault, adapters, app_of
from tests.engine.infrastructure.outbound.mcp.test_executor import Recorder
from tests.support.flat_resources import RESOURCES_VIEW


class BrokenProfile(FileConfigSource):
    """The real files, but the `chat` profile names a flow that does not exist."""

    def load_profiles(self):
        loaded = super().load_profiles()
        loaded.items["chat"] = {**loaded.items["chat"], "flow": "no_such_flow"}
        return loaded


def test_without_the_default_profile_the_service_does_not_start_and_says_why():
    out = adapters(
        packs=False,
        config_source=WithoutDefault(
            str(RESOURCES_VIEW),
            adapters().settings,
        ),
    )
    with pytest.raises(StartupError, match="'default' profile is not usable.*check_agent"):
        app_of(out)


def test_a_broken_default_stops_the_start_too():
    class BrokenDefault(FileConfigSource):
        def load_profiles(self):
            loaded = super().load_profiles()
            loaded.items["default"] = {**loaded.items["default"], "flow": "no_such_flow"}
            return loaded

    with pytest.raises(StartupError):
        app_of(adapters(
            packs=False,
            config_source=BrokenDefault(
                str(RESOURCES_VIEW),
                adapters().settings,
            ),
        ))


def test_another_profile_with_a_problem_is_disabled_and_the_service_serves_the_others(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(startup_report, "logger", log)
    out = adapters(config_source=BrokenProfile(
        str(RESOURCES_VIEW),
        adapters().settings,
    ))
    assembly = assemble_configuration(
        out.platform,
        known_names(),
    )
    assert "chat" in assembly.configuration.disabled() and assembly.default_usable()
    StartupReport(assembly).log()
    StartupReport(assembly).require_default()
    assert app_of(out) is not None
    assert (
        "error",
        "Profile disabled",
        {"profile": "chat"},
    ) in log.records or (
        "warning",
        "Profile disabled",
        {"profile": "chat"},
    ) in log.records


def test_the_log_says_the_file_and_a_count_and_never_the_text_of_a_problem(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(startup_report, "logger", log)
    assembly = assemble_configuration(
        adapters(config_source=BrokenProfile(
            str(RESOURCES_VIEW),
            adapters().settings,
        )).platform,
        known_names(),
    )
    StartupReport(assembly).log()
    problems = []
    loaded = []
    for _, message, fields in log.records:
        if message.startswith("Configuration problem"):
            problems.append(fields)
        if message == "Configuration loaded":
            loaded.append(fields)
    assert problems
    for problem_fields in problems:
        assert set(problem_fields) == {
            "file",
            "problems",
        }
        assert isinstance(
            problem_fields["problems"],
            int,
        )
    assert "no_such_flow" not in repr(log.records)
    assert loaded[0]["profiles_ready"] == len(assembly.configuration.profiles) and loaded[0]["problems"] > 0


def test_a_clean_configuration_logs_no_problem(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(startup_report, "logger", log)
    StartupReport(assemble_configuration(
        adapters().platform,
        known_names(),
    )).log()
    messages = []
    for _, message, _ in log.records:
        messages.append(message)
    assert messages == ["Configuration loaded"] and log.records[0][2]["problems"] == 0


def test_a_server_left_out_is_logged_by_name_and_reason_and_never_a_url(monkeypatch):
    log = Recorder()
    monkeypatch.setattr(mcp_dependencies, "logger", log)
    monkeypatch.delenv("DYNAMICS_MCP_URL", raising=False)
    out = adapters(packs=False, settings={"DYNAMICS_MCP_URL": ""})
    assembly = assemble_configuration(
        out.platform,
        known_names(),
    )
    from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
    mcp_adapters.McpAdapters.build(
        assembly.mcp_servers,
        ContextToolActivity(),
        out.settings,
        out.clock,
    )
    left_out = {}
    for _, message, fields in log.records:
        if message == "MCP server left out":
            left_out[fields["server_name"]] = fields["reason"]
    assert "dynamics_microservice" in left_out and "http" not in repr(left_out)
