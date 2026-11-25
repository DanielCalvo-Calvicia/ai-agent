from typing import Optional

from engine.application.dtos.outbound.usage import CallDetails, RequestRecord, ToolCallRecord
from engine.application.ports.inbound.usage_port import UsagePort
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort


# Used by: `MessageMetrics`, `MessageService`, `ApplicationServices`, `ProfileRuns`; the tests also use it.
# Path: session_runtime/application/runtime/metrics/message_metrics.py, session_runtime/application/runtime/session/message_service.py, composition_root/application_services.py,
# scripts/run_profile.py
# Used for: Hands every call to the usage reporter, when there is one.
class UsageReport(UsagePort):
    """Hands every call to the usage reporter, when there is one. Reporting is optional: a reporter that fails never breaks a call (the exception is
    swallowed on purpose, and not logged: its text could hold what was reported)."""

    _reporter: Optional[UsageReporterPort]

    def __init__(self, reporter: Optional[UsageReporterPort] = None) -> None:
        self._reporter = reporter

    def report_request(self, record: RequestRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        if self._reporter is None:
            return
        try:
            self._reporter.report(record, trace_id, session_id, details)
        except Exception:
            pass

    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        if self._reporter is None:
            return
        try:
            self._reporter.report_tool_call(call, trace_id, session_id, details)
        except Exception:
            pass
