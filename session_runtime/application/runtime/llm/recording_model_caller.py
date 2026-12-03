from typing import Any, Dict, Optional, Sequence

from engine.domain.base_objects.llm.request.request import Request
from engine.domain.base_objects.llm._shared.value_objects.selected_model import SelectedModel
from session_runtime.domain.base_objects.default_response.response import Response
from session_runtime.application.runtime.llm.call_recorder import CallRecorder
from session_runtime.application.runtime.metrics.helpers.reported_texts import reported_input_text, reported_output_text
from session_runtime.application.runtime.model.model_caller import ModelCaller
from session_runtime.application.ports.outbound.tools_port import ToolsPort
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.runtime.trace.trace_event_type import TraceEventType
from session_runtime.application.runtime.trace.tracing_model_observer import TracingModelObserver
from session_runtime.domain.operations.failure.agent_failure import AgentFailure


# Used by: `Clarifier`, `StepCaller`, `FlowBuilder`; the tests also use it.
# Path: session_runtime/application/runtime/flow/clarifier.py, session_runtime/application/runtime/llm/step_caller.py,
# session_runtime/application/selector/flow_builder.py
# Used for: A call to a model that is written down: it asks the `ModelCaller` and, when a model answers, records the call in the metrics of the message (the
# step, the model that answered, the tokens, the cost and the time).
class RecordingModelCaller:
    """A call to a model that is written down: it asks the `ModelCaller` and, when a model answers, records the call in the metrics of the message (the step, the model that answered,
    the tokens, the cost and the time). The steps and the clarification ask through this one. When the trace is on it also writes the final prompt, the start of the call, its retries
    and fallback models, and its end with the raw answer and the SAME tokens and cost the metrics recorded; with the trace off it does what it always did."""

    _caller: ModelCaller
    _recorder: CallRecorder
    _trace: FlowTrace

    def __init__(self, caller: ModelCaller, recorder: CallRecorder, trace: Optional[FlowTrace] = None) -> None:
        self._caller = caller
        self._recorder = recorder
        if trace is None:
            trace = FlowTrace.silent()
        self._trace = trace

    def send(self, request: Request, step_name: str, phase_id: int, model: SelectedModel, fallbacks: Sequence[SelectedModel] = (),
             action_id: Optional[str] = None, tools: Optional[ToolsPort] = None) -> Response:
        if not self._trace.active:
            answer = self._caller.send(request, step_name, phase_id, model, fallbacks, tools)
            self._record(answer, step_name, phase_id, action_id, request)
            return answer.response
        return self._send_traced(request, step_name, phase_id, model, fallbacks, action_id, tools)

    def _record(self, answer, step_name: str, phase_id: int, action_id: Optional[str], request: Request):
        return self._recorder.record(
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

    def _send_traced(self, request: Request, step_name: str, phase_id: int, model: SelectedModel, fallbacks: Sequence[SelectedModel], action_id: Optional[str],
                     tools: Optional[ToolsPort]) -> Response:
        node = self._trace.child_node("model")
        started = self._trace.now()
        prompt_data: Dict[str, Any] = {
            "prompt": reported_input_text(request),
            "schema_name": None,
            "schema": None,
        }
        if request.response_format is not None:
            prompt_data["schema_name"] = request.response_format.name.value
            prompt_data["schema"] = request.response_format.schema.value
        self._trace.emit(TraceEventType.PROMPT_BUILT, node, prompt_data)
        fallback_ids = []
        for fallback in fallbacks:
            fallback_ids.append(fallback.id)
        self._trace.emit(
            TraceEventType.MODEL_CALL_STARTED,
            node,
            {
                "model": model.id,
                "fallbacks": fallback_ids,
                "step": step_name,
                "action_id": action_id,
                "with_tools": tools is not None,
            },
        )
        try:
            answer = self._caller.send(
                request,
                step_name,
                phase_id,
                model,
                fallbacks,
                tools,
                TracingModelObserver(self._trace, node),
            )
        except Exception as failure:
            failure_kind = "error"
            if isinstance(failure, AgentFailure):
                failure_kind = failure.kind.value
            self._trace.emit(
                TraceEventType.MODEL_CALL_ENDED,
                node,
                {
                    "outcome": "failed",
                    "failure_kind": failure_kind,
                    "error_type": type(failure).__name__,
                    "duration_ms": self._trace.elapsed_milliseconds(started),
                },
            )
            raise
        record = self._record(answer, step_name, phase_id, action_id, request)
        ended_data: Dict[str, Any] = {
            "outcome": "ok",
            "answered_by": answer.answered_by.id,
            "fell_back": answer.answered_by.id != model.id,
            "raw_answer": reported_output_text(answer.response),
            "duration_ms": answer.duration_ms,
        }
        if record is not None:
            ended_data["prompt_tokens"] = record.prompt_tokens
            ended_data["completion_tokens"] = record.completion_tokens
            ended_data["total_tokens"] = record.total_tokens
            ended_data["request_id"] = record.request_id
            if record.cost_usd is not None:
                ended_data["cost_usd"] = float(record.cost_usd)
        self._trace.emit(TraceEventType.MODEL_CALL_ENDED, node, ended_data)
        return answer.response
