import json
from typing import Any, Dict, List, Optional

from engine.application.ports.outbound.resource_port import ResourcePort


class FakeResources(ResourcePort):
    """Files in memory, by the path the application asks for (`prompts/a.txt`). A value that is not a text is kept as JSON."""

    files: Dict[str, Any]
    reads: List[str]

    def __init__(self, files: Optional[Dict[str, Any]] = None) -> None:
        self.files = dict(files or {})
        self.reads = []

    def read_text(self, relative_path: str) -> str:
        self.reads.append(relative_path)
        if relative_path not in self.files:
            raise FileNotFoundError(relative_path)
        content = self.files[relative_path]
        if isinstance(content, str):
            return content
        return json.dumps(content)

    def read_json(self, relative_path: str) -> Any:
        self.reads.append(relative_path)
        if relative_path not in self.files:
            raise FileNotFoundError(relative_path)
        content = self.files[relative_path]
        if isinstance(content, str):
            return json.loads(content)
        return json.loads(json.dumps(content))
