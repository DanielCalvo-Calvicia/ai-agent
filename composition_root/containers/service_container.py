import os
from typing import Optional

from fastapi import FastAPI
from shared_logging import init_logging

from composition_root.config.project_paths import ProjectPaths
from composition_root.containers.client_connection.http_container import http_app
from composition_root.containers.client_connection.session_runtime_link_container import admin_port, dashboard_read_port, session_runtime_port, trace_read_port
from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.configuration_container import assemble_configuration, config_watcher, configuration_service, pack_assembler
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.engine.session_runtime_link_container import session_runtime_link
from composition_root.containers.session_runtime.admin_container import configuration_admin
from composition_root.containers.session_runtime.client_link_container import client_link
from composition_root.containers.session_runtime.known_names_container import known_names
from composition_root.containers.session_runtime.dashboard_container import dashboard_container
from composition_root.containers.session_runtime.services_container import session_service
from composition_root.containers.session_runtime.trace_container import trace_container
from composition_root.startup.internal_switches import InternalSwitches
from composition_root.startup.pack_startup_report import PackStartupReport
from composition_root.startup.startup_report import StartupReport
from engine.application.services.settings.agent_settings import AgentSettings
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity

ADMIN_TOKEN_VARIABLE = "AI_AGENT_ADMIN_TOKEN"         # the bearer token of every internal route; unset: no internal group that holds data is enabled (T-13.2)


def create_app(
    root: str = "",
    platform: Optional[PlatformContainer] = None,
    capabilities: Optional[CapabilitiesContainer] = None,
    init_logs: bool = True,
) -> FastAPI:
    """
    Wires the three modules and returns the configured FastAPI application.

    Dependency graph:
        platform and capabilities (engine) -> assembly of the configuration -> MCP adapter (engine) -> SessionService (session_runtime) -> routes (client_connection)
    Every message runs ONE profile and its flow (`resources/flows/<name>.json`; the client chains the profiles). Routes: /session/*, /health, /available; the internal routes (/admin, /docs, later /internal/*) only with their own `AI_AGENT_INTERNAL_*` switch (ADR-023).

    `platform` and `capabilities` let a test give a fake for every port; the service gives none. A profile with a problem is disabled and logged and the others serve; the
    service does not start when `default` cannot run (`StartupError`).
    """
    paths = ProjectPaths(root)
    if init_logs:
        init_logging("ai-agent")
    platform = platform or PlatformContainer.real(paths.root)
    capabilities = capabilities or CapabilitiesContainer.real(platform.settings)

    agent_settings = AgentSettings(platform.settings)
    token = (platform.settings.get(ADMIN_TOKEN_VARIABLE) or "").strip()
    switches = InternalSwitches.from_settings(agent_settings, token)
    switches.refuse_in_production(agent_settings.environment())
    switches.log()

    names = known_names()
    packed = PackStartupReport(
        pack_assembler(
            platform,
            names,
        ),
    ).check()
    if packed is None:
        assembly = assemble_configuration(
            platform,
            names,
        )
    else:
        assembly = packed.merged_assembly()
    configuration = configuration_service(
        platform,
        names,
        assembly,
        packed,
    )
    if packed is None:
        report = StartupReport(
            assembly,
            configuration.version(),
        )
        report.log()
        report.require_default()

    activity = ContextToolActivity()
    mcp = capabilities.mcp(assembly.mcp_servers, activity, platform)
    link = session_runtime_link(
        platform,
        capabilities,
        mcp,
        configuration,
    )
    traces = trace_container(
        platform,
        switches,
        token,
        os.environ,
    )
    trace_port = None
    trace_reader = None
    if traces is not None:
        trace_port = traces.trace
        trace_reader = traces.reader
    registry = SessionRegistry()
    dashboard = dashboard_container(
        platform,
        switches,
        configuration,
        registry,
    )
    activity_port = None
    dashboard_reader = None
    if dashboard is not None:
        activity_port = dashboard.activity
        dashboard_reader = dashboard.reader
    service = session_service(
        platform,
        capabilities,
        assembly,
        activity,
        mcp,
        configuration,
        trace_port,
        registry,
        activity_port,
    )
    admin_service = None
    if switches.admin:
        admin_service = configuration_admin(
            platform,
            names,
            configuration,
        )
    client_doors = client_link(
        service,
        admin_service,
        trace_reader,
        dashboard_reader,
    )
    admin = None
    if client_doors.admin is not None:
        admin = admin_port(client_doors.admin)
    trace_port_of_client = None
    if client_doors.trace is not None:
        trace_port_of_client = trace_read_port(client_doors.trace)
    dashboard_port_of_client = None
    if client_doors.dashboard is not None:
        dashboard_port_of_client = dashboard_read_port(client_doors.dashboard)
    app = http_app(
        session_runtime_port(client_doors.session),
        mcp.availability_check,
        admin,
        token,
        switches.docs,
        trace_port_of_client,
        dashboard_port_of_client,
    )
    app.state.configuration_service = configuration
    app.state.session_runtime_link = link
    app.state.trace_reader = trace_reader
    app.state.trace_port = trace_port
    app.state.dashboard_activity = activity_port
    watcher = config_watcher(
        platform,
        configuration,
        packed is not None,
    )
    if watcher is not None:
        app.add_event_handler("startup", watcher.start)
        app.add_event_handler("shutdown", watcher.stop)
    if capabilities.usage_reporter is not None:
        app.router.add_event_handler("shutdown", capabilities.usage_reporter.close)
    return app
