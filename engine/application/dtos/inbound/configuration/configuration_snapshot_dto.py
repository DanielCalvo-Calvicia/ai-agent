from dataclasses import dataclass, field
from typing import Mapping

from engine.application.dtos.inbound.configuration.pack_configuration_dto import PackConfigurationDTO
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


# Used by: `ConfigurationService`, `snapshot_dto_of()`, `ConfigurationPort`, `ConfigurationAdapter`, `snapshot_of()`.
# Path: engine/application/catalog/configuration_service.py, engine/application/mappers/inbound/configuration/configuration_mappers.py,
# engine/application/ports/inbound/configuration_port.py, engine/infrastructure/inbound/session_runtime_link/routes/configuration_adapter.py,
# session_runtime/application/mappers/outbound/configuration/configuration_snapshot_mapper.py
# Used for: One configuration of the agent as the runtime reads it to serve a message: its version, the fingerprint of the files it came from, the configuration
# (the profiles, flows, steps and model sets that can run, with their prompts: ...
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
    packs: Mapping[str, PackConfigurationDTO] = field(default_factory=dict)       # in pack mode (ADR-025) the configuration of each pack; the fields above are then the pack `default`'s
