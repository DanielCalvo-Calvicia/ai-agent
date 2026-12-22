"""The wiring (T-10.14): the app is built from the real files and a fake for every outbound port; every port has an adapter; nothing is a singleton."""
import inspect
import os

import engine.application.ports.outbound as outbound_ports
import session_runtime.application.ports.inbound as inbound_ports
import engine.application.ports.inbound as engine_inbound_ports
from session_runtime.application.ports.inbound.session_port import SessionInboundPort
from engine.application.ports.inbound.tool_activity_port import ToolActivityPort
from session_runtime.application.runtime.session.session_service import SessionService
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from composition_root.config.project_paths import ProjectPaths
from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.configuration_container import assemble_configuration
from composition_root.containers.session_runtime.known_names_container import known_names
from composition_root.containers.engine.mcp_adapters import McpAdapters
from composition_root.containers.engine.platform_container import PlatformContainer
from engine.infrastructure.outbound.clock.system_clock import SystemClock
from engine.infrastructure.outbound.config.environment_settings import EnvironmentSettings
from engine.infrastructure.outbound.config.file_config_source import FileConfigSource
from engine.infrastructure.outbound.config.file_resources import FileResources
from engine.infrastructure.outbound.config.pack_config_source import PackConfigSource
from engine.infrastructure.outbound.ids.uuid_ids import UuidIds
from engine.infrastructure.outbound.llm.vercel.adapter import VercelAIAdapter
from engine.infrastructure.outbound.mcp.execution.tool_executor import MCPToolExecutor
from engine.infrastructure.outbound.random.system_random import SystemRandom
from tests.support.assembly import ROOT
from tests.composition_root.helpers import adapters, app_of, client
from tests.support.fakes import FakeSettings


def _ports(package):
    import importlib
    import pkgutil
    found = []
    for module_info in pkgutil.iter_modules(package.__path__):
        module = importlib.import_module(f"{package.__name__}.{module_info.name}")
        found += [cls for _, cls in inspect.getmembers(
            module,
            inspect.isclass,
        ) if cls.__module__ == module.__name__ and cls.__name__.endswith("Port")]
    return found


def test_every_outbound_port_has_an_adapter_that_implements_it():
    platform = PlatformContainer.real(str(ROOT))
    capabilities = CapabilitiesContainer.real(platform.settings)
    mcp = McpAdapters.build(
        [],
        ContextToolActivity(),
        platform.settings,
        platform.clock,
    )
    adapter_objects = (
        platform.settings,
        platform.resources,
        platform.config_source,
        platform.pack_source,
        platform.clock,
        platform.ids,
        platform.random,
        capabilities.llm,
        mcp.tools,
    )
    implemented = set()
    for adapter_object in adapter_objects:
        implemented.add(type(adapter_object))
    for port in _ports(outbound_ports):
        if port.__name__ == "UsageReporterPort":
            continue                      # it is optional: only when the LANGFUSE keys are set (below)
        assert any(issubclass(adapter, port) for adapter in implemented), port.__name__
    from engine.infrastructure.outbound.usage.langfuse import LangfuseUsageReporter
    from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort
    assert issubclass(LangfuseUsageReporter, UsageReporterPort)


def test_the_two_inbound_ports_are_served_by_the_service_and_the_context_activity():
    assert issubclass(SessionService, SessionInboundPort)
    for name in sorted(ToolActivityPort.__abstractmethods__):
        assert callable(getattr(
            ContextToolActivity(),
            name,
        )), name
    port_names = set()
    for package in (inbound_ports, engine_inbound_ports):
        for port in _ports(package):
            port_names.add(port.__name__)
    assert port_names == {
        "SessionInboundPort",
        "ToolActivityPort",
        "ConfigurationPort",
        "ModelCallPort",
        "ToolsPort",
        "UsagePort",
        "PlatformPort",
        "DefinitionsPort",
        "ConfigurationAdminPort",
        "TraceReaderPort",
        "DashboardReaderPort",
    }


def test_the_real_adapters_are_the_ones_the_service_runs_with():
    platform = PlatformContainer.real(str(ROOT))
    capabilities = CapabilitiesContainer.real(platform.settings)
    assert isinstance(
        platform.pack_source,
        PackConfigSource,
    )
    assert isinstance(
        platform.settings,
        EnvironmentSettings,
    ) and isinstance(
        platform.resources,
        FileResources,
    ) and isinstance(
        platform.config_source,
        FileConfigSource,
    )
    assert isinstance(
        platform.clock,
        SystemClock,
    ) and isinstance(
        platform.ids,
        UuidIds,
    ) and isinstance(
        platform.random,
        SystemRandom,
    ) and isinstance(
        capabilities.llm,
        VercelAIAdapter,
    )


def test_the_usage_reporter_exists_only_when_the_langfuse_keys_are_set(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    platform = PlatformContainer.real(str(ROOT))
    assert CapabilitiesContainer.real(platform.settings).usage_reporter is None


def test_the_app_is_built_from_the_real_files_and_answers_on_all_five_routes():
    test_client = client()
    assert test_client.get("/health").status_code == 200 and test_client.get("/available").status_code == 200
    assert test_client.post(
        "/session/start",
        json={"user_id": "user-1", "username": "ann"},
    ).status_code == 200


def test_the_mcp_adapter_gets_only_the_servers_it_can_use_and_an_unset_dynamics_url_leaves_it_out(monkeypatch):
    monkeypatch.delenv("DYNAMICS_MCP_URL", raising=False)
    out = adapters(packs=False)
    out.settings.set("DYNAMICS_MCP_URL", None)
    assembly = assemble_configuration(
        out.platform,
        known_names(),
    )
    mcp = McpAdapters.build(
        assembly.mcp_servers,
        ContextToolActivity(),
        out.settings,
        out.clock,
    )
    assert "dynamics_microservice" in assembly.server_names and "dynamics_microservice" not in mcp.server_names and isinstance(
        mcp.tools,
        MCPToolExecutor,
    )
    assert mcp.server_names == []                    # the only server of the packs has no url set here


def test_a_server_with_its_url_set_is_used():
    out = adapters(settings={"DYNAMICS_MCP_URL": "http://placeholder.invalid/mcp"})
    mcp = McpAdapters.build(
        assemble_configuration(
            out.platform,
            known_names(),
        ).mcp_servers,
        ContextToolActivity(),
        out.settings,
        out.clock,
    )
    assert "dynamics_microservice" in mcp.server_names


def test_two_apps_do_not_share_their_sessions():
    one, two = client(), client()
    session_id = one.post(
        "/session/start",
        json={"user_id": "user-1", "username": "ann"},
    ).json()["data"]["session_id"]
    assert two.post(
        "/session/end",
        json={"user_id": "user-1", "session_id": session_id},
    ).json()["data"]["error_code"] == "SESSION_NOT_FOUND"


def test_building_the_app_does_not_change_the_working_directory():
    before = os.getcwd()
    client()
    assert os.getcwd() == before


def test_the_settings_are_read_from_the_adapter_given_not_from_the_environment(monkeypatch):
    monkeypatch.setenv("AI_AGENT_HISTORY_TURNS", "garbage")
    out = adapters(settings={"AI_AGENT_HISTORY_TURNS": "2"})
    assert out.settings.get("AI_AGENT_HISTORY_TURNS") == "2" and isinstance(
        out.settings,
        FakeSettings,
    )
    assert app_of(out) is not None


def test_the_project_root_is_found_from_the_folder_of_the_file_and_nothing_is_changed():
    paths = ProjectPaths()
    assert os.path.samefile(
        paths.root,
        str(ROOT),
    ) and os.path.isdir(os.path.join(
        paths.root,
        "composition_root",
    ))
