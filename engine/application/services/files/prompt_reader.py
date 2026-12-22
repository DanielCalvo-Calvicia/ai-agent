from typing import Dict, Mapping, Tuple

from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.value_objects.problem_key import ProblemKey
from engine.domain.base_objects.agent_configuration.value_objects.problem_kind import ProblemKind
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.prompt.prompt import Prompt
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride
from engine.domain.base_objects.prompt.value_objects.prompt_ref import PromptRef
from engine.domain.base_objects.step.step import Step


# Used by: `new_assembler()`, `AgentAssembler`, `PackAssembler`, `CandidateAssembly`; the tests also use it.
# Path: composition_root/dependencies/engine/assembly_dependencies.py, engine/application/assembly/agent_assembler.py,
# engine/application/assembly/pack_assembler.py, engine/application/catalog/candidate_assembly.py
# Used for: Reads the prompt texts at start, through the configuration source: the prompt of each step that calls a model (`step_defs/<name>.json` names a file)
# and what each profile does to the prompt of a step ...
class PromptReader:
    """Reads the prompt texts at start, through the configuration source: the prompt of each step that calls a model (`step_defs/<name>.json` names a file) and what each profile
    does to the prompt of a step (`overrides.<step>.prompt_replace` and `prompt_append`: a file under `prompts/` or a text written in the profile). A file that cannot be read is
    a problem of the step or of the profile that names it, which is not used. A text is never built from a request."""

    _source: ConfigSourcePort

    def __init__(self, source: ConfigSourcePort) -> None:
        self._source = source

    def of_steps(self, steps: Mapping[str, Step]) -> Tuple[Dict[str, Prompt], AssemblyReport]:
        prompts: Dict[str, Prompt] = {}
        report = AssemblyReport()
        for name, step in steps.items():
            if step.prompt is None or step.prompt.file is None:
                continue
            try:
                prompts[name] = Prompt(
                    self._source.load_prompt(step.prompt.file),
                    step.prompt,
                )
            except ValueError as error:
                report = report.with_problem(
                    ProblemKey(ProblemKind.STEP_DEFS, name),
                    f"prompt.file: {error}",
                )
        return prompts, report

    def of_profiles(self, profiles: Mapping[str, Profile]) -> Tuple[Dict[str, Dict[str, PromptOverride]], AssemblyReport]:
        """`{profile name: {step name: what the profile does to its prompt}}`; a profile that changes no prompt has an empty entry."""
        found: Dict[str, Dict[str, PromptOverride]] = {}
        report = AssemblyReport()
        for name, profile in profiles.items():
            found[name] = {}
            for step_name, override in profile.overrides.items():
                if not override.changes_prompt:
                    continue
                try:
                    found[name][step_name] = PromptOverride(
                        self._text(override.prompt_replace),
                        self._text(override.prompt_append),
                    )
                except ValueError as error:
                    report = report.with_problem(
                        ProblemKey(ProblemKind.PROFILES, name),
                        f"overrides.{step_name}: {error}",
                    )
        return found, report

    def _text(self, ref):
        if ref is None:
            return None
        if ref.text is not None:
            return ref.text
        try:
            return self._source.load_prompt(ref.file)
        except ConfigError as error:
            raise ConfigError(f"the file {ref.file!r}: {error}") from None
