import random
from typing import Optional

from engine.infrastructure.inbound.session_runtime_link.platform_adapter import PlatformAdapter
from session_runtime.application.ports.outbound.random_port import RandomPort


class RandomLinkAdapter(RandomPort):
    """The randomness of the runtime, asked of the engine's platform door. It holds no logic."""

    _platform: PlatformAdapter

    def __init__(self, platform: PlatformAdapter) -> None:
        self._platform = platform

    def generator(self, seed: Optional[int] = None) -> random.Random:
        return self._platform.random_generator(seed)
