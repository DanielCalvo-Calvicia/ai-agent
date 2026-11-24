from dataclasses import dataclass
from typing import Optional

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_refusal import PauseRefusal


# Used by: `resolve_waiting_question()`, `Session`; the tests also use it.
# Path: session_runtime/application/runtime/flow/helpers/resolve_waiting_question.py, session_runtime/domain/base_objects/session_objects/session/session.py
# Used for: What a message does to the question that is waiting: it answers it (`run` is the run to resume), it throws it away (`discarded`), it is refused
# (`refusal`), or nothing was waiting and nothing happens (all empty).
@dataclass(frozen=True)
class PauseResolution:
    """What a message does to the question that is waiting: it answers it (`run` is the run to resume), it throws it away (`discarded`), it is refused
    (`refusal`), or nothing was waiting and nothing happens (all empty).

    A refusal or a discard never resumes a run.
    """
    run: Optional[PausedRun] = None
    discarded: bool = False
    refusal: Optional[PauseRefusal] = None

    def __post_init__(self) -> None:
        if not isinstance(self.discarded, bool):
            raise InvalidValue(f"discarded must be true or false, not {self.discarded!r}.")
        if self.refusal is not None and not isinstance(self.refusal, PauseRefusal):
            raise InvalidValue(f"A refusal must be a PauseRefusal, not {self.refusal!r}.")
        if (self.refusal is not None or self.discarded) and self.run is not None:
            raise InvalidValue("A message that is refused or that discards the question does not resume it.")
        if self.refusal is not None and self.discarded:
            raise InvalidValue("A message that is refused does not discard the question: it stays waiting.")
