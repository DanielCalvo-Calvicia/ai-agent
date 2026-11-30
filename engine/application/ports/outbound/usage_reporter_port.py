from abc import ABC, abstractmethod
from typing import Optional

from engine.application.dtos.outbound.usage import CallDetails, RequestRecord, ToolCallRecord


# Used by: `CapabilitiesContainer`, `new_usage_adapter()`, `new_usage_reporter()`, `UsageReport`, `LangfuseUsageReporter`; the tests also use it.
# Path: composition_root/containers/engine/capabilities_container.py, composition_root/dependencies/engine/session_runtime_link_dependencies.py,
# composition_root/dependencies/engine/usage_dependencies.py, engine/application/services/usage/usage_report.py,
# engine/infrastructure/outbound/usage/langfuse.py
# Used for: Receives every LLM call and every tool call of a message.
class UsageReporterPort(ABC):
    """Receives every LLM call and every tool call of a message. It must never raise."""

    @abstractmethod
    def report(self, record: RequestRecord, trace_id: str, session_id: str, details: Optional[CallDetails] = None) -> None:
        """One LLM call: the model, the tokens, and in `details` what was sent and answered."""
        raise NotImplementedError

    @abstractmethod
    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: Optional[CallDetails] = None) -> None:
        """One MCP tool call: the tool, the outcome and the duration; never an argument or an answer."""
        raise NotImplementedError
