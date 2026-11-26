from typing import Any, Dict, Mapping

from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects._shared.errors.invalid_value import InvalidValue
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.motion_flow_state import MotionFlowState
from session_runtime.domain.base_objects.default_response.response import Response
from engine.domain.base_objects.profile.profile import Profile
from engine.domain.base_objects.profile.value_objects.input_needs import InputNeeds


# Used by: `new_profile_runner()`, `ProfileRunner`, `ConfigurationSelector`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/profile_dependencies.py, session_runtime/application/runtime/profile/profile_runner.py,
# session_runtime/application/selector/configuration_selector.py
# Used for: What a new run starts with besides the user's message: the fields the profile fills itself (`initial_state` of its file, Q13-7 A: it was checked and
# never applied) and the checked `inputs` of the request, which win over it.
class StateInputs:
    """What a new run starts with besides the user's message: the fields the profile fills itself (`initial_state` of its file, Q13-7 A: it was checked and never applied)
    and the checked `inputs` of the request, which win over it. A client's input is DATA: it fills a field of the state and is never added to a prompt as text. The speech
    length of a gesture whose request carries a `reply` and no length is worked out from the reply with the speech rate of the settings (the rate is a variable, so the
    domain does not do it). It was `_apply_inputs` of the old runner."""

    _speech: RuntimeSettings

    def __init__(self, speech: RuntimeSettings) -> None:
        self._speech = speech

    def initial_values(self, profile: Profile) -> Dict[str, Any]:
        """The values of the profile's `initial_state` as the state takes them: the structured parts read like a model's answer, the plain ones checked. A value a file cannot
        give (a field that is neither) is a mistake of the configuration."""
        raw = dict(profile.initial_state)
        values: Dict[str, Any] = {}
        sections = {}
        for name, field_value in raw.items():
            if InputNeeds.is_structured(name):
                sections[name] = field_value
        try:
            if sections:
                response = Response.from_sections(sections)
                for name in sections:
                    values[name] = getattr(response, name)
                    if values[name] is None:
                        raise InvalidValue(f"{name} is not valid")
            for name, field_value in raw.items():
                if name not in sections:
                    InputNeeds.check_plain(name, field_value)
                    values[name] = field_value
        except ValueError as error:
            raise ConfigError(f"profiles/{profile.name.value}.json: initial_state: {type(error).__name__}: the value of the initial state is not valid") from None
        return values

    def apply(self, profile: Profile, state: FlowState, inputs: Mapping[str, Any]) -> None:
        """Puts the initial state and then the inputs in a new state. `inputs` are already checked and read (domain objects and plain values)."""
        values = {**self.initial_values(profile), **dict(inputs)}
        try:
            state.take_inputs(values)
        except InvalidValue as error:
            raise ConfigError(f"profiles/{profile.name.value}.json: {error}") from None
        if isinstance(
            state,
            ExpressionFlowState,
        ) and "reply" in values and "speech_seconds" not in values:
            state.speech_seconds = self._speech.speech_rate().seconds_for(state.reply)

    @staticmethod
    def announce_movements(state: FlowState, speak_movements: bool) -> None:
        """The client's setting of THIS message: whether a movement that goes ahead is said out loud. It is not the setting of the message that paused a run."""
        if isinstance(state, MotionFlowState):
            state.speak_movements = speak_movements
