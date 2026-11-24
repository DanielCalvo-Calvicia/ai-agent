import re
from typing import Optional

from shared_logging import get_logger

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from session_runtime.domain.base_objects.session_objects.profile_access.helpers.decide_access import decide_access
from engine.domain.base_objects.profile.profile import Profile
from session_runtime.domain.base_objects.session_objects.profile_access.value_objects.access_reason import AccessReason
from engine.domain.base_objects.profile.value_objects.profile_name import DEFAULT_PROFILE, ProfileName

logger = get_logger(__name__)

_SAFE_NAME = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


# Used by: `MessageService`, `ApplicationServices`; the tests also use it.
# Path: session_runtime/application/runtime/session/message_service.py, composition_root/application_services.py
# Used for: Which profile a request may run: the one it names, or `default` when it names none (no token needed), if its token is right (`decide_access` of the
# domain, which compares the SHA-256 in constant time).
class ProfileGate:
    """Which profile a request may run: the one it names, or `default` when it names none (no token needed), if its token is right (`decide_access` of the domain, which compares
    the SHA-256 in constant time). An unknown profile, a disabled one, a name that is not a profile name, a missing token and a wrong token are the SAME refusal for the client, so
    it cannot find out which profiles exist; the reason is only in the log, and the log never holds the token (and a name that could hold anything is not logged)."""

    _config: AgentConfiguration

    def __init__(self, config: AgentConfiguration) -> None:
        self._config = config

    def profile_for(self, request: MessageReceivedRequestDTO) -> Optional[Profile]:
        """The profile the request may run, or None."""
        if request.profile is None:
            return self._config.profiles.get(DEFAULT_PROFILE)
        try:
            name = ProfileName(request.profile)
        except InvalidValue:
            logger.warning(
                "Profile refused",
                profile="<not a name>",
                reason=AccessReason.UNKNOWN_OR_DISABLED_PROFILE.value,
            )
            return None
        profile = self._config.profiles.get(name.value)
        decision = decide_access(name, profile, request.token)
        if not decision.allowed:
            logged_name = "<not a name>"
            if _SAFE_NAME.match(name.value):
                logged_name = name.value
            logger.warning("Profile refused", profile=logged_name, reason=decision.reason.value)
            return None
        return profile
