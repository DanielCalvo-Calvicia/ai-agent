from dataclasses import dataclass, field
from typing import Dict, List, Mapping

from engine.domain.operations.assembly.profile_hash_book import ProfileHashBook
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.mcp.mcp import McpServer
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride

DEFAULT_PROFILE = "default"       # what a request with no profile gets: it needs no token


# Used by: `assemble_configuration()`, `configuration_service()`, `profile_runner()`, `session_service()`, `new_catalog()`, `new_fixed_configuration_service()`,
# `StartupReport`, `AgentAssembler`, `CandidateAssembly`, `DefinitionsService` and 6 more; the tests also use it.
# Path: composition_root/containers/engine/configuration_container.py, composition_root/containers/session_runtime/services_container.py,
# composition_root/dependencies/engine/catalog_dependencies.py, composition_root/startup/startup_report.py, engine/application/assembly/agent_assembler.py,
# engine/application/catalog/candidate_assembly.py, engine/application/catalog/definitions_service.py,
# engine/domain/base_objects/agent_configuration/value_objects/configuration_snapshot.py and 4 more files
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
