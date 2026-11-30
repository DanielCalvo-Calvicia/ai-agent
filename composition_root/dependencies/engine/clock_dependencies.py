from engine.application.ports.outbound.clock_port import ClockPort
from engine.infrastructure.outbound.clock.system_clock import SystemClock


def new_clock() -> ClockPort:
    """The clock of the service: the system clock."""
    return SystemClock()
