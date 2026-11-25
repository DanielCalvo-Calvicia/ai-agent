from dataclasses import dataclass

from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.dependencies.engine.session_runtime_link_dependencies import new_model_call_adapter, new_platform_adapter
from engine.application.ports.outbound.llm_port import LLMOutboundPort
from engine.infrastructure.inbound.session_runtime_link.platform_adapter import PlatformAdapter
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.infrastructure.outbound.engine_link.clock_adapter import ClockLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.ids_adapter import IdsLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.model_adapter import ModelLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.random_adapter import RandomLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.resource_adapter import ResourceLinkAdapter
from session_runtime.infrastructure.outbound.engine_link.settings_adapter import SettingsLinkAdapter


# Used by: `engine_link()`, `engine_link_of()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: What the runtime gets of the engine's platform: its clock, ids, randomness, project files and settings, each through a port of its own that the
# engine's platform door answers.
@dataclass(frozen=True)
class EngineLink:
    """What the runtime gets of the engine's platform: its clock, ids, randomness, project files and settings, each through a port of its own that the engine's platform door
    answers. The runtime reads nothing of the system itself."""
    clock: ClockLinkAdapter
    ids: IdsLinkAdapter
    random: RandomLinkAdapter
    resources: ResourceLinkAdapter
    settings: RuntimeSettings


def engine_link_of(platform_door: PlatformAdapter) -> EngineLink:
    """The runtime's platform ports over one platform door of the engine."""
    return EngineLink(
        clock=ClockLinkAdapter(platform_door),
        ids=IdsLinkAdapter(platform_door),
        random=RandomLinkAdapter(platform_door),
        resources=ResourceLinkAdapter(platform_door),
        settings=RuntimeSettings(SettingsLinkAdapter(platform_door)),
    )


def engine_link(platform: PlatformContainer) -> EngineLink:
    """The runtime's platform ports, over a platform door built from the engine's platform."""
    return engine_link_of(
        new_platform_adapter(
            platform.clock,
            platform.ids,
            platform.random,
            platform.settings,
            platform.resources,
        ),
    )


def model_link(llm: LLMOutboundPort) -> ModelLinkAdapter:
    """The runtime's model port: ONE call to ONE named model, answered by the engine's model door. The engine has no default tools here: the step's own tools go with each call."""
    return ModelLinkAdapter(
        new_model_call_adapter(
            llm,
            None,
        ),
    )
