from typing import Optional

from fastapi import FastAPI
from shared_logging import init_logging

from engine.application.services.tools.context_tool_activity import ContextToolActivity
from composition_root.application_services import ApplicationServices
from composition_root.inbound_adapters import InboundAdapters
from composition_root.mcp_adapters import McpAdapters
from composition_root.outbound_adapters import OutboundAdapters
from composition_root.paths import ProjectPaths
from composition_root.startup_report import StartupReport


def create_app(root: str = "", outbound: Optional[OutboundAdapters] = None, init_logs: bool = True) -> FastAPI:
    """
    Wires all layers and returns the configured FastAPI application.

    Dependency graph:
        files and settings (outbound) -> assembly of the configuration -> MCP adapter + LLM adapter (outbound) -> SessionService (application) -> routes (inbound)
    Every message runs ONE profile and its flow (`flows/<name>.json`; the client chains the profiles). Routes: /session/*, /health, /available.

    `outbound` lets a test give a fake for every port; the service gives none. A profile with a problem is disabled and logged and the others serve; the service does
    not start when `default` cannot run (`StartupError`).
    """
    paths = ProjectPaths(root)
    if init_logs:
        init_logging("ai-agent")
    outbound = outbound or OutboundAdapters.real(paths.root)

    assembly = ApplicationServices.assemble(outbound)
    report = StartupReport(assembly)
    report.log()
    report.require_default()

    activity = ContextToolActivity()
    mcp = McpAdapters.build(assembly.mcp_servers, activity, outbound.settings, outbound.clock)
    service = ApplicationServices.session_service(outbound, assembly, activity, mcp)
    return InboundAdapters.attach(service, mcp.availability_check)
