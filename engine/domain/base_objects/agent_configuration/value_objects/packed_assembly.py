from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Tuple

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.mcp.mcp import McpServer
from engine.domain.base_objects.pack.pack import Pack
from engine.domain.base_objects.pack.value_objects.pack_name import DEFAULT_PACK
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName


# Used by: `configuration_service()`, `new_catalog()`, `PackStartupReport`, `PackAssembler`, `ConfigurationReloader`, `ConfigurationSnapshot`, `_flat_of()`,
# `packed_change_between()`, `PackTables`.
# Path: composition_root/containers/engine/configuration_container.py, composition_root/dependencies/engine/catalog_dependencies.py,
# composition_root/startup/pack_startup_report.py, engine/application/assembly/pack_assembler.py, engine/application/catalog/configuration_reloader.py,
# engine/domain/base_objects/agent_configuration/value_objects/configuration_snapshot.py, engine/domain/operations/assembly/configuration_changes.py,
# scripts/tables/pack_tables.py
# Used for: What assembling the packs gives (ADR-025): the assembly of each pack on its own, with the names local to it, the declaration of each pack, and every
# problem found.
@dataclass(frozen=True)
class PackedAssembly:
    """What assembling the packs gives (ADR-025): the assembly of each pack on its own, with the names local to it, the declaration of each pack, and every problem found.

    A pack is self-contained, so two packs may each have a step or a flow of the same name; they are never mixed. The only name that crosses packs is the public name of a
    profile, `<pack>-<profile>`. A problem is kept under a key that names where it is: `packs` (a rule about all of them, the missing `default`), `packs/<pack>` (the folder, its
    `pack.json`, a variable it needs) or `packs/<pack>/<kind>/<name>` (a file inside it), with the text of what is wrong. **Any problem makes the whole thing unusable**: a
    broken pack stops the service (decision 5 of T-15.1)."""
    assemblies: Mapping[str, AssemblyResult] = field(default_factory=dict)
    declarations: Mapping[str, Pack] = field(default_factory=dict)
    problems: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "assemblies",
            dict(self.assemblies),
        )
        object.__setattr__(
            self,
            "declarations",
            dict(self.declarations),
        )
        object.__setattr__(
            self,
            "problems",
            dict(self.problems),
        )

    @property
    def pack_names(self) -> List[str]:
        return sorted(self.assemblies)

    def public_profiles(self) -> List[str]:
        """The public names (`<pack>-<profile>`) of every profile that can run, in order."""
        names: List[str] = []
        for pack_name in self.pack_names:
            for local_name in self.assemblies[pack_name].configuration.profiles:
                names.append(f"{pack_name}-{local_name}")
        return sorted(names)

    def locate(self, public_name: str) -> Optional[Tuple[str, str]]:
        """The pack and the local name of a profile that can run, from its public name, or None (an unknown name, an old name with no pack, a profile with a problem)."""
        try:
            profile_name = ProfileName(public_name)
            pack_name = profile_name.pack.value
            local_name = profile_name.local.value
        except ValueError:
            return None
        assembly = self.assemblies.get(pack_name)
        if assembly is None or local_name not in assembly.configuration.profiles:
            return None
        return pack_name, local_name

    def default_usable(self) -> bool:
        """Whether the pack `default` exists and has a profile that can run: the service does not start without it."""
        assembly = self.assemblies.get(DEFAULT_PACK)
        return assembly is not None and bool(assembly.configuration.profiles)

    def is_usable(self) -> bool:
        """No problem anywhere and the pack `default` can run."""
        return not self.problems and self.default_usable()

    def problem_keys(self) -> Dict[str, str]:
        return dict(self.problems)

    def servers(self) -> List[McpServer]:
        """The MCP servers of every pack as one list, by name, in the order of the packs: the tool adapter is one for the whole service, so a server called the same in two packs is
        ONE server (and `PackAssembler` refuses two that differ)."""
        servers: Dict[str, McpServer] = {}
        for pack_name in self.pack_names:
            for server in self.assemblies[pack_name].mcp_servers:
                if server.name.value not in servers:
                    servers[server.name.value] = server
        return list(servers.values())

    def hash_of(self, public_name: str) -> Optional[str]:
        """The hash of a profile by its public name, or None when it is not one that can run."""
        located = self.locate(public_name)
        if located is None:
            return None
        pack_name, local_name = located
        return self.assemblies[pack_name].hashes.hash_of(local_name)

    def merged_assembly(self) -> AssemblyResult:
        """The assembly the parts that know nothing of packs read (the MCP adapter at start, a test with no packs): the configuration of the pack `default`, and the servers of every
        pack. Never the way to run a profile: that is the assembly of its own pack."""
        default = self.assemblies[DEFAULT_PACK]
        errors: Dict[str, str] = {}
        for pack_name in self.pack_names:
            errors.update(self.assemblies[pack_name].mcp_errors)
        return AssemblyResult(
            configuration=default.configuration,
            hashes=default.hashes,
            prompt_overrides=default.prompt_overrides,
            mcp_servers=self.servers(),
            mcp_errors=errors,
        )
