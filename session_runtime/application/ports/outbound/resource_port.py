from abc import ABC, abstractmethod
from typing import Any


# Used by: `new_dashboard_reader()`, `new_profile_runner()`, `DashboardService`, `SchemaLoader`, `SystemPromptBuilder`, `ConfigurationSelector`, `FlowBuilder`,
# `PackResourceLinkAdapter`, `ResourceLinkAdapter`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/dashboard_dependencies.py, composition_root/dependencies/session_runtime/profile_dependencies.py,
# session_runtime/application/runtime/dashboard/dashboard_service.py, session_runtime/application/runtime/llm/schemas/schema_loader.py,
# session_runtime/application/runtime/llm/system_prompt_builder.py, session_runtime/application/selector/configuration_selector.py,
# session_runtime/application/selector/flow_builder.py, session_runtime/infrastructure/outbound/engine_link/pack_resource_adapter.py and 1 more files
# Used for: The files that ship with the project that the runtime reads (the system prompt files), by a path relative to the project root written with `/`.
class ResourcePort(ABC):
    """The files that ship with the project that the runtime reads (the system prompt files), by a path relative to the project root written with `/`."""

    @abstractmethod
    def read_text(self, relative_path: str) -> str:
        """The text of a file. Raises OSError when it cannot be read."""
        raise NotImplementedError

    @abstractmethod
    def read_json(self, relative_path: str) -> Any:
        """The parsed JSON of a file. Raises OSError when it cannot be read and ValueError when it is not JSON."""
        raise NotImplementedError

    def for_pack(self, pack_name: str) -> "ResourcePort":
        """The files as ONE pack sees them (ADR-025): a path is read from the folder of that pack. A source with no packs (a test) has none."""
        raise OSError("This source of files has no packs.")
