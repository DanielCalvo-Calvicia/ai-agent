from typing import List, Optional, Tuple

from engine.application.dtos.outbound.usage import CallDetails, MessageEnd, RequestRecord, ToolCallRecord
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort


class RecordingUsageReporter(UsageReporterPort):
    """Keeps what it is given. With `fail=True` it raises, to prove that a failing report never breaks a call."""

    fail: bool
    reports: List[Tuple[RequestRecord, str, str, Optional[CallDetails]]]
    tool_reports: List[Tuple[ToolCallRecord, str, str, Optional[CallDetails]]]
    message_ends: List[Tuple[MessageEnd, str, str]]

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.reports = []
        self.tool_reports = []
        self.message_ends = []

    def report(self, record: RequestRecord, trace_id: str, session_id: str, details: Optional[CallDetails] = None) -> None:
        if self.fail:
            raise RuntimeError("the report failed")
        self.reports.append((record, trace_id, session_id, details))

    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: Optional[CallDetails] = None) -> None:
        if self.fail:
            raise RuntimeError("the report failed")
        self.tool_reports.append((call, trace_id, session_id, details))

    def report_message_end(self, end: MessageEnd, trace_id: str, session_id: str) -> None:
        if self.fail:
            raise RuntimeError("the report failed")
        self.message_ends.append((end, trace_id, session_id))

    def close(self) -> None:
        return None
