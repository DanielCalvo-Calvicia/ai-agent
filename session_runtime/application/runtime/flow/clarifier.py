from session_runtime.application.runtime.llm.recording_model_caller import RecordingModelCaller
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from session_runtime.application.runtime.llm.request_builder import RequestBuilder
from session_runtime.application.runtime.messages.messages import DEFAULT_CLARIFICATION
from session_runtime.domain.operations.prompting.clarification_prompt import ClarificationPrompt
from session_runtime.domain.base_objects.session_objects.flow_run.entities.flow_state import FlowState


# Used by: `FlowBuilder`, `PauseMaker`.
# Path: session_runtime/application/selector/flow_builder.py, session_runtime/application/runtime/flow/pause_maker.py
# Used for: When a flow must pause, turns what the user must give (`FlowState.items_to_ask`) into one short, clear message for them.
class Clarifier:
    """When a flow must pause, turns what the user must give (`FlowState.items_to_ask`) into one short, clear message for them. Nothing to ask gives the default message
    without a call. The request is built by `RequestBuilder.for_text` (its system prompt is the constant of `ClarificationPrompt`, not the generic rules) and sent
    by the same `RecordingModelCaller` as every step, with the models the profile chose for `user_clarification` and the fallback after a lack of capacity."""

    _chooser: ModelChooser
    _builder: RequestBuilder
    _caller: RecordingModelCaller
    _flow_name: str

    def __init__(self, chooser: ModelChooser, builder: RequestBuilder, caller: RecordingModelCaller, flow_name: str) -> None:
        self._chooser = chooser
        self._builder = builder
        self._caller = caller
        self._flow_name = flow_name

    def ask(self, state: FlowState) -> str:
        items = state.items_to_ask()
        if not items:
            return DEFAULT_CLARIFICATION
        models = self._chooser.models_for(
            self._flow_name,
            ClarificationPrompt.STEP_NAME,
            ClarificationPrompt.default_models(),
        )
        request = self._builder.for_text(
            ClarificationPrompt.intent(),
            models.first,
            ClarificationPrompt.SYSTEM_PROMPT,
            ClarificationPrompt.user_message(items),
            ClarificationPrompt.TEMPERATURE,
            ClarificationPrompt.MAX_TOKENS,
        )
        response = self._caller.send(
            request,
            ClarificationPrompt.STEP_NAME,
            ClarificationPrompt.STEP_ID,
            models.first,
            models.fallbacks,
        )
        return response.text or ""
