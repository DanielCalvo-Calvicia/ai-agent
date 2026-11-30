import random
from typing import List, Optional

from engine.application.ports.outbound.random_port import RandomPort


class FakeRandom(RandomPort):
    """A generator that always starts from the same seed unless the caller gives one."""

    default_seed: int
    seeds: List[Optional[int]]

    def __init__(self, default_seed: int = 0) -> None:
        self.default_seed = default_seed
        self.seeds = []

    def generator(self, seed: Optional[int] = None) -> random.Random:
        self.seeds.append(seed)
        return random.Random(self.default_seed if seed is None else seed)
