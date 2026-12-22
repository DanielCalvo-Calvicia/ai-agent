from typing import Dict, List, Tuple

from engine.domain.operations.assembly.schema_version_check import SchemaVersionCheck
from engine.application.dtos.outbound.config import ConfigSnapshot
from engine.application.dtos.outbound.tools import McpServer
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

KINDS = ("profiles", "flows", "step_defs", "model_sets")


# Used by: `new_assembler()`, `AgentAssembler`, `PackAssembler`, `CandidateAssembly`; the tests also use it.
# Path: composition_root/dependencies/engine/assembly_dependencies.py, engine/application/assembly/agent_assembler.py,
# engine/application/assembly/pack_assembler.py, engine/application/catalog/candidate_assembly.py
# Used for: Reads everything the agent is made of, once, through the configuration source: the profiles, flows, step declarations and model sets, and the
# catalog of the fields of the state, as plain data in a `ConfigSnapshot`.
class ConfigLoader:
    """Reads everything the agent is made of, once, through the configuration source: the profiles, flows, step declarations and model sets, and the catalog of the fields of the
    state, as plain data in a `ConfigSnapshot`. A file that cannot be used (it could not be read, or its `schema_version` is not supported) is kept in `errors` by kind and name
    instead of stopping the load: the assembler decides what that means. It was `build_snapshot`."""

    _source: ConfigSourcePort
    _versions: SchemaVersionCheck

    def __init__(self, source: ConfigSourcePort, versions: SchemaVersionCheck = None) -> None:
        self._source = source
        self._versions = versions or SchemaVersionCheck()

    def load(self) -> ConfigSnapshot:
        loaded = {
            "profiles": self._source.load_profiles(),
            "flows": self._source.load_flows(),
            "step_defs": self._source.load_step_defs(),
            "model_sets": self._source.load_model_sets(),
        }
        errors: Dict[str, str] = {}
        kept: Dict[str, Dict[str, dict]] = {}
        for kind in KINDS:
            kept[kind] = {}
            for name, message in loaded[kind].errors.items():
                errors[f"{kind}/{name}"] = message
            for name, file_content in loaded[kind].items.items():
                problem = self._versions.problem(kind, name, file_content)
                if problem:
                    errors[f"{kind}/{name}"] = problem
                else:
                    kept[kind][name] = file_content
        fields = self._source.load_state_fields()
        for name, message in fields.errors.items():
            errors[name] = message
        return ConfigSnapshot(
            profiles=kept["profiles"],
            flows=kept["flows"],
            step_defs=kept["step_defs"],
            model_sets=kept["model_sets"],
            state_fields=dict(fields.items),
            errors=errors,
        )

    def mcp_servers(self) -> Tuple[List[McpServer], Dict[str, str]]:
        """The MCP servers of `mcps/` as domain objects, and why each one that could not be used was left out (the name and the reason, never a value of the file)."""
        loaded = self._source.load_mcp_servers()
        servers: List[McpServer] = []
        errors: Dict[str, str] = dict(loaded.errors)
        for name, config in loaded.items.items():
            try:
                servers.append(McpServer.from_dict(name, config))
            except (InvalidValue, ValueError, TypeError) as error:
                errors[name] = f"mcps/{name}: {error}"
        return servers, errors

    def load_packs(self, pack_source: PackSourcePort) -> ConfigSnapshot:
        """Reads every pack through its own source (ADR-025): the snapshot has one block of definitions per good pack in `packs`, and in `errors` what is wrong with the
        others (the listing's own problems and the problems inside a pack, each under `packs/<pack>/<kind>/<name>`). The top level holds no definition of its own."""
        listing = pack_source.list_packs()
        errors: Dict[str, str] = dict(listing.errors)
        pack_snapshots: Dict[str, ConfigSnapshot] = {}
        for pack_name in sorted(listing.packs):
            pack_loader = ConfigLoader(
                pack_source.source_of(pack_name),
                self._versions,
            )
            pack_snapshot = pack_loader.load()
            pack_snapshots[pack_name] = pack_snapshot
            for key, message in pack_snapshot.errors.items():
                errors[f"packs/{pack_name}/{key}"] = message
        return ConfigSnapshot(
            packs=pack_snapshots,
            errors=errors,
        )
