from dataclasses import dataclass, field
from typing import Mapping

from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


# Used by: `snapshot_of()`, `ConfigurationPort`, `MessageService`, `ConfigurationSelector`, `ConfigurationLinkAdapter`; the tests also use it.
# Path: session_runtime/application/mappers/outbound/configuration/configuration_snapshot_mapper.py,
# session_runtime/application/ports/outbound/configuration_port.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/application/selector/configuration_selector.py, session_runtime/infrastructure/outbound/engine_link/configuration_adapter.py
# Used for: One configuration of the agent as the runtime holds it to serve a message: its version, the configuration (profiles, flows, steps, model sets and
# prompts: objects of the shared kernel), the hash of each profile and what each ...
@dataclass(frozen=True)
class ConfigurationSnapshotDTO:
    """One configuration of the agent as the runtime holds it to serve a message: its version, the configuration (profiles, flows, steps, model sets and prompts: objects of the
    shared kernel), the hash of each profile and what each profile does to the prompts. A run keeps the snapshot it started with, to its end."""
    version: int
    configuration: AgentConfiguration
    profile_hashes: Mapping[str, str] = field(default_factory=dict)
    prompt_overrides: Mapping[str, Mapping[str, PromptOverride]] = field(default_factory=dict)
