import random
from abc import ABC, abstractmethod
from typing import Optional


# Used by: `new_profile_runner()`, `CodeStepContext`, `GestureBuilder`, `ConfigurationSelector`, `FlowBuilder`, `RandomLinkAdapter`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/profile_dependencies.py, session_runtime/application/runtime/steps/code/code_step_context.py,
# session_runtime/application/runtime/steps/code/gesture_builder.py, session_runtime/application/selector/configuration_selector.py,
# session_runtime/application/selector/flow_builder.py, session_runtime/infrastructure/outbound/engine_link/random_adapter.py
# Used for: Where the randomness of the runtime comes from (the arm gestures).
class RandomPort(ABC):
    """Where the randomness of the runtime comes from (the arm gestures). The domain takes the generator as an argument."""

    @abstractmethod
    def generator(self, seed: Optional[int] = None) -> random.Random:
        """A generator: seeded when `seed` is given (the gestures repeat), free otherwise."""
        raise NotImplementedError
