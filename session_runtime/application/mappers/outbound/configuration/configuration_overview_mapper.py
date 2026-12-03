"""The state of the configuration of the engine as the runtime holds it for the dashboard."""
from engine.application.dtos.inbound.configuration.configuration_description_dto import ConfigurationDescriptionDTO
from session_runtime.application.dtos.outbound.configuration.configuration_overview_dto import ConfigurationOverviewDTO
from session_runtime.application.dtos.outbound.configuration.mcp_server_summary_dto import McpServerSummaryDTO


def overview_of(description: ConfigurationDescriptionDTO) -> ConfigurationOverviewDTO:
    """The same facts as the runtime's own plain data: the runtime does not hold a class of the engine's door."""
    servers = []
    for server in description.mcp_servers:
        servers.append(McpServerSummaryDTO(
            name=server.name,
            transport=server.transport,
            host=server.host,
            allowed_tools=server.allowed_tools,
            job_protocol=server.job_protocol,
        ))
    return ConfigurationOverviewDTO(
        version=description.version,
        loaded_at=description.loaded_at,
        fingerprint=description.fingerprint,
        kept_versions=description.kept_versions,
        pinned=description.pinned,
        disabled_profiles=description.disabled_reasons,
        problems=description.problems,
        mcp_servers=tuple(servers),
        mcp_errors=description.mcp_errors,
    )
