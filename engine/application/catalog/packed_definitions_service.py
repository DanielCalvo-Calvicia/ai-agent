from typing import Optional

from engine.application.catalog.candidate_assembly import CandidateAssembly
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.configuration_reloader import ConfigurationReloader
from engine.application.catalog.definitions_service import DefinitionsService
from engine.application.catalog.pack_catalog_view import PackCatalogView
from engine.application.dtos.inbound.definitions.definition_dto import DefinitionDTO
from engine.application.dtos.inbound.definitions.definition_result_dto import DefinitionResultDTO
from engine.application.ports.inbound.definitions_port import DefinitionsPort
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames

PRICE_LIST_KIND = "price_list"          # the prices are the providers', not a pack's: they are read and written in the global `resources/config/`


# Used by: `definitions_link()`, `new_definitions_service()`, `new_definitions_adapter()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py, composition_root/dependencies/engine/catalog_dependencies.py,
# composition_root/dependencies/engine/session_runtime_link_dependencies.py
# Used for: The definitions door when the agent is made of packs (ADR-025): the pack is part of the address of a definition.
class PackedDefinitionsService(DefinitionsPort):
    """The definitions door when the agent is made of packs (ADR-025): the pack is part of the address of a definition. The call goes to a `DefinitionsService` that works on that pack's
    own source, with its own candidate assembly and its own assembly as the current one; so a change is checked and written inside the pack and nothing else is touched. A pack that
    does not exist is `pack_not_found`; a write to a pack that cannot be written (an installed package) is `pack_read_only`. The price list is not a pack's: it is served by the
    global definitions service whatever the pack. When the service runs on the old flat `resources/` (no packs yet) every call goes to the global service."""

    _global: DefinitionsService
    _packs: PackSourcePort
    _catalog: ConfigurationCatalog
    _reloader: ConfigurationReloader
    _known_names: KnownNames

    def __init__(self, global_service: DefinitionsService, packs: PackSourcePort, catalog: ConfigurationCatalog, reloader: ConfigurationReloader, known_names: KnownNames) -> None:
        self._global = global_service
        self._packs = packs
        self._catalog = catalog
        self._reloader = reloader
        self._known_names = known_names

    def upsert_definition(self, definition: DefinitionDTO, pack: str = "") -> DefinitionResultDTO:
        pack_name = definition.pack or pack
        if definition.kind == PRICE_LIST_KIND:
            return self._global.upsert_definition(definition)
        refused = self._refusal(pack_name, writing=True)
        if refused is not None:
            return refused
        if not self._packed():
            return self._global.upsert_definition(definition)
        return self._service_of(pack_name).upsert_definition(definition)

    def remove_definition(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        if kind == PRICE_LIST_KIND:
            return self._global.remove_definition(kind, name)
        refused = self._refusal(pack, writing=True)
        if refused is not None:
            return refused
        if not self._packed():
            return self._global.remove_definition(kind, name)
        return self._service_of(pack).remove_definition(kind, name)

    def read_definition(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        if kind == PRICE_LIST_KIND:
            return self._global.read_definition(kind, name)
        refused = self._refusal(pack, writing=False)
        if refused is not None:
            return refused
        if not self._packed():
            return self._global.read_definition(kind, name)
        return self._service_of(pack).read_definition(kind, name)

    def list_definitions(self, kind: str, pack: str = "") -> DefinitionResultDTO:
        if kind == PRICE_LIST_KIND:
            return self._global.list_definitions(kind)
        refused = self._refusal(pack, writing=False)
        if refused is not None:
            return refused
        if not self._packed():
            return self._global.list_definitions(kind)
        return self._service_of(pack).list_definitions(kind)

    def dependents_of(self, kind: str, name: str, pack: str = "") -> DefinitionResultDTO:
        if kind == PRICE_LIST_KIND:
            return self._global.dependents_of(kind, name)
        refused = self._refusal(pack, writing=False)
        if refused is not None:
            return refused
        if not self._packed():
            return self._global.dependents_of(kind, name)
        return self._service_of(pack).dependents_of(kind, name)

    # ------------------------------------------------------------------------------------------------ helpers

    def _packed(self) -> bool:
        return self._catalog.current().packed is not None

    def _service_of(self, pack_name: str) -> DefinitionsService:
        return DefinitionsService(
            self._packs.source_of(pack_name),
            CandidateAssembly(
                self._packs.resources_of(pack_name),
                self._known_names,
            ),
            PackCatalogView(
                self._catalog,
                pack_name,
            ),
            self._reloader,
        )

    def _refusal(self, pack_name: str, writing: bool) -> Optional[DefinitionResultDTO]:
        """The answer when the pack cannot take the call (it is not there, or it is read-only and the call writes), else None."""
        snapshot = self._catalog.current()
        if snapshot.packed is None:
            if pack_name:
                return self._pack_not_found(pack_name, [])
            return None
        known = sorted(snapshot.packed.assemblies)
        if pack_name not in known:
            return self._pack_not_found(pack_name, known)
        if writing and self._packs.is_read_only(pack_name):
            return DefinitionResultDTO(
                False,
                "pack_read_only",
                snapshot.version,
                message=f"the pack {pack_name!r} is installed as a package and cannot be written; nothing was changed",
            )
        return None

    def _pack_not_found(self, pack_name: str, known: list) -> DefinitionResultDTO:
        if pack_name:
            message = f"there is no pack named {pack_name!r}"
        else:
            message = "the pack of the definition is missing"
        if known:
            message += "; the packs are: " + ", ".join(known)
        return DefinitionResultDTO(
            False,
            "pack_not_found",
            self._catalog.current().version,
            message=message,
        )
