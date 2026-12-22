from typing import Any, Callable, Dict, List, Mapping, Optional

from session_runtime.application.dtos.inbound.dashboard.dashboard_view_dto import DashboardViewDTO
from session_runtime.application.dtos.outbound.configuration.configuration_overview_dto import ConfigurationOverviewDTO
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.ports.inbound.dashboard_reader_port import DashboardReaderPort
from session_runtime.application.ports.outbound.activity_store_port import ActivityStorePort
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.configuration_overview_port import ConfigurationOverviewPort
from session_runtime.application.ports.outbound.configuration_port import ConfigurationPort
from session_runtime.application.ports.outbound.open_sessions_port import OpenSessionsPort
from session_runtime.application.ports.outbound.prices_port import PricesPort
from session_runtime.application.ports.outbound.resource_port import ResourcePort
from session_runtime.application.runtime.dashboard.helpers.declaration_views import flows_view, profiles_view, steps_view
from session_runtime.application.selector.helpers.pack_view import pack_view_of
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from session_runtime.application.runtime.dashboard.helpers.mcp_views import mcp_view
from session_runtime.application.runtime.dashboard.helpers.model_views import models_view
from session_runtime.application.runtime.dashboard.helpers.prompt_views import prompts_view
from session_runtime.application.runtime.dashboard.helpers.schema_views import schemas_view
from session_runtime.application.runtime.dashboard.helpers.system_views import configuration_view, sessions_view
from session_runtime.application.runtime.llm.schemas.answer_schema import AnswerSchema
from session_runtime.application.runtime.llm.schemas.schema_loader import SchemaLoader
from session_runtime.application.runtime.llm.system_prompt_builder import CAPABILITIES_FILE, GENERIC_PROMPT_FILE, SystemPromptBuilder
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings

VIEWS = (
    "sessions",
    "profiles",
    "flows",
    "steps",
    "models",
    "prompts",
    "schemas",
    "mcp",
    "configuration",
    "usage",
)
BUDGET_FILE = "config/budget.json"
VIEWS_WITH_ENTRIES = ("profiles", "flows", "steps")


# Used by: `new_dashboard_reader()`.
# Path: composition_root/dependencies/session_runtime/dashboard_dependencies.py
# Used for: What the dashboard shows (ADR-023, T-13.6): everything the service is configured with and has running, read-only and as plain JSON-ready data, one
# view by name.
class DashboardService(DashboardReaderPort):
    """What the dashboard shows (ADR-023, T-13.6): everything the service is configured with and has running, read-only and as plain JSON-ready data, one view by name. It reads the
    CURRENT configuration snapshot (a run that is going keeps its own), the sessions that are open, what the activity store counted, the prompt files and the prices; it changes
    nothing. **It shows no key, no address, no `inputs` value, no email and no word of a user's message.** A profile shows its file as it is, including the development `token` and its `token_sha256`, which only check that the profile asked is the profile that runs. It is built only when the dashboard switch is on."""

    _configuration: ConfigurationPort
    _overview: ConfigurationOverviewPort
    _sessions_port: OpenSessionsPort
    _activity: ActivityStorePort
    _resources: ResourcePort
    _clock: ClockPort
    _prices: PricesPort
    _settings: RuntimeSettings
    _internal: Mapping[str, Any]
    _views: Dict[str, Callable[[ConfigurationSnapshotDTO, ConfigurationOverviewDTO], Any]]

    def __init__(self, configuration: ConfigurationPort, overview: ConfigurationOverviewPort, sessions: OpenSessionsPort, activity: ActivityStorePort, resources: ResourcePort,
                 clock: ClockPort, prices: PricesPort, settings: RuntimeSettings, internal: Mapping[str, Any]) -> None:
        self._configuration = configuration
        self._overview = overview
        self._sessions_port = sessions
        self._activity = activity
        self._resources = resources
        self._clock = clock
        self._prices = prices
        self._settings = settings
        self._internal = internal
        self._views = {
            "sessions": self._sessions,
            "profiles": self._profiles,
            "flows": self._flows,
            "steps": self._steps,
            "models": self._models,
            "prompts": self._prompts,
            "schemas": self._schemas,
            "mcp": self._mcp,
            "configuration": self._configuration_state,
            "usage": self._usage,
        }

    def read_view(self, view: str, name: Optional[str]) -> DashboardViewDTO:
        builder = self._views.get(view)
        if builder is None:
            return DashboardViewDTO(
                view=view,
                found=False,
                message="No such view. The views are: " + ", ".join(VIEWS) + ".",
            )
        content = builder(
            self._configuration.current(),
            self._overview.overview(),
        )
        if name is None:
            return DashboardViewDTO(view=view, found=True, content=content)
        if view not in VIEWS_WITH_ENTRIES:
            return DashboardViewDTO(
                view=view,
                found=False,
                message="This view has no entries by name.",
            )
        for entry in content:
            if entry["name"] == name:
                return DashboardViewDTO(view=view, found=True, content=entry)
        return DashboardViewDTO(view=view, found=False, message="No such entry.")

    def preview_prompt(self, profile: str, step: str) -> DashboardViewDTO:
        """The final SYSTEM prompt a step of a profile would send (the generic rules, what the robot can do, the date, the step's prompt with what the profile does to it): **no
        user data**, no message."""
        snapshot = self._configuration.current()
        resources = self._resources
        shown_profile = profile
        if snapshot.packs:
            try:
                public = ProfileName(profile)
                pack_name = public.pack.value
                profile = public.local.value
            except InvalidValue:
                return DashboardViewDTO(
                    view="prompt_preview",
                    found=False,
                    message="No such profile.",
                )
            if pack_name not in snapshot.packs:
                return DashboardViewDTO(
                    view="prompt_preview",
                    found=False,
                    message="No such profile.",
                )
            snapshot = pack_view_of(
                snapshot,
                pack_name,
            )
            resources = self._resources.for_pack(pack_name)
        configuration = snapshot.configuration
        if profile not in configuration.profiles:
            return DashboardViewDTO(view="prompt_preview", found=False, message="No such profile.")
        declared = configuration.steps.get(step)
        if declared is None or declared.prompt is None:
            return DashboardViewDTO(
                view="prompt_preview",
                found=False,
                message="No such step, or it has no prompt.",
            )
        prompt = configuration.step_prompts.get(step)
        step_text = None
        if prompt is not None:
            step_text = prompt.text
        override = snapshot.prompt_overrides.get(profile, {}).get(step)
        message = SystemPromptBuilder(
            resources,
            self._clock,
        ).build(
            declared.prompt.file,
            step_text,
            override,
        )
        return DashboardViewDTO(
            view="prompt_preview",
            found=True,
            content={
                "profile": shown_profile,
                "step": step,
                "prompt_file": declared.prompt.file,
                "changed_by_profile": override is not None,
                "prompt": message.content.value,
            },
        )

    # ---- the views --------------------------------------------------------------------------------------------------------------------------

    def _sessions(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> List[Dict[str, Any]]:
        return sessions_view(
            self._sessions_port.open_sessions(),
            self._activity.sessions(),
        )

    def _profiles(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> List[Dict[str, Any]]:
        if snapshot.packs:
            return self._entries_of_packs(
                snapshot,
                "profiles",
                "-",
            )
        return profiles_view(snapshot, overview.disabled_profiles)

    def _flows(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> List[Dict[str, Any]]:
        if snapshot.packs:
            return self._entries_of_packs(
                snapshot,
                "flows",
                "/",
            )
        return flows_view(snapshot)

    def _steps(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> List[Dict[str, Any]]:
        if snapshot.packs:
            return self._entries_of_packs(
                snapshot,
                "steps",
                "/",
            )
        return steps_view(snapshot)

    def _entries_of_packs(self, snapshot: ConfigurationSnapshotDTO, kind: str, separator: str) -> List[Dict[str, Any]]:
        """The entries of a view of every pack as one list (ADR-025): each with its `pack`, and its `name` written `<pack>-<name>` for a profile (what a client sends) and
        `<pack>/<name>` for a flow or a step (a name is local to its pack); the name inside the pack stays as `local_name`."""
        entries: List[Dict[str, Any]] = []
        for pack_name in sorted(snapshot.packs):
            view = pack_view_of(
                snapshot,
                pack_name,
            )
            rows: List[Dict[str, Any]] = []
            if kind == "profiles":
                rows = profiles_view(
                    view,
                    (),
                )
            elif kind == "flows":
                rows = flows_view(view)
            else:
                rows = steps_view(view)
            for row in rows:
                entry = dict(row)
                entry["pack"] = pack_name
                entry["local_name"] = row["name"]
                entry["name"] = f"{pack_name}{separator}{row['name']}"
                entries.append(entry)
        return entries

    def _by_pack(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO, build: Callable[[
        ConfigurationSnapshotDTO,
        ConfigurationOverviewDTO,
    ], Any]) -> Dict[str, Any]:
        """A view that is not a list, built for each pack on its own: `{"by_pack": {<pack>: <the view of that pack>}}` (the pages that read it learn about packs in T-15.9)."""
        by_pack: Dict[str, Any] = {}
        for pack_name in sorted(snapshot.packs):
            by_pack[pack_name] = build(
                pack_view_of(
                    snapshot,
                    pack_name,
                ),
                overview,
            )
        return {"by_pack": by_pack}

    def _models(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Dict[str, Any]:
        if snapshot.packs:
            return self._by_pack(
                snapshot,
                overview,
                self._models_of_one,
            )
        return self._models_of_one(snapshot, overview)

    def _models_of_one(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Dict[str, Any]:
        budget: Mapping[str, Any] = {}
        try:
            budget = self._resources.read_json(BUDGET_FILE)
        except Exception:
            budget = {}
        return models_view(
            snapshot,
            self._prices.price_list(),
            budget,
            {
                "max_attempts": self._settings.max_attempts(),
                "retry_wait_seconds": self._settings.retry_wait_seconds(),
                "wait_doubles_up_to_times": 8,
            },
        )

    def _prompts(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Dict[str, Any]:
        if snapshot.packs:
            return self._by_pack_with_files(
                snapshot,
                overview,
                "prompts",
            )
        return prompts_view(
            snapshot,
            self._resources.read_text(GENERIC_PROMPT_FILE),
            self._resources.read_text(CAPABILITIES_FILE),
        )

    def _schemas(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Dict[str, Any]:
        if snapshot.packs:
            return self._by_pack_with_files(
                snapshot,
                overview,
                "schemas",
            )
        server_names = []
        for server in overview.mcp_servers:
            server_names.append(server.name)
        return schemas_view(
            snapshot,
            AnswerSchema(SchemaLoader(self._resources)),
            server_names,
        )

    def _by_pack_with_files(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO, kind: str) -> Dict[str, Any]:
        """The prompts or the schemas view of each pack, read from the files of that pack (ADR-025)."""
        server_names = []
        for server in overview.mcp_servers:
            server_names.append(server.name)
        by_pack: Dict[str, Any] = {}
        for pack_name in sorted(snapshot.packs):
            view = pack_view_of(
                snapshot,
                pack_name,
            )
            files = self._resources.for_pack(pack_name)
            if kind == "prompts":
                by_pack[pack_name] = prompts_view(
                    view,
                    files.read_text(GENERIC_PROMPT_FILE),
                    files.read_text(CAPABILITIES_FILE),
                )
            else:
                by_pack[pack_name] = schemas_view(
                    view,
                    AnswerSchema(SchemaLoader(files)),
                    server_names,
                )
        return {"by_pack": by_pack}

    def _mcp(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Dict[str, Any]:
        return mcp_view(snapshot, overview)

    def _configuration_state(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Dict[str, Any]:
        state = self._configuration_of_service(snapshot, overview)
        if snapshot.packs:
            running: List[str] = []
            for pack_name in sorted(snapshot.packs):
                for local_name in snapshot.packs[pack_name].configuration.profiles:
                    running.append(f"{pack_name}-{local_name}")
            state["profiles_running"] = sorted(running)
            state["packs"] = sorted(snapshot.packs)
        return state

    def _configuration_of_service(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Dict[str, Any]:
        return configuration_view(
            snapshot,
            overview,
            {
                "history_turns": self._settings.history_limit().turns,
                "max_attempts": self._settings.max_attempts(),
                "retry_wait_seconds": self._settings.retry_wait_seconds(),
                "parallel_actions": self._settings.parallel_actions(),
                "max_mcp_calls_per_message": self._settings.max_mcp_calls(),
                "speech_chars_per_second": self._settings.speech_rate().chars_per_second,
                "gesture_seed_set": self._settings.gesture_seed() is not None,
            },
            self._internal,
        )

    def _usage(self, snapshot: ConfigurationSnapshotDTO, overview: ConfigurationOverviewDTO) -> Mapping[str, Any]:
        return self._activity.usage()
