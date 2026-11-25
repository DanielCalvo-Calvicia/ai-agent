from dataclasses import dataclass, field
from typing import Mapping

from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


@dataclass(frozen=True)
class ConfigurationSnapshotDTO:
    """One configuration of the agent as the runtime holds it to serve a message: its version, the configuration (profiles, flows, steps, model sets and prompts: objects of the
    shared kernel), the hash of each profile and what each profile does to the prompts. A run keeps the snapshot it started with, to its end."""
    version: int
    configuration: AgentConfiguration
    profile_hashes: Mapping[str, str] = field(default_factory=dict)
    prompt_overrides: Mapping[str, Mapping[str, PromptOverride]] = field(default_factory=dict)
