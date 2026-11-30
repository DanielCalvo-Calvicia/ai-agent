import random
from typing import Optional

from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.random_port import RandomPort


# Used by: `EngineLink`, `engine_link_of()`.
# Path: composition_root/containers/session_runtime/engine_link_container.py
# Used for: The randomness of the runtime, asked of the engine's platform door.
class RandomLinkAdapter(RandomPort):
    """The randomness of the runtime, asked of the engine's platform door. It holds no logic."""

    _platform: PlatformAdapter

    def __init__(self, platform: PlatformAdapter) -> None:
        self._platform = platform

    def generator(self, seed: Optional[int] = None) -> random.Random:
        return self._platform.random_generator(seed)
