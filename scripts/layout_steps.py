"""The steps of the move of T-12 (T-12.4 to T-12.9): which of the files of the plan each step moves.

The plan itself (where every file goes) is `tests/architecture/layout_rules.py`; this module only cuts it in steps, so `check_layout.py` and `move_layout.py`
agree on what belongs to which task. A source file belongs to the step whose prefix its NEW path starts with. T-12.10 (`composition_root`) is written by hand and has no step here.
"""
from typing import Dict, List, Optional, Tuple

SOURCE_STEPS: Dict[str, Tuple[str, ...]] = {
    "T-12.4": ("engine/domain/",),
    "T-12.5": ("session_runtime/domain/",),
    "T-12.6": ("engine/application/",),
    "T-12.7": ("session_runtime/application/",),
    "T-12.8": (
        "engine/infrastructure/",
        "client_connection/",
    ),
}

RESOURCE_STEP = "T-12.9"
RESOURCE_FOLDERS = (
    "profiles",
    "flows",
    "step_defs",
    "model_sets",
    "mcps",
    "prompts",
    "schema",
    "config",
)

ALL_STEPS = tuple(SOURCE_STEPS) + (RESOURCE_STEP,)


def step_of(new_path: str) -> Optional[str]:
    """The step that moves the file whose new path is `new_path`, or None when no source step does."""
    for step, prefixes in SOURCE_STEPS.items():
        if new_path.startswith(prefixes):
            return step
    return None


def moves_of_step(places: Dict[str, str], step: str) -> List[Tuple[str, str]]:
    """The (old path, new path) pairs of a source step, sorted by old path."""
    pairs: List[Tuple[str, str]] = []
    for old_path in sorted(places):
        new_path = places[old_path]
        if step_of(new_path) == step:
            pairs.append((old_path, new_path))
    return pairs
