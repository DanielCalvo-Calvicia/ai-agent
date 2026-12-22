from typing import Dict, List, Tuple

from engine.application.assembly.agent_assembler import AgentAssembler
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.application.services.files.prompt_reader import PromptReader
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames
from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly
from engine.domain.base_objects.mcp.mcp import McpServer
from engine.domain.base_objects.pack.pack import Pack
from engine.domain.base_objects.pack.value_objects.pack_name import DEFAULT_PACK


# Used by: `pack_assembler()`, `new_configuration_service()`, `PackStartupReport`, `ConfigurationReloader`, `CheckAgent`, `load_pack_tables()`, `main_packs()`;
# the tests also use it.
# Path: composition_root/containers/engine/configuration_container.py, composition_root/dependencies/engine/catalog_dependencies.py,
# composition_root/startup/pack_startup_report.py, engine/application/catalog/configuration_reloader.py, scripts/check_agent.py, scripts/model_tables.py,
# scripts/run_profile.py
# Used for: Assembles every pack on its own (ADR-025), with the same checks as the assembly of the whole agent: its files are read through its own source and
# its schema files through its own folder, so a name inside a pack is looked for ...
class PackAssembler:
    """Assembles every pack on its own (ADR-025), with the same checks as the assembly of the whole agent: its files are read through its own source and its schema files
    through its own folder, so a name inside a pack is looked for inside that pack only.

    A pack is broken, and the whole result unusable, when anything is wrong with it: a folder that is not a pack, a `pack.json` that cannot be used, a variable it needs
    that is not set (the names only, never a value), a file with a problem (a profile that would be disabled in the old layout stops the service here), or an MCP server
    file with a problem. The missing pack `default` is a problem too. Nothing here stops anything: the caller (the start-up, the reload) decides what a problem means; this
    only says where it is."""

    _packs: PackSourcePort
    _known_names: KnownNames
    _settings: SettingsPort

    def __init__(self, packs: PackSourcePort, known_names: KnownNames, settings: SettingsPort) -> None:
        self._packs = packs
        self._known_names = known_names
        self._settings = settings

    def in_use(self) -> bool:
        """Whether there is a packs folder (while `resources/` still holds the agent, none means the old layout and nothing here applies)."""
        return self._packs.exists()

    def assemble(self) -> PackedAssembly:
        listing = self._packs.list_packs()
        problems: Dict[str, str] = dict(listing.errors)
        assemblies = {}
        for pack_name in sorted(listing.packs):
            pack = listing.packs[pack_name]
            for variable_name in self._missing_variables(pack):
                problems[f"packs/{pack_name}/env/{variable_name}"] = (
                    f"{pack_name!r} needs the environment variable {variable_name}, which is not set (see `requires_env` of its pack.json)"
                )
            try:
                assembly = self._assemble_one(pack_name)
            except Exception as error:
                problems[f"packs/{pack_name}"] = f"{pack_name!r} could not be assembled ({type(error).__name__})"
                continue
            assemblies[pack_name] = assembly
            for key, messages in assembly.configuration.report.problems.items():
                problems[f"packs/{pack_name}/{key.value}"] = "; ".join(messages)
            for server_name, message in assembly.mcp_errors.items():
                problems[f"packs/{pack_name}/mcps/{server_name}"] = message
        problems.update(self._server_conflicts(assemblies))
        packed = PackedAssembly(
            assemblies=assemblies,
            declarations=listing.packs,
            problems=problems,
        )
        if DEFAULT_PACK in assemblies and not packed.default_usable() and f"packs/{DEFAULT_PACK}" not in problems:
            problems[f"packs/{DEFAULT_PACK}"] = f"the pack {DEFAULT_PACK!r} has no profile that can run"
            return PackedAssembly(
                assemblies=assemblies,
                declarations=listing.packs,
                problems=problems,
            )
        return packed

    def fingerprint(self) -> str:
        """The fingerprint of every pack, to know whether anything changed (the one of the pack source)."""
        return self._packs.fingerprint()

    def _server_conflicts(self, assemblies: Dict[str, AssemblyResult]) -> Dict[str, str]:
        """The MCP server file of two packs that have the same server name and differ: the tool adapter is one for the whole service, so a name stands for one server. Keyed
        `packs/<pack>/mcps/<name>` for the second pack."""
        first_seen: Dict[str, Tuple[str, McpServer]] = {}
        conflicts: Dict[str, str] = {}
        for pack_name in sorted(assemblies):
            for server in assemblies[pack_name].mcp_servers:
                server_name = server.name.value
                if server_name not in first_seen:
                    first_seen[server_name] = (pack_name, server)
                    continue
                first_pack, first_server = first_seen[server_name]
                if first_server != server:
                    conflicts[f"packs/{pack_name}/mcps/{server_name}"] = (
                        f"the MCP server {server_name!r} is set differently in the packs {first_pack!r} and {pack_name!r}"
                    )
        return conflicts

    def _assemble_one(self, pack_name: str) -> AssemblyResult:
        source = self._packs.source_of(pack_name)
        return AgentAssembler(
            ConfigLoader(source),
            PromptReader(source),
            FileExistenceCheck(self._packs.resources_of(pack_name)),
            self._known_names,
        ).assemble()

    def _missing_variables(self, pack: Pack) -> List[str]:
        missing: List[str] = []
        for variable_name in pack.requires_env.values:
            if not (self._settings.get(variable_name) or "").strip():
                missing.append(variable_name)
        return missing
