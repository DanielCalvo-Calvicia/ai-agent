"""What an adapter that reads the configuration exchanges with the application. They are the domain's own classes, not copies: an adapter imports them from here and never from `domain/` (tests/test_clean_architecture.py)."""
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects._shared.value_objects.loaded import Loaded
from engine.domain.base_objects._shared.value_objects.config_snapshot import ConfigSnapshot
from engine.domain.base_objects.agent_configuration.value_objects.definition_kind import DefinitionKind

__all__ = ["ConfigError", "Loaded", "ConfigSnapshot", "DefinitionKind"]
