from typing import Any

from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.resource_port import ResourcePort


# Used by: `ResourceLinkAdapter`.
# Path: session_runtime/infrastructure/outbound/engine_link/resource_adapter.py
# Used for: The project files as ONE pack sees them (ADR-025): every path is read from the folder of the pack, through the engine's platform door, so a step of
# a pack never reads a file of another.
class PackResourceLinkAdapter(ResourcePort):
    """The project files as ONE pack sees them (ADR-025): every path is read from the folder of the pack, through the engine's platform door, so a step of a pack never reads a
    file of another. It holds no logic."""

    _platform: PlatformAdapter
    _pack_name: str

    def __init__(self, platform: PlatformAdapter, pack_name: str) -> None:
        self._platform = platform
        self._pack_name = pack_name

    def read_text(self, relative_path: str) -> str:
        return self._platform.read_pack_text(self._pack_name, relative_path)

    def read_json(self, relative_path: str) -> Any:
        return self._platform.read_pack_json(self._pack_name, relative_path)
