from dataclasses import dataclass
from typing import Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.packed_assembly import PackedAssembly


# Used by: `new_catalog()`, `ConfigurationCatalog`, `ConfigurationReloader`, `ConfigurationService`, `_names_of_packs()`, `description_of()`,
# `snapshot_dto_of()`; the tests also use it.
# Path: composition_root/dependencies/engine/catalog_dependencies.py, engine/application/catalog/configuration_catalog.py,
# engine/application/catalog/configuration_reloader.py, engine/application/catalog/configuration_service.py,
# engine/application/mappers/inbound/configuration/configuration_mappers.py
# Used for: One configuration of the agent as the engine holds it: the number of its version (the first is 1; every swap gives a higher one), what assembling
# the files gave and the fingerprint of the source it was read from.
@dataclass(frozen=True)
class ConfigurationSnapshot:
    """One configuration of the agent as the engine holds it: the number of its version (the first is 1; every swap gives a higher one), what assembling the files gave and the
    fingerprint of the source it was read from. A run keeps the snapshot it began with until it ends."""
    version: int
    assembly: AssemblyResult
    fingerprint: str
    loaded_at: str = ""                 # when it was loaded (ISO time); the dashboard shows it, nothing decides by it
    packed: Optional[PackedAssembly] = None      # in pack mode (ADR-025) the assembly of each pack on its own; `assembly` then holds `packed.merged_assembly()` for what knows nothing of packs

    def __post_init__(self) -> None:
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise InvalidValue(f"The version of a snapshot is a whole number of 1 or more, not {self.version!r}.")
        if not isinstance(self.assembly, AssemblyResult):
            raise InvalidValue("A snapshot holds the result of an assembly.")
        if not isinstance(self.fingerprint, str):
            raise InvalidValue("The fingerprint of a snapshot must be text.")
        if self.packed is not None and not isinstance(self.packed, PackedAssembly):
            raise InvalidValue("The packs of a snapshot are a PackedAssembly.")
