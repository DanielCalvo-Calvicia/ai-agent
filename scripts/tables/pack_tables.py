"""The tables of `scripts/model_tables.py` over the packs (ADR-025): every pack is assembled on its own and a profile is named `<pack>-<profile>`."""
from typing import Any, Dict, List, Sequence

from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly
from scripts.tables.profile_tables import ProfileTables


# Used by: `load_pack_tables()`.
# Path: scripts/model_tables.py
# Used for: The same tables as `ProfileTables`, over every pack: each profile is named `<pack>-<profile>` and explained by the assembly of its own pack.
class PackTables(ProfileTables):
    """The same tables as `ProfileTables`, over every pack: each profile is named `<pack>-<profile>` and explained by the assembly of its own pack."""

    _packed: PackedAssembly
    _tables_by_pack: Dict[str, ProfileTables]

    def __init__(self, packed: PackedAssembly, server_names: Sequence[str]) -> None:
        self._packed = packed
        self._tables_by_pack = {}
        for pack_name, assembly in packed.assemblies.items():
            self._tables_by_pack[pack_name] = ProfileTables(
                assembly,
                server_names,
            )

    @property
    def names(self) -> List[str]:
        return self._packed.public_profiles()

    def explain(self, name: str) -> Dict[str, Any]:
        located = self._packed.locate(name)
        if located is None:
            raise KeyError(name)
        pack_name, local_name = located
        report = self._tables_by_pack[pack_name].explain(local_name)
        report["profile"] = name
        return report
