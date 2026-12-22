from dataclasses import dataclass, field
from typing import Dict, Optional


# Used by: `build_config_objects()`, `ConfigLoader`, `ProfileHashBook`; the tests also use it.
# Path: engine/application/assembly/helpers/build_config_objects.py, engine/application/services/files/config_loader.py,
# engine/domain/operations/assembly/profile_hash_book.py
# Used for: Everything the agent is made of, read once at start: one dictionary per kind of file, as the files are (raw on purpose).
@dataclass(frozen=True)
class ConfigSnapshot:
    """Everything the agent is made of, read once at start: one dictionary per kind of file, as the files are (raw on purpose).

    The data only. Reading the files through a source, the prompts and the check of `schema_version` are the work of the
    application that builds the snapshot. A file that cannot be used is kept in `errors` ("<kind>/<name>" -> what is wrong with
    it) instead of stopping the load: whoever assembles the agent decides what that means.
    """
    profiles: Dict[str, dict] = field(default_factory=dict)
    flows: Dict[str, dict] = field(default_factory=dict)
    step_defs: Dict[str, dict] = field(default_factory=dict)
    model_sets: Dict[str, dict] = field(default_factory=dict)
    state_fields: Dict[str, dict] = field(default_factory=dict)      # field name -> its entry of config/state_fields.json
    packs: Dict[str, "ConfigSnapshot"] = field(default_factory=dict)      # pack name -> that pack's own definitions (ADR-025); empty while the agent is read from `resources/`
    errors: Dict[str, str] = field(default_factory=dict)

    def has_errors(self) -> bool:
        return bool(self.errors)

    def first_error(self) -> Optional[str]:
        """What is wrong with the first file that cannot be used, or None when every file is good."""
        return next(
            iter(self.errors.values()),
            None,
        )
