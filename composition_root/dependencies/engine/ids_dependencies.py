from engine.application.ports.outbound.ids_port import IdsPort
from engine.infrastructure.outbound.ids.uuid_ids import UuidIds


def new_ids() -> IdsPort:
    """The ids the service hands out: uuids."""
    return UuidIds()
