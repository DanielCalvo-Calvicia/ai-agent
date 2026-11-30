from typing import Callable, Dict, Tuple

from engine.application.dtos.outbound.config import ConfigSnapshot
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.config_objects import ConfigObjects
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.step.step import Step


# Used by: `AgentAssembler`; the tests also use it.
# Path: engine/application/assembly/agent_assembler.py
# Used for: Each file of the snapshot into its domain object (`from_dict`).
def build_config_objects(snapshot: ConfigSnapshot) -> Tuple[ConfigObjects, AssemblyReport]:
    """Each file of the snapshot into its domain object (`from_dict`). The objects check their own keys and values (an unknown key, a name that does not agree with its file,
    a number out of range...), so the old `PROFILE_KEYS`, `SETTING_KEYS`... are gone. A file the domain refuses goes to the report under its own name and is left out: it
    disables only what uses it, never the service (Q13-2). The files that could not be read or have no usable `schema_version` are in the report too (the loader found them).
    It was `ObjectsBuilder.build`: nothing in it needs to be remembered, so it is a function."""
    report = AssemblyReport()
    for file_key, message in snapshot.errors.items():
        report = report.with_problem(
            _problem_key_of(file_key),
            message,
        )

    steps, report = _build_each(snapshot.step_defs, ProblemKind.STEP_DEFS, Step.from_dict, report)
    flows, report = _build_each(snapshot.flows, ProblemKind.FLOWS, Flow.from_dict, report)
    model_sets, report = _build_each(
        snapshot.model_sets,
        ProblemKind.MODEL_SETS,
        ModelSet.from_file,
        report,
        name_comes_first=True,
    )
    profiles, report = _build_each(
        snapshot.profiles,
        ProblemKind.PROFILES,
        Profile.from_dict,
        report,
    )
    return ConfigObjects(steps, flows, model_sets, profiles), report


# Used by: `build_config_objects()`.
# Path: engine/application/assembly/helpers/build_config_objects.py
# Used for: `profiles/special` is a file; `state_fields` is the catalog of the fields (it has no name inside).
def _problem_key_of(file_key: str) -> ProblemKey:
    """`profiles/special` is a file; `state_fields` is the catalog of the fields (it has no name inside)."""
    if "/" in file_key:
        return ProblemKey.of(file_key)
    return ProblemKey(ProblemKind.STATE_FIELDS, file_key)


# Used by: `build_config_objects()`.
# Path: engine/application/assembly/helpers/build_config_objects.py
# Used for: Makes one domain object for each file of one kind; a file the domain refuses goes to the report under its own name and is left out.
def _build_each(
    file_contents_by_name: Dict[str, dict],
    kind: ProblemKind,
    make_object: Callable,
    report: AssemblyReport,
    name_comes_first: bool = False,
):
    """Makes one domain object for each file of one kind; a file the domain refuses goes to the report under its own name and is left out."""
    built_objects: Dict[str, object] = {}
    for name, file_content in file_contents_by_name.items():
        try:
            if name_comes_first:
                built_objects[name] = make_object(name, file_content)
            else:
                built_objects[name] = make_object(file_content, name)
        except ValueError as error:            # InvalidValue and ConfigError are ValueErrors: the domain refused the file
            report = report.with_problem(
                ProblemKey(kind, name),
                f"{kind.value}/{name}.json: {error}",
            )
    return built_objects, report
