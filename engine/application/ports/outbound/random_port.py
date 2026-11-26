import random
from abc import ABC, abstractmethod
from typing import Optional


# Used by: `PlatformContainer`, `new_random()`, `new_platform_adapter()`, `PlatformService`, `SystemRandom`; the tests also use it.
# Path: composition_root/containers/engine/platform_container.py, composition_root/dependencies/engine/random_dependencies.py,
# composition_root/dependencies/engine/session_runtime_link_dependencies.py, engine/application/services/platform/platform_service.py,
# engine/infrastructure/outbound/random/system_random.py
# Used for: Where randomness comes from (the arm gestures).
class RandomPort(ABC):
    """Where randomness comes from (the arm gestures). The domain takes the generator as an argument."""

    @abstractmethod
    def generator(self, seed: Optional[int] = None) -> random.Random:
        """A generator: seeded when `seed` is given (the gestures repeat), free otherwise."""
        raise NotImplementedError
