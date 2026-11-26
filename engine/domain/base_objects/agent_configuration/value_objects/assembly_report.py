from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey


# Used by: `_keep_the_ones_without_problems()`, `_build_each()`, `build_config_objects()`, `check_known_names()`, `FileExistenceCheck`, `PromptReader`,
# `AgentConfiguration`, `check_profile_references()`, `check_step_names()`, `DependentProblems` and 1 more; the tests also use it.
# Path: engine/application/assembly/agent_assembler.py, engine/application/assembly/helpers/build_config_objects.py,
# engine/application/assembly/helpers/check_known_names.py, engine/application/services/files/file_existence_check.py,
# engine/application/services/files/prompt_reader.py, engine/domain/base_objects/agent_configuration/agent_configuration.py,
# engine/domain/operations/assembly/check_profile_references.py, engine/domain/operations/assembly/check_step_names.py and 2 more files
# Used for: What was wrong when the agent was assembled: every problem found, by the file it is about (`ProblemKey`).
@dataclass(frozen=True)
class AssemblyReport:
    """What was wrong when the agent was assembled: every problem found, by the file it is about (`ProblemKey`).

    A profile with a problem is DISABLED and logged and the others keep serving; strict callers (the tests, `check_agent.py`) stop on the first problem
    instead (`operations/assembly/raise_on_errors`). It is a value: adding a problem gives a new report.
    """
    problems: Mapping[ProblemKey, Tuple[str, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        clean: Dict[ProblemKey, Tuple[str, ...]] = {}
        for key, messages in self.problems.items():
            if not isinstance(key, ProblemKey):
                raise InvalidValue(f"A problem is filed under a ProblemKey, not {key!r}.")
            if isinstance(
                messages,
                str,
            ) or any(not isinstance(
                message,
                str,
            ) or not message.strip() for message in messages):
                raise InvalidValue(f"The problems of {key.value} must be a list of texts that are not blank.")
            if messages:
                clean[key] = tuple(messages)
        object.__setattr__(self, "problems", clean)

    def with_problem(self, key: ProblemKey, message: str) -> "AssemblyReport":
        """A new report with one more problem under `key`."""
        if not isinstance(message, str) or not message.strip():
            raise InvalidValue("A problem needs a message that is not blank.")
        return AssemblyReport({**self.problems, key: self.problems.get(key, ()) + (message,)})

    def merged_with(self, other: "AssemblyReport") -> "AssemblyReport":
        """A new report with the problems of both: for a key in both, this report's messages first."""
        merged = dict(self.problems)
        for key, messages in other.problems.items():
            merged[key] = merged.get(key, ()) + messages
        return AssemblyReport(merged)

    @property
    def has_problems(self) -> bool:
        return bool(self.problems)

    def problems_of(self, key: ProblemKey) -> Tuple[str, ...]:
        return self.problems.get(key, ())

    def disabled(self) -> Dict[str, str]:
        """Profile name -> why it cannot be used (a profile whose file could not even be read is here too)."""
        disabled_profiles: Dict[str, str] = {}
        for key, messages in self.problems.items():
            if key.is_profile:
                disabled_profiles[key.name] = "; ".join(messages)
        return disabled_profiles

    def all_problems(self) -> List[str]:
        """Every message, in the order the problems were found."""
        every_message: List[str] = []
        for messages in self.problems.values():
            for message in messages:
                every_message.append(message)
        return every_message
