from domain.base_objects.profile.errors.profile_mismatch import ProfileMismatch


def check_waiting_run(profile_name: str, flow_name: str, waiting_flow: str) -> None:
    """A run that asked the user a question is resumed by the next message of a profile that runs THE SAME flow (`dynamics` and `default` share one, so
    either can take the answer). Raises ProfileMismatch otherwise."""
    if waiting_flow != flow_name:
        raise ProfileMismatch(f"the run waiting for the user belongs to the flow {waiting_flow!r}, not to profile {profile_name!r}")
