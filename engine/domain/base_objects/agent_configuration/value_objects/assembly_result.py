from dataclasses import dataclass, field
from typing import Dict, List, Mapping

from engine.domain.operations.assembly.profile_hash_book import ProfileHashBook
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.mcp.mcp import McpServer
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride

DEFAULT_PROFILE = "default"       # what a request with no profile gets: it needs no token


# Used by: `AgentAssembler`, `ApplicationServices`, `StartupReport`, `CheckAgent`, `ProfileRuns`, `confirm()`, `ProfileTables`; the tests also use it.
# Path: application/engine/assembly/agent_assembler.py, composition_root/application_services.py, composition_root/startup_report.py, scripts/check_agent.py,
# scripts/run_profile.py, scripts/tables/profile_tables.py
# Used for: What assembling the agent gives: the configuration (with the report of what was wrong), the hash of each profile, what each profile does to the
# prompts, the MCP servers that could be used and why the others were left out.
@dataclass(frozen=True)
class AssemblyResult:
    """What assembling the agent gives: the configuration (with the report of what was wrong), the hash of each profile, what each profile does to the prompts, the MCP servers
    that could be used and why the others were left out."""
    configuration: AgentConfiguration
    hashes: ProfileHashBook
    prompt_overrides: Mapping[str, Mapping[str, PromptOverride]] = field(default_factory=dict)
    mcp_servers: List[McpServer] = field(default_factory=list)
    mcp_errors: Dict[str, str] = field(default_factory=dict)

    @property
    def server_names(self) -> List[str]:
        return [server.name.value for server in self.mcp_servers]

    def default_usable(self) -> bool:
        """Whether the `default` profile can run: a request with no profile gets it, so the service does not start without it (Q13-2 C)."""
        return DEFAULT_PROFILE in self.configuration.profiles
