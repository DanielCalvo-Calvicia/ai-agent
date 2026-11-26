from typing import Optional, Sequence

from engine.domain.base_objects.llm.request.request import Request
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.application.runtime.llm.call_recorder import CallRecorder
from session_runtime.application.runtime.model.model_caller import ModelCaller
from session_runtime.application.ports.outbound.tools_port import ToolsPort


# Used by: `Clarifier`, `StepCaller`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/clarifier.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/selector/flow_builder.py
# Used for: A call to a model that is written down: it asks the `ModelCaller` and, when a model answers, records the call in the metrics of the message (the
# step, the model that answered, the tokens, the cost and the time).
class RecordingModelCaller:
    """A call to a model that is written down: it asks the `ModelCaller` and, when a model answers, records the call in the metrics of the message (the step, the model that answered,
    the tokens, the cost and the time). The steps and the clarification ask through this one."""

    _caller: ModelCaller
    _recorder: CallRecorder

    def __init__(self, caller: ModelCaller, recorder: CallRecorder) -> None:
        self._caller = caller
        self._recorder = recorder

    def send(self, request: Request, step_name: str, phase_id: int, model: SelectedModel, fallbacks: Sequence[SelectedModel] = (),
             action_id: Optional[str] = None, tools: Optional[ToolsPort] = None) -> Response:
        answer = self._caller.send(request, step_name, phase_id, model, fallbacks, tools)
        self._recorder.record(
            answer.response,
            step_name,
            phase_id,
            answer.answered_by,
            action_id,
            request,
            answer.started_ns,
            answer.ended_ns,
            answer.duration_ms,
        )
        return answer.response
