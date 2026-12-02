import threading
from typing import Any, List, Optional

from engine.application.catalog.candidate_assembly import CandidateAssembly
from engine.application.catalog.configuration_catalog import ConfigurationCatalog
from engine.application.catalog.configuration_reloader import ConfigurationReloader
from engine.application.catalog.helpers.dependents_of import dependents_of
from engine.application.catalog.overlay_config_source import OverlayConfigSource
from engine.application.catalog.reload_status import ReloadStatus
from engine.application.dtos.inbound.definitions.definition_dto import DefinitionDTO
from engine.application.dtos.inbound.definitions.definition_result_dto import DefinitionResultDTO
from engine.application.dtos.outbound.config import ConfigError, DefinitionKind
from engine.application.ports.inbound.definitions_port import DefinitionsPort
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import DEFAULT_PROFILE, AssemblyResult
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList

_OWN_PROBLEMS = {
    DefinitionKind.PROFILE: ProblemKind.PROFILES,
    DefinitionKind.FLOW: ProblemKind.FLOWS,
    DefinitionKind.STEP: ProblemKind.STEP_DEFS,
    DefinitionKind.MODEL_SET: ProblemKind.MODEL_SETS,
}


# Used by: `definitions_link()`, `new_definitions_service()`, `new_definitions_adapter()`; the tests also use it.
# Path: composition_root/containers/session_runtime/engine_link_container.py, composition_root/dependencies/engine/catalog_dependencies.py,
# composition_root/dependencies/engine/session_runtime_link_dependencies.py
# Used for: Adds, replaces and removes the definitions the agent is made of while it runs.
class DefinitionsService(DefinitionsPort):
    """Adds, replaces and removes the definitions the agent is made of while it runs. A change is first ASSEMBLED in memory (`OverlayConfigSource` over the real source, with the
    same checks as the assembly at start); it is accepted only if it brings no problem the current configuration does not have, the definition itself has none and `default` can
    still run. Only then is the file written (through the configuration source) and the configuration loaded again, which gives the next snapshot. A change that does not validate
    writes nothing; a profile that a flow or a step still needs, or a flow or step that a profile still needs, cannot be removed (the assembly check says so). Changes are made one at
    a time. The price list is not part of the assembly: its content is checked as a price list and it is read again on every message."""

    _source: ConfigSourcePort
    _candidates: CandidateAssembly
    _catalog: ConfigurationCatalog
    _reloader: ConfigurationReloader
    _lock: threading.Lock

    def __init__(self, source: ConfigSourcePort, candidates: CandidateAssembly, catalog: ConfigurationCatalog, reloader: ConfigurationReloader) -> None:
        self._source = source
        self._candidates = candidates
        self._catalog = catalog
        self._reloader = reloader
        self._lock = threading.Lock()

    # ------------------------------------------------------------------------------------------------ reading

    def list_definitions(self, kind: str) -> DefinitionResultDTO:
        known = self._kind_of(kind)
        if known is None:
            return self._unknown(kind)
        names = self._source.list_definitions(known.value)
        return DefinitionResultDTO(
            True,
            "listed",
            self._catalog.current().version,
            names=tuple(names),
        )

    def read_definition(self, kind: str, name: str) -> DefinitionResultDTO:
        known = self._kind_of(kind)
        if known is None:
            return self._unknown(kind)
        try:
            content = self._source.read_definition(known.value, name)
        except ConfigError as error:
            return self._refused(
                f"{known.value}/{name}",
                [str(error)],
            )
        if content is None:
            return self._not_found(known, name)
        return DefinitionResultDTO(
            True,
            "found",
            self._catalog.current().version,
            content=content,
        )

    # ------------------------------------------------------------------------------------------------ changing

    def upsert_definition(self, definition: DefinitionDTO) -> DefinitionResultDTO:
        known = self._kind_of(definition.kind)
        if known is None:
            return self._unknown(definition.kind)
        problem = self._shape_problem(known, definition.name, definition.content)
        if problem:
            return self._refused(f"{known.value}/{definition.name}", [problem])
        with self._lock:
            if definition.create_only:
                taken = self._taken(known, definition.name)
                if taken is not None:
                    return taken
            return self._change(known, definition.name, definition.content)

    def dependents_of(self, kind: str, name: str) -> DefinitionResultDTO:
        known = self._kind_of(kind)
        if known is None:
            return self._unknown(kind)
        try:
            existing = self._source.read_definition(known.value, name)
        except ConfigError as error:
            return self._refused(
                f"{known.value}/{name}",
                [str(error)],
            )
        if existing is None:
            return self._not_found(known, name)
        snapshot = self._catalog.current()
        return DefinitionResultDTO(
            True,
            "dependents",
            snapshot.version,
            names=tuple(dependents_of(snapshot.assembly.configuration, known.value, name)),
        )

    def remove_definition(self, kind: str, name: str) -> DefinitionResultDTO:
        known = self._kind_of(kind)
        if known is None:
            return self._unknown(kind)
        with self._lock:
            try:
                existing = self._source.read_definition(known.value, name)
            except ConfigError as error:
                return self._refused(
                    f"{known.value}/{name}",
                    [str(error)],
                )
            if existing is None:
                return self._not_found(known, name)
            return self._change(known, name, None)

    def _taken(self, kind: DefinitionKind, name: str) -> Optional[DefinitionResultDTO]:
        """The answer to a create-only request when a definition of that name already exists (nothing is written), else None. Called with the lock held, so two requests for the same
        name cannot both create it."""
        try:
            existing = self._source.read_definition(kind.value, name)
        except ConfigError as error:
            return self._refused(
                f"{kind.value}/{name}",
                [str(error)],
            )
        if existing is None:
            return None
        return DefinitionResultDTO(
            False,
            "exists",
            self._catalog.current().version,
            message=f"there is already a {kind.value} named {name!r}; nothing was changed",
        )

    def _change(self, kind: DefinitionKind, name: str, content: Optional[Any]) -> DefinitionResultDTO:
        label = f"{kind.value}/{name}"
        if kind is DefinitionKind.PRICE_LIST:
            return self._change_price_list(kind, name, content)
        try:
            previous = self._source.read_definition(kind.value, name)
        except (ConfigError, OSError) as error:
            return self._refused(
                label,
                [str(error)],
            )
        candidate = self._candidates.assemble(OverlayConfigSource(
            self._source,
            kind.value,
            name,
            content,
        ))
        problems = self._new_problems(candidate, kind, name)
        if problems:
            return self._refused(label, problems)
        try:
            self._write(kind, name, content)
        except (ConfigError, OSError) as error:
            return self._refused(
                label,
                [f"it could not be written ({type(error).__name__}: {error})"],
            )
        outcome = self._reloader.reload()
        if outcome.status is ReloadStatus.REFUSED:
            self._restore(kind, name, previous)
            return self._refused(label, [outcome.reason])
        return DefinitionResultDTO(
            True,
            "removed" if content is None else "written",
            outcome.version,
        )

    def _change_price_list(self, kind: DefinitionKind, name: str, content: Optional[Any]) -> DefinitionResultDTO:
        label = f"{kind.value}/{name}"
        try:
            if content is not None:
                PriceList.from_dict(content)
            self._write(kind, name, content)
        except (ConfigError, OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            return self._refused(
                label,
                [f"it is not a price list that can be used ({type(error).__name__}: {error})"],
            )
        return DefinitionResultDTO(
            True,
            "removed" if content is None else "written",
            self._catalog.current().version,
        )

    def _write(self, kind: DefinitionKind, name: str, content: Optional[Any]) -> None:
        if content is None:
            self._source.remove_definition(kind.value, name)
        else:
            self._source.write_definition(kind.value, name, content)

    def _restore(self, kind: DefinitionKind, name: str, previous: Optional[Any]) -> None:
        """Puts the definition back as it was when the new configuration was refused after the write."""
        if previous is None:
            self._source.remove_definition(kind.value, name)
        else:
            self._source.write_definition(kind.value, name, previous)

    # ------------------------------------------------------------------------------------------------ checks

    @staticmethod
    def _shape_problem(kind: DefinitionKind, name: str, content: Any) -> str:
        if kind.is_text:
            if not isinstance(content, str) or not content.strip():
                return "a prompt is a text that is not blank"
            return ""
        if not isinstance(content, dict):
            return "a definition of this kind is a JSON object"
        if kind in _OWN_PROBLEMS and "name" in content and content["name"] != name:
            return f"its name is {content['name']!r}, the name of the definition is {name!r}"
        return ""

    def _new_problems(self, candidate: AssemblyResult, kind: DefinitionKind, name: str) -> List[str]:
        """What the candidate configuration has wrong that the current one does not, the definition itself included: these are the reasons to refuse it."""
        current = self._catalog.current().assembly
        found: List[str] = []
        own = None
        if kind in _OWN_PROBLEMS:
            own = ProblemKey(_OWN_PROBLEMS[kind], name)
        for key, messages in candidate.configuration.report.problems.items():
            if key not in current.configuration.report.problems or key == own:
                for message in messages:
                    found.append(f"{key.value}: {message}")
        for server_name, message in candidate.mcp_errors.items():
            if server_name not in current.mcp_errors:
                found.append(f"mcp_servers/{server_name}: {message}")
        if not candidate.default_usable() and current.default_usable():
            found.append(f"the {DEFAULT_PROFILE!r} profile would not be usable")
        return found

    # ------------------------------------------------------------------------------------------------ answers

    @staticmethod
    def _kind_of(kind: str) -> Optional[DefinitionKind]:
        try:
            return DefinitionKind(kind)
        except ValueError:
            return None

    def _unknown(self, kind: str) -> DefinitionResultDTO:
        valid = ", ".join(member.value for member in DefinitionKind)
        return DefinitionResultDTO(
            False,
            "unknown_kind",
            self._catalog.current().version,
            message=f"{kind!r} is not a kind of definition; the kinds are: {valid}",
        )

    def _not_found(self, kind: DefinitionKind, name: str) -> DefinitionResultDTO:
        return DefinitionResultDTO(
            False,
            "not_found",
            self._catalog.current().version,
            message=f"there is no {kind.value} named {name!r}",
        )

    def _refused(self, label: str, problems: List[str]) -> DefinitionResultDTO:
        return DefinitionResultDTO(
            False,
            "refused",
            self._catalog.current().version,
            message=f"{label} was not changed: it does not validate",
            problems=tuple(problems),
        )
