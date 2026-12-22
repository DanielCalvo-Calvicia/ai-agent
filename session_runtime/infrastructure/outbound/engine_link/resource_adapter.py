from typing import Any

from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.resource_port import ResourcePort
from session_runtime.infrastructure.outbound.engine_link.pack_resource_adapter import PackResourceLinkAdapter


# Used by: `EngineLink`, `engine_link_of()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The project files the runtime reads, asked of the engine's platform door.
class ResourceLinkAdapter(ResourcePort):
    """The project files the runtime reads, asked of the engine's platform door. It holds no logic."""

    _platform: PlatformAdapter

    def __init__(self, platform: PlatformAdapter) -> None:
        self._platform = platform

    def read_text(self, relative_path: str) -> str:
        return self._platform.read_text(relative_path)

    def read_json(self, relative_path: str) -> Any:
        return self._platform.read_json(relative_path)

    def for_pack(self, pack_name: str) -> ResourcePort:
        return PackResourceLinkAdapter(
            self._platform,
            pack_name,
        )
