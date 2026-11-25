from abc import ABC, abstractmethod
from typing import Any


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
