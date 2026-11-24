import random
from abc import ABC, abstractmethod
from typing import Optional


# Used by: `FlowBuilder`, `CodeStepContext`, `GestureBuilder`, `OutboundAdapters`, `SystemRandom`; the tests also use it.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/steps/code/code_step_context.py, session_runtime/application/runtime/steps/code/gesture_builder.py,
# composition_root/outbound_adapters.py, engine/infrastructure/outbound/random/system_random.py
# Used for: Where randomness comes from (the arm gestures).
class RandomPort(ABC):
    """Where randomness comes from (the arm gestures). The domain takes the generator as an argument."""

    @abstractmethod
    def generator(self, seed: Optional[int] = None) -> random.Random:
        """A generator: seeded when `seed` is given (the gestures repeat), free otherwise."""
        raise NotImplementedError
