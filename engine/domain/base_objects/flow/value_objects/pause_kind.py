from engine.domain.base_objects._shared.value_objects.value_enum import ValueEnum


# Used by: `PauseMaker`, `PausedRun`, `Check`; the tests also use it.
# Path: session_runtime/application/runtime/flow/pause_maker.py, session_runtime/domain/base_objects/session_objects/flow_run/entities/paused_run.py,
# session_runtime/domain/base_objects/session_objects/flow_run/value_objects/answer_check.py
# Used for: What a run that stopped asked the user: for information (`input`), or for a yes or a no before it runs something (`confirmation`).
class PauseKind(ValueEnum):
    """What a run that stopped asked the user: for information (`input`), or for a yes or a no before it runs something (`confirmation`)."""
    INPUT = "input"
    CONFIRMATION = "confirmation"
