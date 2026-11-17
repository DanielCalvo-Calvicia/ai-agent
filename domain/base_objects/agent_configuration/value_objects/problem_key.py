from dataclasses import dataclass

from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind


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
        return cls(ProblemKind.of(kind), name)

    @property
    def is_profile(self) -> bool:
        return self.kind is ProblemKind.PROFILES
