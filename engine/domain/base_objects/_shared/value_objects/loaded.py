from dataclasses import dataclass, field
from typing import Dict


# Used by: `OverlayConfigSource`, `ConfigSourcePort`, `PackSourcePort`, `FileConfigSource`, `PackConfigSource`; the tests also use it.
# Path: engine/application/catalog/overlay_config_source.py, engine/application/ports/outbound/config_source_port.py,
# engine/application/ports/outbound/pack_source_port.py, engine/infrastructure/outbound/config/file_config_source.py,
# engine/infrastructure/outbound/config/pack_config_source.py
# Used for: What one source gave for one kind of file: the files that could be read, and why the others could not.
@dataclass
class Loaded:
    """What one source gave for one kind of file: the files that could be read, and why the others could not."""
    items: Dict[str, dict] = field(default_factory=dict)      # name (the file name without .json) -> the parsed object
    errors: Dict[str, str] = field(default_factory=dict)      # name -> what is wrong with that file
