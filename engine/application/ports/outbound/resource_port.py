from abc import ABC, abstractmethod
from typing import Any


# Used by: `FlowBuilder`, `SystemPromptBuilder`, `FileExistenceCheck`, `PriceListLoader`, `SchemaLoader`, `OutboundAdapters`, `FileResources`; the tests also
# use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/llm/system_prompt_builder.py, engine/application/services/files/file_existence_check.py,
# engine/application/services/files/price_list_loader.py, engine/application/services/files/schema_loader.py, composition_root/outbound_adapters.py,
# engine/infrastructure/outbound/config/file_resources.py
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
