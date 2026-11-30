from typing import Optional

from fastapi import FastAPI
from shared_logging import init_logging

from composition_root.config.project_paths import ProjectPaths
from composition_root.containers.client_connection.http_container import http_app
from composition_root.containers.client_connection.session_runtime_link_container import admin_port, session_runtime_port
from composition_root.containers.engine.capabilities_container import CapabilitiesContainer
from composition_root.containers.engine.configuration_container import assemble_configuration, config_watcher, configuration_service
from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.engine.session_runtime_link_container import session_runtime_link
from composition_root.containers.session_runtime.admin_container import configuration_admin
from composition_root.containers.session_runtime.client_link_container import client_link
from composition_root.containers.session_runtime.known_names_container import known_names
from composition_root.containers.session_runtime.services_container import session_service
from composition_root.startup.startup_report import StartupReport
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity

ADMIN_TOKEN_VARIABLE = "AI_AGENT_ADMIN_TOKEN"         # unset: the admin routes do not exist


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
    Every message runs ONE profile and its flow (`resources/flows/<name>.json`; the client chains the profiles). Routes: /session/*, /health, /available.

    `platform` and `capabilities` let a test give a fake for every port; the service gives none. A profile with a problem is disabled and logged and the others serve; the
    service does not start when `default` cannot run (`StartupError`).
    """
    paths = ProjectPaths(root)
    if init_logs:
        init_logging("ai-agent")
    platform = platform or PlatformContainer.real(paths.root)
    capabilities = capabilities or CapabilitiesContainer.real(platform.settings)

    names = known_names()
    assembly = assemble_configuration(
        platform,
        names,
    )
    configuration = configuration_service(
        platform,
        names,
        assembly,
    )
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
    service = session_service(
        platform,
        capabilities,
        assembly,
        activity,
        mcp,
        configuration,
    )
    token = (platform.settings.get(ADMIN_TOKEN_VARIABLE) or "").strip()
    admin_service = None
    if token:
        admin_service = configuration_admin(
            platform,
            names,
            configuration,
        )
    client_doors = client_link(
        service,
        admin_service,
    )
    admin = None
    if client_doors.admin is not None:
        admin = admin_port(client_doors.admin)
    app = http_app(
        session_runtime_port(client_doors.session),
        mcp.availability_check,
        admin,
        token,
    )
    app.state.configuration_service = configuration
    app.state.session_runtime_link = link
    watcher = config_watcher(platform, configuration)
    if watcher is not None:
        app.add_event_handler("startup", watcher.start)
        app.add_event_handler("shutdown", watcher.stop)
    return app
