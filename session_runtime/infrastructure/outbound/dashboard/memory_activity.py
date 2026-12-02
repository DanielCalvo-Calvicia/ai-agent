import threading
from typing import Any, Dict, Mapping, Sequence

from session_runtime.application.ports.outbound.activity_port import ActivityPort
from session_runtime.application.ports.outbound.activity_store_port import ActivityStorePort
from session_runtime.application.ports.outbound.clock_port import ClockPort


def _empty_totals() -> Dict[str, Any]:
    return {
        "calls": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "cost_usd": None,
    }


def _add_tokens(totals: Dict[str, Any], call: Mapping[str, Any]) -> None:
    totals["prompt_tokens"] += int(call.get("prompt_tokens") or 0)
    totals["completion_tokens"] += int(call.get("completion_tokens") or 0)
    totals["total_tokens"] += int(call.get("total_tokens") or 0)
    cost = call.get("cost_usd")
    if cost is not None:
        totals["cost_usd"] = (totals["cost_usd"] or 0.0) + float(cost)


def _add_call(totals: Dict[str, Any], call: Mapping[str, Any]) -> None:
    totals["calls"] += 1
    _add_tokens(totals, call)


# Used by: `new_activity()`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/dashboard_dependencies.py
# Used for: What the service has been doing, in memory and lost on restart, for the dashboard (ADR-023): per open session when it began, how many messages,
# which profiles and the tokens and cost of its model calls; and the totals since start ...
class MemoryActivity(ActivityPort, ActivityStorePort):
    """What the service has been doing, in memory and lost on restart, for the dashboard (ADR-023): per open session when it began, how many messages, which profiles and the tokens and
    cost of its model calls; and the totals since start by profile, flow, step and model. One lock guards it. It is built only when the dashboard switch is on, keeps no word of the
    user and no tool argument, and the sums are those of the records of the messages (`MessageMetrics`)."""

    _clock: ClockPort
    _lock: threading.Lock
    _sessions: Dict[str, Dict[str, Any]]
    _total: Dict[str, Any]
    _by: Dict[str, Dict[str, Dict[str, Any]]]

    def __init__(self, clock: ClockPort) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._sessions = {}
        self._total = _empty_totals()
        self._by = {
            "by_profile": {},
            "by_flow": {},
            "by_step": {},
            "by_model": {},
        }

    def session_started(self, session_id: str) -> None:
        with self._lock:
            self._sessions[session_id] = {
                "started_at": self._clock.now().isoformat(),
                "messages": 0,
                "failed_messages": 0,
                "profiles": [],
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "cost_usd": None,
            }

    def session_ended(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def message_finished(self, session_id: str, profile: str, flow: str, calls: Sequence[Mapping[str, Any]], failed: bool) -> None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is not None:
                session["messages"] += 1
                if failed:
                    session["failed_messages"] += 1
                if profile and profile not in session["profiles"]:
                    session["profiles"].append(profile)
            for call in calls:
                _add_call(self._total, call)
                if session is not None:
                    _add_tokens(session, call)
                self._add_to("by_profile", profile, call)
                self._add_to("by_flow", flow, call)
                self._add_to(
                    "by_step",
                    str(call.get("step") or ""),
                    call,
                )
                self._add_to(
                    "by_model",
                    str(call.get("model") or ""),
                    call,
                )

    def sessions(self) -> Mapping[str, Mapping[str, Any]]:
        with self._lock:
            copy: Dict[str, Mapping[str, Any]] = {}
            for session_id, session in self._sessions.items():
                entry = dict(session)
                entry["profiles"] = list(session["profiles"])
                copy[session_id] = entry
            return copy

    def usage(self) -> Mapping[str, Any]:
        with self._lock:
            answer: Dict[str, Any] = {"total": dict(self._total)}
            for group, members in self._by.items():
                group_copy: Dict[str, Any] = {}
                for name, totals in members.items():
                    group_copy[name] = dict(totals)
                answer[group] = group_copy
            return answer

    def _add_to(self, group: str, name: str, call: Mapping[str, Any]) -> None:
        totals = self._by[group].setdefault(
            name,
            _empty_totals(),
        )
        _add_call(totals, call)
