from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.ids_port import IdsPort


# Used by: `EngineLink`, `engine_link_of()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The ids of the runtime, asked of the engine's platform door.
class IdsLinkAdapter(IdsPort):
    """The ids of the runtime, asked of the engine's platform door. It holds no logic."""

    _platform: PlatformAdapter

    def __init__(self, platform: PlatformAdapter) -> None:
        self._platform = platform

    def new_session_id(self) -> str:
        return self._platform.new_session_id()

    def new_pause_id(self) -> str:
        return self._platform.new_pause_id()

    def new_trace_id(self) -> str:
        return self._platform.new_trace_id()

    def new_request_id(self) -> str:
        return self._platform.new_request_id()
