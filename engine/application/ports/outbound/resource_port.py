from abc import ABC, abstractmethod
from typing import Any


# Used by: `PlatformContainer`, `new_assembler()`, `new_definitions_service()`, `new_resources()`, `new_platform_adapter()`, `CandidateAssembly`,
# `PackSourcePort`, `FileExistenceCheck`, `PriceListLoader`, `PlatformService` and 2 more; the tests also use it.
# Path: composition_root/containers/engine/platform_container.py, composition_root/dependencies/engine/assembly_dependencies.py,
# composition_root/dependencies/engine/catalog_dependencies.py, composition_root/dependencies/engine/resources_dependencies.py,
# composition_root/dependencies/engine/session_runtime_link_dependencies.py, engine/application/catalog/candidate_assembly.py,
# engine/application/ports/outbound/pack_source_port.py, engine/application/services/files/file_existence_check.py and 4 more files
# Used for: The files that ship with the project (prompts, JSON schemas, price files), read by a path relative to the project root, written with `/`.
class ResourcePort(ABC):
    """The files that ship with the project (prompts, JSON schemas, price files), read by a path relative to the project root, written with `/`. The
    application never opens a file itself."""

    @abstractmethod
    def read_text(self, relative_path: str) -> str:
        """The text of a file. Raises OSError when it cannot be read."""
        raise NotImplementedError

    @abstractmethod
    def read_json(self, relative_path: str) -> Any:
        """The parsed JSON of a file. Raises OSError when it cannot be read and ValueError when it is not JSON."""
        raise NotImplementedError
