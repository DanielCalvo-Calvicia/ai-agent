from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult


# Used by: `PackCatalogView`.
# Path: engine/application/catalog/pack_catalog_view.py
# Used for: What the definitions service of ONE pack reads of the current snapshot: its version and the assembly of that pack (its names are local to it).
class PackSnapshotView:
    """What the definitions service of ONE pack reads of the current snapshot: its version and the assembly of that pack (its names are local to it)."""

    version: int
    assembly: AssemblyResult

    def __init__(self, version: int, assembly: AssemblyResult) -> None:
        self.version = version
        self.assembly = assembly
