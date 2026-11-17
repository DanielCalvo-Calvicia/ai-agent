from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional

from domain.base_objects._shared.errors.config_error import ConfigError
from domain.base_objects._shared.errors.invalid_value import InvalidValue
from domain.base_objects.agent_configuration.entities.assembly_report import AssemblyReport
from domain.base_objects.agent_configuration.errors.unknown_profile import UnknownProfile
from domain.base_objects.flow.flow import Flow
from domain.base_objects.model_set.model_set import ModelSet
from domain.base_objects.profile.profile import Profile
from domain.base_objects.prompt.prompt import Prompt
from domain.base_objects.step.step import Step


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
        for label, items, name_of in (("profiles", self.profiles, lambda p: p.name.value), ("flows", self.flows, lambda f: f.name.value),
                                      ("steps", self.steps, lambda s: s.name.value), ("model_sets", self.model_sets, lambda m: m.name.value)):
            for key, item in items.items():
                if key != name_of(item):
                    raise InvalidValue(f"{label}: {key!r} holds {name_of(item)!r}; each one is kept under its own name")
        for key in self.step_prompts:
            if key not in self.steps:
                raise InvalidValue(f"step_prompts: {key!r} is not one of the steps")
        for label in ("profiles", "flows", "steps", "model_sets", "step_prompts"):
            object.__setattr__(self, label, dict(getattr(self, label)))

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
