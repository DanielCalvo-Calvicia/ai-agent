from dataclasses import dataclass

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_id import PauseId


# Used by: `MessageService`, `Session`; the tests also use it.
# Path: session_runtime/application/runtime/session/message_service.py, session_runtime/domain/base_objects/session_objects/session/session.py
# Used for: A question a session is waiting an answer to: the run that stopped, the id of the question and the profile that asked it.
@dataclass(frozen=True)
class Pause:
    """A question a session is waiting an answer to: the run that stopped, the id of the question and the profile that asked it.

    The old session kept these as three loose fields (`paused`, `pause_id`, `paused_profile`) that were always set and cleared together; one object cannot
    be half set. The answer must carry the `pause_id` and name the same profile. It holds the user's words (in the run): never logged.
    """
    run: PausedRun
    pause_id: PauseId
    profile: ProfileName

    def __post_init__(self) -> None:
        if not isinstance(self.run, PausedRun):
            raise InvalidValue("A pause needs the PausedRun that stopped.")
        if not isinstance(self.pause_id, PauseId):
            raise InvalidValue("A pause needs a PauseId.")
        if not isinstance(self.profile, ProfileName):
            raise InvalidValue("A pause needs the ProfileName that asked.")
