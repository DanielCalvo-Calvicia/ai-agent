from typing import Optional

from engine.domain.base_objects.profile.profile import Profile
from session_runtime.domain.base_objects.session_objects.profile_access.value_objects.access_decision import AccessDecision
from session_runtime.domain.base_objects.session_objects.profile_access.value_objects.access_reason import AccessReason
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from engine.domain.base_objects.profile.value_objects.token_hash import NO_HASH, TokenHash


def decide_access(name: ProfileName, profile: Optional[Profile], token: Optional[str]) -> AccessDecision:
    """May a request that asked for `name` with `token` run `profile`? `profile` is what the registry has under that name: None for an unknown or a
    disabled profile.

    `default` needs no token. The others need the right one. An unknown profile, a disabled one and a wrong token are the same refusal for the client;
    the reason is only for the log and never holds the token. The token is a check against a mistake, not access control (Q08-8).
    """
    if profile is not None and profile.token_hash is not None:
        expected = profile.token_hash
    else:
        expected = TokenHash(NO_HASH)
    matches = expected.matches(token)                                                            # always computed: same time whatever the answer
    if profile is None:
        return AccessDecision.refused(AccessReason.UNKNOWN_OR_DISABLED_PROFILE)
    if name.is_default:
        return AccessDecision.granted()
    if not token:
        return AccessDecision.refused(AccessReason.NO_TOKEN)
    if matches:
        return AccessDecision.granted()
    return AccessDecision.refused(AccessReason.WRONG_TOKEN)
