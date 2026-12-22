from dataclasses import dataclass
from typing import Optional

from composition_root.config.project_paths import ProjectPaths
from composition_root.dependencies.engine.clock_dependencies import new_clock
from composition_root.dependencies.engine.config_source_dependencies import new_config_source
from composition_root.dependencies.engine.ids_dependencies import new_ids
from composition_root.dependencies.engine.pack_source_dependencies import new_pack_source
from composition_root.dependencies.engine.random_dependencies import new_random
from composition_root.dependencies.engine.resources_dependencies import new_resources
from composition_root.dependencies.engine.settings_dependencies import new_settings
from engine.application.ports.outbound.clock_port import ClockPort
from engine.application.ports.outbound.config_source_port import ConfigSourcePort
from engine.application.ports.outbound.ids_port import IdsPort
from engine.application.ports.outbound.pack_source_port import PackSourcePort
from engine.application.ports.outbound.random_port import RandomPort
from engine.application.ports.outbound.resource_port import ResourcePort
from engine.application.ports.outbound.settings_port import SettingsPort


# Used by: `CapabilitiesContainer`, `assemble_configuration()`, `config_watcher()`, `configuration_service()`, `pack_assembler()`, `session_runtime_link()`,
# `create_app()`, `configuration_admin()`, `dashboard_container()`, `engine_link()` and 9 more; the tests also use it.
# Path: composition_root/containers/engine/capabilities_container.py, composition_root/containers/engine/configuration_container.py,
# composition_root/containers/engine/session_runtime_link_container.py, composition_root/containers/service_container.py,
# composition_root/containers/session_runtime/admin_container.py, composition_root/containers/session_runtime/dashboard_container.py,
# composition_root/containers/session_runtime/engine_link_container.py, composition_root/containers/session_runtime/services_container.py and 4 more files
# Used for: What every part needs to run and nothing depends on what was assembled: the settings, the files of `resources/`, the source of the configuration,
# the clock, the ids and the randomness.
@dataclass(frozen=True)
class PlatformContainer:
    """What every part needs to run and nothing depends on what was assembled: the settings, the files of `resources/`, the source of the configuration, the clock, the ids
    and the randomness. `real` builds the adapters the service runs with; a test builds this with a fake for each."""
    settings: SettingsPort
    resources: ResourcePort
    config_source: ConfigSourcePort
    clock: ClockPort
    ids: IdsPort
    random: RandomPort
    pack_source: Optional[PackSourcePort] = None      # the packs (ADR-025); the assembly starts to read them in T-15.4

    @classmethod
    def real(cls, root: str) -> "PlatformContainer":
        paths = ProjectPaths(root)
        resources_root = paths.resources_root
        settings = new_settings()
        return cls(
            settings=settings,
            resources=new_resources(resources_root),
            config_source=new_config_source(resources_root, settings),
            clock=new_clock(),
            ids=new_ids(),
            random=new_random(),
            pack_source=new_pack_source(
                paths.root,
                paths.packs_root,
                settings,
            ),
        )
