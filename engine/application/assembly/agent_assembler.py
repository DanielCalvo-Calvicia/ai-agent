from typing import Dict, List, Mapping, Optional, TypeVar

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from engine.application.assembly.helpers.build_config_objects import build_config_objects
from engine.application.assembly.helpers.check_known_names import check_known_names
from engine.application.services.files.config_loader import ConfigLoader
from engine.application.services.files.file_existence_check import FileExistenceCheck
from engine.application.services.files.prompt_reader import PromptReader
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.mcp.mcp import McpServer
from engine.domain.operations.assembly.check_profile_references import check_profile_references
from engine.domain.operations.assembly.check_step_names import check_step_names
from engine.domain.operations.assembly.dependent_problems import DependentProblems
from engine.domain.operations.assembly.profile_hash_book import ProfileHashBook

UsableObject = TypeVar("UsableObject")


# Used by: `new_assembler()`, `new_configuration_service()`, `PackAssembler`, `CandidateAssembly`, `ConfigurationReloader`; the tests also use it.
# Path: composition_root/dependencies/engine/assembly_dependencies.py, composition_root/dependencies/engine/catalog_dependencies.py,
# engine/application/assembly/pack_assembler.py, engine/application/catalog/candidate_assembly.py, engine/application/catalog/configuration_reloader.py
# Used for: Builds the whole agent from the files, once, at start, and refuses what cannot work: every file into its object, the checks over objects of
# `operations/assembly`, the names only the application knows, the files of `prompts/` and ...
class AgentAssembler:
    """Builds the whole agent from the files, once, at start, and refuses what cannot work: every file into its object, the checks over objects of `operations/assembly`, the
    names only the application knows, the files of `prompts/` and `schema/response/`. Every problem names its file and what is wrong. **A file with a problem disables only what
    uses it** (a profile with a problem is not served, the others are); strict callers (the tests, `check_agent.py`) stop on the first problem with `raise_on_errors`. It was
    `assemble()` and `_Assembly`. The check of the schema of Claude of the old assembly is gone: the domain refuses a custom answer schema in an LLM step, and the schemas of the
    steps (their action recursion) are cut by the adapter on purpose (ADR-013). It keeps only the three readers and the names the runtime can run that it is given; the steps that need no memory are functions
    (`build_config_objects`, `check_known_names`)."""

    _loader: ConfigLoader
    _prompts: PromptReader
    _files: FileExistenceCheck
    _known_names: KnownNames

    def __init__(self, loader: ConfigLoader, prompts: PromptReader, files: FileExistenceCheck, known_names: KnownNames) -> None:
        self._loader = loader
        self._prompts = prompts
        self._files = files
        self._known_names = known_names

    def assemble(self, check_tools: bool = True) -> AssemblyResult:
        """`check_tools`: also check that the servers and tools a profile, flow or step names exist in `mcps/` (the allowed tools of each server)."""
        snapshot = self._loader.load()
        servers, mcp_errors = self._loader.mcp_servers()
        objects, report = build_config_objects(snapshot)

        allowed_tools_by_server: Optional[Dict[str, Optional[list]]] = None
        if check_tools:
            allowed_tools_by_server = _allowed_tools_by_server(servers)

        report = report.merged_with(check_known_names(objects.steps, self._known_names))
        report = report.merged_with(self._files.check(objects.steps))
        step_prompts, step_prompt_report = self._prompts.of_steps(objects.steps)
        report = report.merged_with(step_prompt_report)
        report = report.merged_with(check_step_names(
            objects.steps,
            objects.flows,
            objects.model_sets,
            list(snapshot.state_fields),
            allowed_tools_by_server,
        ))
        report = report.merged_with(
            check_profile_references(
                objects.profiles,
                objects.flows,
                objects.steps,
                objects.model_sets,
                snapshot.state_fields,
                allowed_tools_by_server,
            )
        )
        prompt_overrides_by_profile, override_report = self._prompts.of_profiles(objects.profiles)
        report = report.merged_with(override_report)
        report = DependentProblems().spread(report, objects.flows, objects.profiles)

        steps = _keep_the_ones_without_problems(report, ProblemKind.STEP_DEFS, objects.steps)
        profiles = _keep_the_ones_without_problems(report, ProblemKind.PROFILES, objects.profiles)
        flows = _keep_the_ones_without_problems(report, ProblemKind.FLOWS, objects.flows)
        model_sets = _keep_the_ones_without_problems(
            report,
            ProblemKind.MODEL_SETS,
            objects.model_sets,
        )

        prompts_of_usable_steps = {}
        for step_name, step_prompt in step_prompts.items():
            if step_name in steps:
                prompts_of_usable_steps[step_name] = step_prompt

        configuration = AgentConfiguration(
            profiles=profiles,
            flows=flows,
            steps=steps,
            model_sets=model_sets,
            step_prompts=prompts_of_usable_steps,
            report=report,
        )

        prompt_overrides_of_usable_profiles = {}
        for profile_name in profiles:
            prompt_overrides_of_usable_profiles[profile_name] = prompt_overrides_by_profile.get(
                profile_name,
                {},
            )

        return AssemblyResult(
            configuration,
            ProfileHashBook.of(profiles, snapshot, prompt_overrides_by_profile),
            prompt_overrides_of_usable_profiles,
            servers,
            mcp_errors,
        )


def _allowed_tools_by_server(servers: List[McpServer]) -> Dict[str, Optional[list]]:
    """For each configured server, the tools it allows (None when the server file lists none, so every tool of it is accepted)."""
    allowed_tools_by_server: Dict[str, Optional[list]] = {}
    for server in servers:
        allowed_tools = None
        if server.allowed_tools:
            allowed_tools = list(server.allowed_tools)
        allowed_tools_by_server[server.name.value] = allowed_tools
    return allowed_tools_by_server


def _keep_the_ones_without_problems(report: AssemblyReport, kind: ProblemKind, usable_objects: Mapping[str, UsableObject]) -> Dict[str, UsableObject]:
    """The files of one kind that have no problem in the report: a file with a problem is not used."""
    kept: Dict[str, UsableObject] = {}
    for name, usable_object in usable_objects.items():
        if not report.problems_of(ProblemKey(kind, name)):
            kept[name] = usable_object
    return kept
