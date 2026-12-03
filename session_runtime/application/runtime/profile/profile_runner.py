from typing import Any, List, Mapping, Optional

from session_runtime.application.selector.flow_builder import FlowBuilder
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.selector.state_inputs import StateInputs
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_result import FlowResult
from session_runtime.domain.base_objects.session_objects.flow_run.entities.paused_run import PausedRun
from engine.domain.base_objects.llm.request.message.message import Message


# Used by: `profile_runner()`, `new_profile_runner()`, `ProfileRuns`, `ConfigurationSelector`; the tests also use it.
# Path: composition_root/containers/session_runtime/services_container.py, composition_root/dependencies/session_runtime/profile_dependencies.py,
# scripts/run_profile.py, session_runtime/application/selector/configuration_selector.py
# Used for: Runs one message through the flow of ONE profile.
class ProfileRunner:
    """Runs one message through the flow of ONE profile. The profile says which flow, which models and which tools; the service does not choose between flows: the client asks a
    profile and chains them itself (PR-005 section 2). A run that stopped to ask the user is resumed by the next message of a profile that runs the same flow
    (`Profile.check_waiting_run`). It holds no per-message state: the metrics of the message are an argument, and a new runner of the flow is built for each message.
    It was `ProfileRunner` of `runtime/profile/runner.py`; `servers_of` moved to `inspection/`."""

    _config: AgentConfiguration
    _flows: FlowBuilder
    _state_inputs: StateInputs

    def __init__(self, config: AgentConfiguration, flows: FlowBuilder, state_inputs: StateInputs) -> None:
        self._config = config
        self._flows = flows
        self._state_inputs = state_inputs

    def run(self, profile_name: str, message: str, history: Optional[List[Message]], paused: Optional[PausedRun], metrics: MessageMetrics,
            speak_movements: bool = True, inputs: Optional[Mapping[str, Any]] = None, trace: Optional[FlowTrace] = None) -> FlowResult:
        """The result of the last step of the profile's flow (`result.flow` says which flow ran). `inputs` are the values of state fields the client sent, already checked and
        read. `speak_movements` is the client's setting for this message. Raises `UnknownProfile` (no such profile, or it was disabled) and `ProfileMismatch` (the waiting
        run belongs to another flow)."""
        profile = self._config.profile(profile_name)
        runner = self._flows.build(profile, metrics, trace)
        history = list(history or [])

        if paused is not None:
            profile.check_waiting_run(paused.flow)
            self._state_inputs.announce_movements(paused.state, speak_movements)
            return runner.run(message, history, paused)

        state = runner.new_state(message, history)
        self._state_inputs.apply(profile, state, inputs or {})
        self._state_inputs.announce_movements(state, speak_movements)
        return runner.run(message, history, None, state)
