from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional

from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport
from engine.domain.base_objects.agent_configuration.errors.unknown_profile import UnknownProfile
from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.prompt.prompt import Prompt
from engine.domain.base_objects.step.step import Step


# Used by: `new_profile_runner()`, `AgentAssembler`, `_declarations_that_name()`, `dependents_of()`, `ConfigurationSnapshotDTO`, `PackConfigurationDTO`,
# `AssemblyResult`, `ProfileRuns`, `ProfileRunner`, `FlowBuilder` and 1 more; the tests also use it.
# Path: composition_root/dependencies/session_runtime/profile_dependencies.py, engine/application/assembly/agent_assembler.py,
# engine/application/catalog/helpers/dependents_of.py, engine/application/dtos/inbound/configuration/configuration_snapshot_dto.py,
# engine/application/dtos/inbound/configuration/pack_configuration_dto.py, engine/domain/base_objects/agent_configuration/value_objects/assembly_result.py,
# scripts/run_profile.py, session_runtime/application/dtos/outbound/configuration/configuration_snapshot_dto.py and 4 more files
# Used for: Everything the configured service is made of, assembled once at start and then only read: the profiles that are fine, the flow files, the step
# declarations, the model sets, the text of each step's prompt, and the report of what ...
@dataclass(frozen=True)
class AgentConfiguration:
    """Everything the configured service is made of, assembled once at start and then only read: the profiles that are fine, the flow files, the step
    declarations, the model sets, the text of each step's prompt, and the report of what was wrong with the rest.

    Each map is keyed by the name of what it holds. It is data and a lookup: building it from the files, checking it (`operations/assembly`) and running
    it are the application's. A profile that had a problem is not in `profiles` (it is in the report's `disabled()`).
    """
    profiles: Mapping[str, Profile] = field(default_factory=dict)
    flows: Mapping[str, Flow] = field(default_factory=dict)
    steps: Mapping[str, Step] = field(default_factory=dict)
    model_sets: Mapping[str, ModelSet] = field(default_factory=dict)
    step_prompts: Mapping[str, Prompt] = field(default_factory=dict)
    report: AssemblyReport = field(default_factory=AssemblyReport)

    def __post_init__(self) -> None:
        named_maps = (
            ("profiles", self.profiles),
            ("flows", self.flows),
            ("steps", self.steps),
            ("model_sets", self.model_sets),
        )
        for label, kept_objects in named_maps:
            for key, kept_object in kept_objects.items():
                own_name = kept_object.name.value
                if key != own_name:
                    raise InvalidValue(f"{label}: {key!r} holds {own_name!r}; each one is kept under its own name")
        for key in self.step_prompts:
            if key not in self.steps:
                raise InvalidValue(f"step_prompts: {key!r} is not one of the steps")
        for label in ("profiles", "flows", "steps", "model_sets", "step_prompts"):
            object.__setattr__(
                self,
                label,
                dict(getattr(self, label)),
            )

    def profile(self, name: str) -> Profile:
        """The profile of that name. Raises UnknownProfile when there is none or it was disabled."""
        if name not in self.profiles:
            raise UnknownProfile(name)
        return self.profiles[name]

    def flow_of(self, profile: Profile) -> Flow:
        """The flow a profile runs: its own steps, or the flow file it names. Raises ConfigError when the profile names a flow that does not exist."""
        if profile.own_flow is not None:
            return profile.own_flow
        name = profile.flow.value
        if name not in self.flows:
            raise ConfigError(f"profile {profile.name.value!r}: unknown flow {name!r}. Flows: {', '.join(self.flows)}")
        return self.flows[name]

    def step(self, name: str) -> Step:
        if name not in self.steps:
            raise ConfigError(f"unknown step {name!r}. Steps: {', '.join(self.steps)}")
        return self.steps[name]

    def prompt_of(self, step: str) -> Optional[Prompt]:
        """The prompt text of a step, or None when it has none (a code step)."""
        return self.step_prompts.get(step)

    def disabled(self) -> Dict[str, str]:
        return self.report.disabled()

    def all_problems(self) -> List[str]:
        return self.report.all_problems()
