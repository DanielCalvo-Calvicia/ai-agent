from engine.domain.base_objects._shared.errors.domain_error import DomainError


# Used by: `ConfigurationCatalog`, `ConfigLoader`, `Flag`, `NonBlankText`, `Sha256Hex`, `TextList`, `ValueEnum`, `AgentConfiguration`, `AssemblyReport`,
# `ConfigurationChange` and 79 more; the tests also use it.
# Path: engine/application/catalog/configuration_catalog.py, engine/application/services/files/config_loader.py,
# engine/domain/base_objects/_shared/value_objects/flag.py, engine/domain/base_objects/_shared/value_objects/non_blank_text.py,
# engine/domain/base_objects/_shared/value_objects/sha256_hex.py, engine/domain/base_objects/_shared/value_objects/text_list.py,
# engine/domain/base_objects/_shared/value_objects/value_enum.py, engine/domain/base_objects/agent_configuration/agent_configuration.py and 78 more files
# Used for: A value object was given a value it does not accept.
class InvalidValue(DomainError, ValueError):
    """A value object was given a value it does not accept. The message says which value and why.

    It is a ValueError too, so a caller that catches ValueError (as the code did before the domain was rewritten) still works.
    """
