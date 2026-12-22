from dataclasses import dataclass, field
from typing import Mapping, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue

FUNCTION_SLOTS = (
    "input",
    "apply",
    "extra",
)


# Used by: `assemble_configuration()`, `configuration_service()`, `pack_assembler()`, `configuration_admin()`, `known_names()`, `new_assembler()`,
# `new_definitions_service()`, `new_known_names()`, `AgentAssembler`, `check_known_names()` and 3 more; the tests also use it.
# Path: composition_root/containers/engine/configuration_container.py, composition_root/containers/session_runtime/admin_container.py,
# composition_root/containers/session_runtime/known_names_container.py, composition_root/dependencies/engine/assembly_dependencies.py,
# composition_root/dependencies/engine/catalog_dependencies.py, composition_root/dependencies/session_runtime/known_names_dependencies.py,
# engine/application/assembly/agent_assembler.py, engine/application/assembly/helpers/check_known_names.py and 3 more files
# Used for: The names a step declaration may use that only the runtime can run: the code steps (`kind: code`) and, for each slot of an LLM step (`input`,
# `apply`, `extra`), the functions the runtime has.
@dataclass(frozen=True)
class KnownNames:
    """The names a step declaration may use that only the runtime can run: the code steps (`kind: code`) and, for each slot of an LLM step (`input`, `apply`, `extra`), the
    functions the runtime has. The engine keeps the names a declaration gives and the runtime says which ones it can run: the assembly refuses a declaration that names
    something that is not here, and the step is not used. It is built by the composition root from the tables of the runtime, never imported from them."""
    code_steps: Tuple[str, ...] = ()
    functions: Mapping[str, Tuple[str, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "code_steps",
            self._names_of(self.code_steps, "code steps"),
        )
        if not isinstance(self.functions, Mapping):
            raise InvalidValue("The functions of the known names must be given by slot.")
        by_slot = {}
        for slot, names in self.functions.items():
            if slot not in FUNCTION_SLOTS:
                raise InvalidValue(f"A function slot is one of {', '.join(FUNCTION_SLOTS)}, not {slot!r}.")
            by_slot[slot] = self._names_of(names, f"functions of the slot {slot}")
        object.__setattr__(self, "functions", by_slot)

    @staticmethod
    def _names_of(names, what: str) -> Tuple[str, ...]:
        if isinstance(names, str) or not hasattr(names, "__iter__"):
            raise InvalidValue(f"The {what} must be a list of names.")
        kept = []
        for name in names:
            if not isinstance(name, str) or not name.strip():
                raise InvalidValue(f"The {what} must be names that are not blank, not {name!r}.")
            kept.append(name)
        return tuple(kept)

    def functions_of(self, slot: str) -> Tuple[str, ...]:
        """The functions the runtime has for a slot (none when it gave none)."""
        return self.functions.get(slot, ())
