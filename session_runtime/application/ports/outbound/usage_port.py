from abc import ABC, abstractmethod

from engine.domain.base_objects.llm._shared.value_objects.call_details import CallDetails
from engine.domain.base_objects.llm._shared.value_objects.message_end import MessageEnd
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord


# Used by: `new_session_service()`, `MessageMetrics`, `MessageService`, `UsageLinkAdapter`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/session_dependencies.py, session_runtime/application/runtime/metrics/message_metrics.py,
# session_runtime/application/runtime/session/message_service.py, session_runtime/infrastructure/outbound/engine_link/usage_adapter.py
# Used for: What the runtime hands to the engine to record usage: one LLM call and one tool call of a message.
class UsagePort(ABC):
    """What the runtime hands to the engine to record usage: one LLM call and one tool call of a message. Recording is optional and never raises. The records are the shared
    kernel (`engine/domain`); no tool argument and no tool answer is in them."""

    @abstractmethod
    def report_request(self, record: RequestRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        raise NotImplementedError

    @abstractmethod
    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        raise NotImplementedError

    @abstractmethod
    def report_message_end(self, end: MessageEnd, trace_id: str, session_id: str) -> None:
        raise NotImplementedError
