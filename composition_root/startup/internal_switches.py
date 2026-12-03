from typing import List, Tuple

from shared_logging import get_logger

from composition_root.startup.startup_errors import StartupError
from engine.application.services.settings.agent_settings import (
    INTERNAL_ADMIN_VARIABLE,
    INTERNAL_DASHBOARD_VARIABLE,
    INTERNAL_DOCS_VARIABLE,
    INTERNAL_TRACES_VARIABLE,
    AgentSettings,
)

logger = get_logger(__name__)

PRODUCTION = "production"


# Used by: `create_app()`, `dashboard_container()`, `trace_container()`; the tests also use it.
# Path: composition_root/containers/service_container.py, composition_root/containers/session_runtime/dashboard_container.py,
# composition_root/containers/session_runtime/trace_container.py
# Used for: Which groups of internal routes exist in this run (ADR-023, T-13.2).
class InternalSwitches:
    """Which groups of internal routes exist in this run (ADR-023, T-13.2). Every group is off unless its own variable is `1`; a group that holds data (admin, dashboard, traces)
    is enabled only when `AI_AGENT_ADMIN_TOKEN` is also set, because its routes need the bearer token; the docs group (`/docs`, `/redoc`, `/openapi.json`) needs no token because a browser
    cannot send one and Swagger holds no data. A switch that is on and cannot be enabled is named in a warning (names only, never a value). In production no switch may be on."""

    admin: bool
    docs: bool
    dashboard: bool
    traces: bool
    requested: Tuple[str, ...]
    without_token: Tuple[str, ...]

    def __init__(
        self,
        admin: bool,
        docs: bool,
        dashboard: bool,
        traces: bool,
        requested: Tuple[str, ...],
        without_token: Tuple[str, ...],
    ) -> None:
        self.admin = admin
        self.docs = docs
        self.dashboard = dashboard
        self.traces = traces
        self.requested = requested
        self.without_token = without_token

    @classmethod
    def from_settings(cls, settings: AgentSettings, admin_token: str) -> "InternalSwitches":
        """Reads the four switches; `admin_token` is the value of `AI_AGENT_ADMIN_TOKEN` (an empty one enables no group that holds data)."""
        has_token = bool(admin_token.strip())
        requested: List[str] = []
        without_token: List[str] = []
        enabled = {}
        groups = (
            (INTERNAL_ADMIN_VARIABLE, True),
            (INTERNAL_DOCS_VARIABLE, False),
            (INTERNAL_DASHBOARD_VARIABLE, True),
            (INTERNAL_TRACES_VARIABLE, True),
        )
        for variable, needs_token in groups:
            is_on = settings.internal_switch(variable)
            if is_on:
                requested.append(variable)
            if is_on and needs_token and not has_token:
                without_token.append(variable)
            enabled[variable] = is_on and (has_token or not needs_token)
        return cls(
            enabled[INTERNAL_ADMIN_VARIABLE],
            enabled[INTERNAL_DOCS_VARIABLE],
            enabled[INTERNAL_DASHBOARD_VARIABLE],
            enabled[INTERNAL_TRACES_VARIABLE],
            tuple(requested),
            tuple(without_token),
        )

    def refuse_in_production(self, environment: str) -> None:
        """Raises `StartupError` when the environment is production and any switch is on (the message names the switches, never a value)."""
        if environment == PRODUCTION and self.requested:
            raise StartupError(
                "The service cannot start: internal routes are switched on in production ("
                + ", ".join(self.requested)
                + "). Unset them; no deployed production environment may expose them.",
            )

    def warnings(self) -> List[Tuple[str, Tuple[str, ...]]]:
        """The warning lines of the start: one that names the switches that are on, and one that names those that were ignored for lack of a token."""
        lines: List[Tuple[str, Tuple[str, ...]]] = []
        if self.requested:
            lines.append((
                "Internal routes are switched on",
                self.requested,
            ))
        if self.without_token:
            lines.append((
                "Internal route switch ignored: AI_AGENT_ADMIN_TOKEN is not set",
                self.without_token,
            ))
        return lines

    def log(self) -> None:
        """Says the warnings at start (names only)."""
        for message, names in self.warnings():
            logger.warning(
                message,
                switches=",".join(names),
            )
