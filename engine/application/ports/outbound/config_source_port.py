from abc import ABC, abstractmethod
from typing import Any, List, Optional

from engine.application.dtos.outbound.config import Loaded


# Used by: `PlatformContainer`, `new_assembler()`, `new_configuration_service()`, `new_definitions_service()`, `new_config_source()`, `new_config_watcher()`,
# `CandidateAssembly`, `ConfigurationReloader`, `DefinitionsService`, `OverlayConfigSource` and 4 more; the tests also use it.
# Path: composition_root/containers/engine/platform_container.py, composition_root/dependencies/engine/assembly_dependencies.py,
# composition_root/dependencies/engine/catalog_dependencies.py, composition_root/dependencies/engine/config_source_dependencies.py,
# composition_root/dependencies/engine/watcher_dependencies.py, engine/application/catalog/candidate_assembly.py,
# engine/application/catalog/configuration_reloader.py, engine/application/catalog/definitions_service.py and 5 more files
# Used for: What the agent is made of: its profiles, flows, step declarations, model sets, MCP servers and prompts.
class ConfigSourcePort(ABC):
    """What the agent is made of: its profiles, flows, step declarations, model sets, MCP servers and prompts. They are read once at start. The data is
    plain (no Python inside a file); today they are files, later they may come from another source. A file that cannot be read is named in `Loaded.errors`."""

    @abstractmethod
    def load_profiles(self) -> Loaded:
        raise NotImplementedError

    @abstractmethod
    def load_flows(self) -> Loaded:
        raise NotImplementedError

    @abstractmethod
    def load_step_defs(self) -> Loaded:
        raise NotImplementedError

    @abstractmethod
    def load_model_sets(self) -> Loaded:
        raise NotImplementedError

    @abstractmethod
    def load_mcp_servers(self) -> Loaded:
        """ALL the MCP servers, as plain data with their `${NAME}` placeholders already expanded, whatever their type or address: the assembly checks the names of the servers and tools a
        profile uses against them, and a server that is down or unset must not disable the profiles that name it. Which ones can be reached is the MCP adapter's business."""
        raise NotImplementedError

    @abstractmethod
    def load_state_fields(self) -> Loaded:
        """The catalog of the fields a step may read and write: one item per field (config/state_fields.json)."""
        raise NotImplementedError

    @abstractmethod
    def fingerprint(self) -> str:
        """A short text that changes when anything the agent is made of changes (a profile, a flow, a step, a model set, a server file, the catalog of fields or a prompt) and
        stays the same when nothing does. It reads no content into a log and makes no network call."""
        raise NotImplementedError

    @abstractmethod
    def load_prompt(self, name: str) -> str:
        """The text of a prompt, by the name a step or a profile gives it (for example `prompts/7_drawf_writter.txt`)."""
        raise NotImplementedError

    @abstractmethod
    def read_definition(self, kind: str, name: str) -> Optional[Any]:
        """One definition as it is stored (a JSON object, or the text of a prompt), or None when there is none of that name. `kind` is a `DefinitionKind` value. Raises
        `ConfigError` for a name the kind does not allow."""
        raise NotImplementedError

    @abstractmethod
    def list_definitions(self, kind: str) -> List[str]:
        """The names of the definitions of a kind that exist."""
        raise NotImplementedError

    @abstractmethod
    def write_definition(self, kind: str, name: str, content: Any) -> None:
        """Adds a definition or replaces it. Raises `ConfigError` for a name or a content the kind does not allow."""
        raise NotImplementedError

    @abstractmethod
    def remove_definition(self, kind: str, name: str) -> bool:
        """Removes a definition; False when there was none."""
        raise NotImplementedError
