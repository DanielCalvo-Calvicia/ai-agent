from dataclasses import dataclass, field
from typing import Dict

from engine.domain.base_objects.pack.pack import Pack


# Used by: `PackSourcePort`, `PackConfigSource`.
# Path: engine/application/ports/outbound/pack_source_port.py, engine/infrastructure/outbound/config/pack_config_source.py
# Used for: The packs a source found and why it could not use the others: the declaration of each good pack by its name, and for each folder or rule that failed
# the text of what is wrong (a key is the folder it is about, `packs/<folder>`, or ...
@dataclass
class PackListing:
    """The packs a source found and why it could not use the others: the declaration of each good pack by its name, and for each folder or rule that failed the text of
    what is wrong (a key is the folder it is about, `packs/<folder>`, or `packs` for a rule about all of them, such as the missing `default`). Like `Loaded`, it is
    plain data: what a problem means for the service (it stops, ADR-025) is decided by whoever starts it."""
    packs: Dict[str, Pack] = field(default_factory=dict)
    errors: Dict[str, str] = field(default_factory=dict)
