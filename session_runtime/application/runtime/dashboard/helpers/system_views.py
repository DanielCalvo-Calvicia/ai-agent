from typing import Any, Dict, List, Mapping

from session_runtime.application.dtos.outbound.configuration.configuration_overview_dto import ConfigurationOverviewDTO
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: The configuration in force: the version and when it was loaded, the fingerprint of the files, the versions kept and how many runs and pauses refer
# to each, the profiles that run and those that are disabled and why, how many ...
def configuration_view(snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO, settings: Mapping[str, Any], internal: Mapping[str, Any]) -> Dict[str, Any]:
    """The configuration in force: the version and when it was loaded, the fingerprint of the files, the versions kept and how many runs and pauses refer to each, the profiles that
    run and those that are disabled and why, how many problems the assembly found, the settings that are not secret and which internal groups are switched on (names, never a value)."""
    pinned: List[Dict[str, Any]] = []
    for version, references in overview.pinned:
        pinned.append({"version": version, "references": references})
    disabled: List[Dict[str, Any]] = []
    for name, reason in overview.disabled_profiles:
        disabled.append({"profile": name, "reason": reason})
    return {
        "version": snapshot.version,
        "loaded_at": overview.loaded_at,
        "fingerprint": overview.fingerprint,
        "kept_versions": list(overview.kept_versions),
        "pinned": pinned,
        "profiles_running": sorted(snapshot.configuration.profiles),
        "disabled_profiles": disabled,
        "problems": overview.problems,
        "settings": dict(settings),
        "internal_groups": dict(internal),
    }


# Used by: `DashboardService`.
# Path: session_runtime/application/runtime/dashboard/dashboard_service.py
# Used for: The sessions that are open, newest first: who (the user name and the name of the session, **never the email**), when it began, how many messages,
# which profiles, the tokens and the cost, and whether it waits for an answer.
def sessions_view(open_sessions: List[Mapping[str, Any]], activity: Mapping[str, Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """The sessions that are open, newest first: who (the user name and the name of the session, **never the email**), when it began, how many messages, which profiles, the tokens and
    the cost, and whether it waits for an answer."""
    sessions: List[Dict[str, Any]] = []
    for open_session in open_sessions:
        counters = activity.get(open_session["session_id"], {})
        sessions.append({
            **open_session,
            "started_at": counters.get("started_at", ""),
            "messages": counters.get("messages", 0),
            "failed_messages": counters.get("failed_messages", 0),
            "profiles": list(counters.get("profiles", [])),
            "prompt_tokens": counters.get("prompt_tokens", 0),
            "completion_tokens": counters.get("completion_tokens", 0),
            "total_tokens": counters.get("total_tokens", 0),
            "cost_usd": counters.get("cost_usd"),
        })
    sessions.sort(key=_started_at, reverse=True)
    return sessions


# Used by: `sessions_view()`.
# Path: session_runtime/application/runtime/dashboard/helpers/system_views.py
# Used for: The sort key of a session: when it began (an ISO time, so the text sorts by time).
def _started_at(session: Mapping[str, Any]) -> str:
    """The sort key of a session: when it began (an ISO time, so the text sorts by time)."""
    return str(session["started_at"])
