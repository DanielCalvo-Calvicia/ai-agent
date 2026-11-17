from typing import Optional

from domain.base_objects.profile.value_objects.profile_name import ProfileName
from domain.base_objects.session.entities.pause import Pause
from domain.base_objects.session.value_objects.pause_id import PauseId
from domain.base_objects.session.value_objects.pause_refusal import PauseRefusal
from domain.base_objects.session.value_objects.pause_resolution import PauseResolution


def resolve_pause(waiting: Optional[Pause], request_pause_id: Optional[PauseId], profile: ProfileName, profile_named: bool) -> PauseResolution:
    """What a message does to the question that is waiting (the rule of the old `SessionService._question`).

    `waiting` is the pause of the session, `request_pause_id` the id the message carries, `profile` the profile it will run and `profile_named` whether the
    request named one (a request that names none and carries no id is a LEGACY one). The cases:

    - an id and nothing waiting, or an id that is not the waiting one -> refused, `pause_not_found`;
    - the right id and another profile -> refused, `profile_mismatch` (the run stays paused and keeps its id);
    - the right id and the same profile -> resume;
    - no id, nothing waiting -> nothing;
    - no id, a profile named -> the waiting question is discarded;
    - no id, no profile named -> resume (legacy: the message answers the question as before).
    """
    if request_pause_id is not None:
        if waiting is None or request_pause_id != waiting.pause_id:
            return PauseResolution(refusal=PauseRefusal.PAUSE_NOT_FOUND)
        if profile != waiting.profile:
            return PauseResolution(refusal=PauseRefusal.PROFILE_MISMATCH)
        return PauseResolution(run=waiting.run)
    if waiting is None:
        return PauseResolution()
    if not profile_named:
        return PauseResolution(run=waiting.run)
    return PauseResolution(discarded=True)
