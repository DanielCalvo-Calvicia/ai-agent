from abc import ABC, abstractmethod

from engine.application.dtos.outbound.usage import CallDetails, MessageEnd, RequestRecord, ToolCallRecord


# Used by: `UsageReport`, `UsageAdapter`.
# Path: engine/application/services/usage/usage_report.py, engine/infrastructure/inbound/session_runtime_link/routes/usage_adapter.py
# Used for: What the engine offers to record usage: one LLM call and one tool call of a message.
class UsagePort(ABC):
    """What the engine offers to record usage: one LLM call and one tool call of a message. Recording is optional and never raises. The records are the shared kernel of
    the engine (`engine/domain`), which the runtime may import."""

    @abstractmethod
    def report_request(self, record: RequestRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        raise NotImplementedError

    @abstractmethod
    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        raise NotImplementedError

    @abstractmethod
    def report_message_end(self, end: MessageEnd, trace_id: str, session_id: str) -> None:
        """One message ended: its outcome, its final reply and every call it made."""
        raise NotImplementedError
