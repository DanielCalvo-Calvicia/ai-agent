from shared_logging import get_logger

from session_runtime.application.runtime.steps.code.code_step_context import CodeStepContext
from engine.domain.base_objects._shared.errors.config_error import ConfigError
from session_runtime.domain.base_objects.session_objects.flow_run.entities.expression_flow_state import ExpressionFlowState
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState
from session_runtime.domain.operations.gesture.build_gesture import build_gesture
from session_runtime.domain.operations.movement.refuse_movements import refusal_for
from session_runtime.domain.base_objects.session_objects.movement.value_objects.movement_limits import MovementLimits
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.ports.outbound.random_port import RandomPort

logger = get_logger(__name__)


# Used by: `code_steps`; the tests also use it.
# Path: session_runtime/application/runtime/steps/code/helpers/code_steps.py
# Used for: Makes the arm gesture that goes with a spoken reply, from the emotion the reader found.
class GestureBuilder:
    """Makes the arm gesture that goes with a spoken reply, from the emotion the reader found. Plain code, no model: the movements are random, shaped by the emotion
    (`operations/gesture`), and the generator comes from the random port (seeded when `AI_AGENT_EXPRESSION_SEED` says so). The rule that checks a movement sequence
    checks the result as a safety net; a gesture it refuses is dropped, never sent (the reply is spoken anyway)."""

    _random: RandomPort
    _speech: RuntimeSettings
    _limits: MovementLimits

    def __init__(self, context: CodeStepContext) -> None:
        if context.random is None:
            raise ConfigError("the gesture builder needs the random port")
        self._random = context.random
        self._speech = context.settings
        self._limits = context.limits

    def run(self, state: FlowState) -> None:
        state = ExpressionFlowState.cast(state)
        gesture = build_gesture(
            state.emotion,
            state.intensity,
            state.improvised,
            state.speech_seconds,
            self._random.generator(self._speech.gesture_seed()),
            self._limits,
        )
        movements = list(gesture.movements)
        reason = refusal_for(movements, self._limits)
        if reason:
            logger.warning(
                "The gesture was refused by the validator and is dropped",
                reason=reason,
                movements=len(movements),
            )
            movements = []
        state.movements = movements
