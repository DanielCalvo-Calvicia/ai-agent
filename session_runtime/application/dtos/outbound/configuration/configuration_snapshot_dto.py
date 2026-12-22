from dataclasses import dataclass, field
from typing import Mapping

from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from session_runtime.application.dtos.outbound.configuration.pack_configuration_dto import PackConfigurationDTO
from engine.domain.base_objects.prompt.value_objects.prompt_override import PromptOverride


# Used by: `snapshot_of()`, `ConfigurationPort`, `DashboardService`, `flows_view()`, `profiles_view()`, `steps_view()`, `mcp_view()`, `models_view()`,
# `prompts_view()`, `schemas_view()` and 5 more; the tests also use it.
# Path: session_runtime/application/mappers/outbound/configuration/configuration_snapshot_mapper.py,
# session_runtime/application/ports/outbound/configuration_port.py, session_runtime/application/runtime/dashboard/dashboard_service.py,
# session_runtime/application/runtime/dashboard/helpers/declaration_views.py, session_runtime/application/runtime/dashboard/helpers/mcp_views.py,
# session_runtime/application/runtime/dashboard/helpers/model_views.py, session_runtime/application/runtime/dashboard/helpers/prompt_views.py,
# session_runtime/application/runtime/dashboard/helpers/schema_views.py and 5 more files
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
    packs: Mapping[str, PackConfigurationDTO] = field(default_factory=dict)       # in pack mode (ADR-025) the configuration of each pack; the fields above are then the pack `default`'s
