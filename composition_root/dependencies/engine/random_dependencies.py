from engine.application.ports.outbound.random_port import RandomPort
from engine.infrastructure.outbound.random.system_random import SystemRandom


def new_random() -> RandomPort:
    """Where randomness comes from: the system random generator."""
    return SystemRandom()
