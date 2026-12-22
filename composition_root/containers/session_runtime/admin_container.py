from composition_root.containers.engine.platform_container import PlatformContainer
from composition_root.containers.session_runtime.engine_link_container import configuration_link, definitions_link
from composition_root.dependencies.engine.catalog_dependencies import new_definitions_service
from engine.application.catalog.configuration_service import ConfigurationService
from engine.domain.base_objects.agent_configuration.value_objects.known_names import KnownNames
from session_runtime.application.runtime.configuration.configuration_admin_service import ConfigurationAdminService


def configuration_admin(platform: PlatformContainer, known_names: KnownNames, configuration: ConfigurationService) -> ConfigurationAdminService:
    """The admin side of the runtime: the definitions of the agent are changed through the engine's definitions door (checked with the assembly of the start), and a reload is
    asked of its configuration door."""
    return ConfigurationAdminService(
        definitions_link(
            new_definitions_service(
                platform.config_source,
                platform.resources,
                known_names,
                configuration,
                platform.pack_source,
            ),
        ),
        configuration_link(configuration),
    )
