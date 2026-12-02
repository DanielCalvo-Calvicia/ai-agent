from enum import Enum


# Used by: `FlowRunner`, `StepAttempts`, `RecordingModelCaller`, `MessageService`, `FlowTrace`, `TracingModelObserver`, `TracingTools`; the tests also use it.
# Path: session_runtime/application/runtime/flow/flow_runner.py, session_runtime/application/runtime/flow/step_attempts.py,
# session_runtime/application/runtime/llm/recording_model_caller.py, session_runtime/application/runtime/session/message_service.py,
# session_runtime/application/runtime/trace/flow_trace.py, session_runtime/application/runtime/trace/tracing_model_observer.py,
# session_runtime/application/runtime/trace/tracing_tools.py
# Used for: The closed list of the types of event of the trace of a message (PR-007 section 2.5).
class TraceEventType(str, Enum):
    """The closed list of the types of event of the trace of a message (PR-007 section 2.5). The value is what is written in the event; a new type is added here first."""
    MESSAGE_ACCEPTED = "message_accepted"
    STEP_STARTED = "step_started"
    STEP_SKIPPED = "step_skipped"
    PROMPT_BUILT = "prompt_built"
    MODEL_CALL_STARTED = "model_call_started"
    MODEL_CALL_ENDED = "model_call_ended"
    MODEL_RETRY = "model_retry"
    MODEL_FALLBACK = "model_fallback"
    TOOL_CALL_STARTED = "tool_call_started"
    TOOL_CALL_ENDED = "tool_call_ended"
    STEP_ATTEMPT = "step_attempt"
    STEP_STATE_WRITTEN = "step_state_written"
    STEP_ENDED = "step_ended"
    FLOW_STOPPED = "flow_stopped"
    RESPONSE_BUILT = "response_built"
    MESSAGE_ENDED = "message_ended"
    TRACE_TRUNCATED = "trace_truncated"
