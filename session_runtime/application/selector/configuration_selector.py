from typing import Dict, Optional, Sequence, Tuple

from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from engine.domain.base_objects.profile.value_objects.profile_name import ProfileName
from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.configuration_port import ConfigurationPort
from session_runtime.application.ports.outbound.model_port import ModelPort
from session_runtime.application.ports.outbound.random_port import RandomPort
from session_runtime.application.ports.outbound.resource_port import ResourcePort
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity
from session_runtime.application.selector.flow_builder import FlowBuilder
from session_runtime.application.selector.helpers.pack_view import pack_view_of
from session_runtime.application.selector.profile_gate import ProfileGate
from session_runtime.application.selector.state_inputs import StateInputs
from session_runtime.domain.base_objects.session_objects.session.value_objects.selection import Selection

MAX_RUNNERS_KEPT = 4          # the current snapshot and the three the engine may keep besides it

NO_HASH = "0" * 64            # the hash of a profile the snapshot has none for


# Used by: `session_service()`, `new_session_service()`, `MessageService`; the tests also use it.
# Path: composition_root/containers/session_runtime/services_container.py, composition_root/dependencies/session_runtime/session_dependencies.py,
# session_runtime/application/runtime/session/message_service.py
# Used for: Gives a message what it needs from a configuration snapshot of the engine: which profile it may run (`ProfileGate`) and the runner of that profile's
# flow (`FlowBuilder`, which works out the steps, the models and the tools from ...
class ConfigurationSelector:
    """Gives a message what it needs from a configuration snapshot of the engine: which profile it may run (`ProfileGate`) and the runner of that profile's flow (`FlowBuilder`,
    which works out the steps, the models and the tools from the snapshot). A message reads the current snapshot ONCE, keeps it (`pin`) to the end of its run, and a run that
    waits for the user keeps its own snapshot until the user answers: the configuration of a flow that is executing never changes under it. A runner is built for a snapshot and kept
    while that snapshot may still be used."""

    _configuration: ConfigurationPort
    _model: ModelPort
    _tools: Optional[ToolsPort]
    _server_names: Sequence[str]
    _resources: ResourcePort
    _clock: ClockPort
    _activity: ContextToolActivity
    _settings: RuntimeSettings
    _random: RandomPort
    _runners: Dict[Tuple[int, str], ProfileRunner]

    def __init__(self, configuration: ConfigurationPort, model: ModelPort, tools: Optional[ToolsPort], server_names: Sequence[str], resources: ResourcePort,
                 clock: ClockPort, activity: ContextToolActivity, settings: RuntimeSettings, random: RandomPort) -> None:
        self._configuration = configuration
        self._model = model
        self._tools = tools
        self._server_names = list(server_names)
        self._resources = resources
        self._clock = clock
        self._activity = activity
        self._settings = settings
        self._random = random
        self._runners = {}

    def pin_current(self) -> ConfigurationSnapshotDTO:
        """The current snapshot, kept for the message that asks until it calls `release`."""
        return self._configuration.pin()

    def pin(self, version: int) -> ConfigurationSnapshotDTO:
        """One more reference to a snapshot (a pause refers to the snapshot its run began with). KeyError when that version is gone."""
        return self._configuration.pin(version)

    def release(self, version: int) -> None:
        """A message or a pause stops referring to a snapshot."""
        self._configuration.unpin(version)

    def snapshot_of(self, version: int) -> Optional[ConfigurationSnapshotDTO]:
        """The snapshot of that version while the engine keeps it, else None (a pause that refers to it is discarded)."""
        return self._configuration.snapshot(version)

    def select(self, request: MessageReceivedRequestDTO, snapshot: ConfigurationSnapshotDTO) -> Optional[Selection]:
        """The profile the request may run in that snapshot, or None (an unknown or disabled profile, a wrong token: the same refusal for all)."""
        if snapshot.packs:
            return self._select_in_packs(request, snapshot)
        profile = ProfileGate(snapshot.configuration).profile_for(request)
        if profile is None:
            return None
        return Selection(profile, snapshot.version)

    def _select_in_packs(self, request: MessageReceivedRequestDTO, snapshot: ConfigurationSnapshotDTO) -> Optional[Selection]:
        """The profile a request may run when the service runs on packs (ADR-025): the request names `<pack>-<profile>`, the profile is looked for in the configuration of that pack
        only, and the same refusal answers an unknown pack, an unknown or disabled profile, a name with no pack (the old names) and a wrong token."""
        if request.profile is None:
            return None
        try:
            public = ProfileName(request.profile)
            pack_name = public.pack.value
            local_name = public.local.value
        except InvalidValue:
            return None
        pack = snapshot.packs.get(pack_name)
        if pack is None:
            return None
        profile = ProfileGate(pack.configuration).profile_for(request, local_name)
        if profile is None:
            return None
        return Selection(
            profile,
            snapshot.version,
            pack_name,
        )

    @staticmethod
    def view_of(snapshot: ConfigurationSnapshotDTO, selection: Selection) -> ConfigurationSnapshotDTO:
        """The snapshot as the pack of the selection sees it: the configuration, the hashes and the prompt overrides of that pack with their names local to it, which is the shape
        everything under the selector reads. The snapshot itself when the service runs on the old layout. Same version, so pinning and pauses are unchanged."""
        if not selection.pack:
            return snapshot
        return pack_view_of(
            snapshot,
            selection.pack,
        )

    def runner_for(self, snapshot: ConfigurationSnapshotDTO, pack_name: str = "") -> ProfileRunner:
        """The runner of the flows of that snapshot: of the view of one pack (`view_of`) when the service runs on packs, which reads its files from the folder of that pack."""
        key = (snapshot.version, pack_name)
        runner = self._runners.get(key)
        if runner is None:
            resources = self._resources
            if pack_name:
                resources = self._resources.for_pack(pack_name)
            runner = ProfileRunner(
                snapshot.configuration,
                FlowBuilder(
                    snapshot.configuration,
                    self._model,
                    self._tools,
                    self._server_names,
                    resources,
                    self._clock,
                    self._activity,
                    self._settings,
                    self._random,
                    snapshot.prompt_overrides,
                ),
                StateInputs(self._settings),
            )
            self._runners[key] = runner
            self._forget_old_runners()
        return runner

    def _forget_old_runners(self) -> None:
        """Keeps the runners of the newest `MAX_RUNNERS_KEPT` versions (every pack of a version counts as one)."""
        versions = sorted({version for version, _ in self._runners})
        while len(versions) > MAX_RUNNERS_KEPT:
            oldest = versions.pop(0)
            for key in [key for key in self._runners if key[0] == oldest]:
                del self._runners[key]

    @staticmethod
    def hash_of(snapshot: ConfigurationSnapshotDTO, profile_name: str) -> str:
        """The hash of a profile of that snapshot (every metric and trace carries it)."""
        return snapshot.profile_hashes.get(profile_name) or NO_HASH
