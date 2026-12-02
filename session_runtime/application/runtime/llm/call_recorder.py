from typing import Optional

from engine.domain.base_objects.llm.request.request import Request
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.runtime.metrics.helpers.reported_texts import reported_input_text, reported_output_text


# Used by: `RecordingModelCaller`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/selector/flow_builder.py
# Used for: After an answer, the record of the call in the metrics of the message: the step, the model that answered, the tokens, the cost, the duration and the
# texts the usage report shows.
class CallRecorder:
    """After an answer, the record of the call in the metrics of the message: the step, the model that answered, the tokens, the cost, the duration and the texts the
    usage report shows. A response with no token usage is skipped silently (as before). It gives back the record it made (the trace shows the same tokens and cost), or None."""

    _metrics: MessageMetrics

    def __init__(self, metrics: MessageMetrics) -> None:
        self._metrics = metrics

    def record(self, response: Response, step_name: str, phase_id: int, model: SelectedModel, action_id: Optional[str], request: Optional[Request],
               started_ns: Optional[int], ended_ns: Optional[int], duration_ms: Optional[int]) -> Optional[RequestRecord]:
        usage = response.tokens_usage
        if usage is None:
            return None
        return self._metrics.record_request(
            phase_id,
            step_name,
            model.id,
            usage.prompt_tokens,
            usage.completion_tokens,
            usage.total_tokens,
            action_id=action_id,
            input_text=reported_input_text(request),
            output_text=reported_output_text(response),
            started_ns=started_ns,
            ended_ns=ended_ns,
            duration_ms=duration_ms,
        )
