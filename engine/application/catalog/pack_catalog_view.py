from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.pack_snapshot_view import PackSnapshotView


# Used by: `PackedDefinitionsService`.
# Path: engine/application/catalog/packed_definitions_service.py
# Used for: The catalog of snapshots as ONE pack sees it: `current()` answers the version of the snapshot and the assembly of that pack.
class PackCatalogView:
    """The catalog of snapshots as ONE pack sees it: `current()` answers the version of the snapshot and the assembly of that pack. It lets the definitions service that works on one
    source (one pack) run unchanged over a catalog that holds many packs."""

    _catalog: ConfigurationCatalog
    _pack_name: str

    def __init__(self, catalog: ConfigurationCatalog, pack_name: str) -> None:
        self._catalog = catalog
        self._pack_name = pack_name

    def current(self) -> PackSnapshotView:
        snapshot = self._catalog.current()
        return PackSnapshotView(
            snapshot.version,
            snapshot.packed.assemblies[self._pack_name],
        )
