import random
from abc import ABC, abstractmethod
from typing import Optional


class RandomPort(ABC):
    """Where the randomness of the runtime comes from (the arm gestures). The domain takes the generator as an argument."""

    @abstractmethod
    def generator(self, seed: Optional[int] = None) -> random.Random:
        """A generator: seeded when `seed` is given (the gestures repeat), free otherwise."""
        raise NotImplementedError
