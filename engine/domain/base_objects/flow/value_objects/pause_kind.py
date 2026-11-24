from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `PauseMaker`, `PausedRun`, `Check`; the tests also use it.
# Path: application/engine/flow/pause_maker.py, domain/base_objects/flow/entities/paused_run.py, domain/base_objects/flow/value_objects/answer_check.py
# Used for: What a run that stopped asked the user: for information (`input`), or for a yes or a no before it runs something (`confirmation`).
class PauseKind(ValueEnum):
    """What a run that stopped asked the user: for information (`input`), or for a yes or a no before it runs something (`confirmation`)."""
    INPUT = "input"
    CONFIRMATION = "confirmation"
