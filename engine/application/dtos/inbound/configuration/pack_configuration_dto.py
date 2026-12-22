from dataclasses import dataclass, field
from typing import Mapping

from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


# Used by: `ConfigurationSnapshotDTO`, `snapshot_dto_of()`.
# Path: engine/application/dtos/inbound/configuration/configuration_snapshot_dto.py, engine/application/mappers/inbound/configuration/configuration_mappers.py
# Used for: The configuration of ONE pack as the runtime reads it to serve a message to one of its profiles (ADR-025): the profiles, flows, steps and model sets
# of that pack with their names local to it, the hash of each profile (by its ...
@dataclass(frozen=True)
class PackConfigurationDTO:
    """The configuration of ONE pack as the runtime reads it to serve a message to one of its profiles (ADR-025): the profiles, flows, steps and model sets of that pack with their
    names local to it, the hash of each profile (by its local name) and what each does to the prompts."""
    configuration: AgentConfiguration
    profile_hashes: Mapping[str, str] = field(default_factory=dict)
    prompt_overrides: Mapping[str, Mapping[str, PromptOverride]] = field(default_factory=dict)
