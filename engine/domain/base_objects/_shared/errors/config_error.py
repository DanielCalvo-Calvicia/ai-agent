from engine.domain.base_objects._shared.errors.domain_error import DomainError


# Used by: `DefinitionsService`, `OverlayConfigSource`, `PromptReader`, `AgentConfiguration`, `ModelSet`, `raise_on_errors()`, `DefinitionFiles`,
# `FileConfigSource`, `PackConfigSource`, `models_view()` and 10 more; the tests also use it.
# Path: engine/application/catalog/definitions_service.py, engine/application/catalog/overlay_config_source.py,
# engine/application/services/files/prompt_reader.py, engine/domain/base_objects/agent_configuration/agent_configuration.py,
# engine/domain/base_objects/model_set/model_set.py, engine/domain/operations/assembly/raise_on_errors.py,
# engine/infrastructure/outbound/config/definition_files.py, engine/infrastructure/outbound/config/file_config_source.py and 12 more files
# Used for: A file of the configuration cannot be used.
class ConfigError(DomainError, ValueError):
    """A file of the configuration cannot be used. The message names the file.

    It is a ValueError too, as it was in the code before the domain was rewritten, so a caller that catches ValueError still works.
    """
