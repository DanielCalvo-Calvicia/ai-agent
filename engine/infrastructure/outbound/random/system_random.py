import random
from typing import Optional

from engine.application.ports.outbound.random_port import RandomPort


# Used by: `OutboundAdapters`; the tests also use it.
# Path: composition_root/outbound_adapters.py
# Used for: Random numbers: seeded when a seed is given (the gestures repeat), free otherwise.
class SystemRandom(RandomPort):
    """Random numbers: seeded when a seed is given (the gestures repeat), free otherwise."""

    def generator(self, seed: Optional[int] = None) -> random.Random:
        return random.Random(seed) if seed is not None else random.Random()
