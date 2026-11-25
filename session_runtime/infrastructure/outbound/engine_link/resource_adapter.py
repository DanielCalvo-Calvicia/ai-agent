from typing import Any

from engine.infrastructure.inbound.session_runtime_link.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.resource_port import ResourcePort


class ResourceLinkAdapter(ResourcePort):
    """The project files the runtime reads, asked of the engine's platform door. It holds no logic."""

    _platform: PlatformAdapter

    def __init__(self, platform: PlatformAdapter) -> None:
        self._platform = platform

    def read_text(self, relative_path: str) -> str:
        return self._platform.read_text(relative_path)

    def read_json(self, relative_path: str) -> Any:
        return self._platform.read_json(relative_path)
