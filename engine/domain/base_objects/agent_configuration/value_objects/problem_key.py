from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind


# Used by: `_keep_the_ones_without_problems()`, `_build_each()`, `_problem_key_of()`, `check_known_names()`, `DefinitionsService`, `FileExistenceCheck`,
# `PromptReader`, `AssemblyReport`, `check_profile_references()`, `check_step_names()` and 1 more; the tests also use it.
# Path: engine/application/assembly/agent_assembler.py, engine/application/assembly/helpers/build_config_objects.py,
# engine/application/assembly/helpers/check_known_names.py, engine/application/catalog/definitions_service.py,
# engine/application/services/files/file_existence_check.py, engine/application/services/files/prompt_reader.py,
# engine/domain/base_objects/agent_configuration/value_objects/assembly_report.py, engine/domain/operations/assembly/check_profile_references.py and 2 more
# files
# Used for: What a problem of the configuration is about: a kind of file and the name of the file, written `<kind>/<name>` (`profiles/special`, `flows/fast`).
@dataclass(frozen=True)
class ProblemKey:
    """What a problem of the configuration is about: a kind of file and the name of the file, written `<kind>/<name>` (`profiles/special`, `flows/fast`).

    A problem with a `profiles/` key disables that profile; the others keep serving.
    """
    kind: ProblemKind
    name: str

    def __post_init__(self) -> None:
        if not isinstance(self.kind, ProblemKind):
            raise InvalidValue(f"The kind of a problem must be a ProblemKind, not {self.kind!r}.")
        if not isinstance(self.name, str) or not self.name.strip():
            raise InvalidValue("The name in a problem key cannot be empty.")

    @property
    def value(self) -> str:
        return f"{self.kind.value}/{self.name}"

    @classmethod
    def of(cls, text: str) -> "ProblemKey":
        """From `<kind>/<name>`. The kind must be one of ProblemKind; the name may itself hold `/` (it is everything after the first one)."""
        kind, slash, name = str(text).partition("/")
        if not slash:
            raise InvalidValue(f"A problem key is written <kind>/<name>, not {text!r}.")
        return cls(
            ProblemKind.of(kind),
            name,
        )

    @property
    def is_profile(self) -> bool:
        return self.kind is ProblemKind.PROFILES
