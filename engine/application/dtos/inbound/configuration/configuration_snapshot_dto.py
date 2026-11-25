from dataclasses import dataclass, field
from typing import Mapping

from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


@dataclass(frozen=True)
class ConfigurationSnapshotDTO:
    """One configuration of the agent as the runtime reads it to serve a message: its version, the fingerprint of the files it came from, the configuration (the profiles, flows,
    steps and model sets that can run, with their prompts: objects of the shared kernel, `engine/domain`), the hash of each profile and what each profile does to the prompts. A
    run keeps the snapshot it started with."""
    version: int
    fingerprint: str
    configuration: AgentConfiguration
    profile_hashes: Mapping[str, str] = field(default_factory=dict)
    prompt_overrides: Mapping[str, Mapping[str, PromptOverride]] = field(default_factory=dict)
