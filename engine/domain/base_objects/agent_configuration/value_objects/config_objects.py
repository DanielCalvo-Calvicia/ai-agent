from dataclasses import dataclass, field
from typing import Dict

from engine.domain.base_objects.flow.flow import Flow
from engine.domain.base_objects.model_set.model_set import ModelSet
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.step.step import Step


# Used by: `build_config_objects()`.
# Path: application/engine/assembly/helpers/build_config_objects.py
# Used for: The files of the configuration as domain objects, by name: the ones that could be built.
@dataclass(frozen=True)
class ConfigObjects:
    """The files of the configuration as domain objects, by name: the ones that could be built. The others are in the report of the build."""
    steps: Dict[str, Step] = field(default_factory=dict)
    flows: Dict[str, Flow] = field(default_factory=dict)
    model_sets: Dict[str, ModelSet] = field(default_factory=dict)
    profiles: Dict[str, Profile] = field(default_factory=dict)
