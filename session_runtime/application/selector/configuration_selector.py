from typing import Dict, Optional, Sequence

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
    _runners: Dict[int, ProfileRunner]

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
        profile = ProfileGate(snapshot.configuration).profile_for(request)
        if profile is None:
            return None
        return Selection(profile, snapshot.version)

    def runner_for(self, snapshot: ConfigurationSnapshotDTO) -> ProfileRunner:
        """The runner of the flows of that snapshot."""
        runner = self._runners.get(snapshot.version)
        if runner is None:
            runner = ProfileRunner(
                snapshot.configuration,
                FlowBuilder(
                    snapshot.configuration,
                    self._model,
                    self._tools,
                    self._server_names,
                    self._resources,
                    self._clock,
                    self._activity,
                    self._settings,
                    self._random,
                    snapshot.prompt_overrides,
                ),
                StateInputs(self._settings),
            )
            self._runners[snapshot.version] = runner
            while len(self._runners) > MAX_RUNNERS_KEPT:
                del self._runners[min(self._runners)]
        return runner

    @staticmethod
    def hash_of(snapshot: ConfigurationSnapshotDTO, profile_name: str) -> str:
        """The hash of a profile of that snapshot (every metric and trace carries it)."""
        return snapshot.profile_hashes.get(profile_name) or NO_HASH
