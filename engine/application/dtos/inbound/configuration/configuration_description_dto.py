from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ConfigurationDescriptionDTO:
    """What the engine says about its current configuration: the version, the fingerprint of the files it was read from and the names of what can run, plus the profiles that
    were disabled. Plain data: it holds no declaration, only names."""
    version: int
    fingerprint: str
    profiles: Tuple[str, ...] = ()
    flows: Tuple[str, ...] = ()
    steps: Tuple[str, ...] = ()
    disabled_profiles: Tuple[str, ...] = ()
