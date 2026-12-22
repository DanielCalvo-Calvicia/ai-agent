from dataclasses import dataclass, field
from typing import Mapping

from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


# Used by: `ConfigurationSnapshotDTO`, `snapshot_of()`.
# Path: session_runtime/application/dtos/outbound/configuration/configuration_snapshot_dto.py,
# session_runtime/application/mappers/outbound/configuration/configuration_snapshot_mapper.py
# Used for: The configuration of ONE pack as the runtime holds it (ADR-025): the profiles, flows, steps and model sets of that pack with their names local to
# it, the hash of each profile by its local name and what each does to the prompts.
@dataclass(frozen=True)
class PackConfigurationDTO:
    """The configuration of ONE pack as the runtime holds it (ADR-025): the profiles, flows, steps and model sets of that pack with their names local to it, the hash of each profile
    by its local name and what each does to the prompts. A message to `<pack>-<profile>` runs with the configuration of its pack."""
    configuration: AgentConfiguration
    profile_hashes: Mapping[str, str] = field(default_factory=dict)
    prompt_overrides: Mapping[str, Mapping[str, PromptOverride]] = field(default_factory=dict)
