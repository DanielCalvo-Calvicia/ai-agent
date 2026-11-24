"""T-10.4: the usage report hands calls to the reporter and swallows its failures."""
from engine.application.dtos.outbound.tools import ToolCallRecord
from engine.application.dtos.outbound.usage import CallDetails
from engine.application.services.usage.usage_report import UsageReport
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from tests.application.fakes import RecordingUsageReporter

RECORD = RequestRecord(
    request_id="r",
    phase_id=1,
    phase_name="s",
    model="m",
    prompt_tokens=1,
    completion_tokens=1,
    total_tokens=2,
)
DETAILS = CallDetails("hello")


def test_a_request_and_a_tool_call_reach_the_reporter():
    reporter = RecordingUsageReporter()
    report = UsageReport(reporter)
    report.report_request(RECORD, "t", "s", DETAILS)
    report.report_tool_call(
        ToolCallRecord.of("x", "ok", 1),
        "t",
        "s",
        DETAILS,
    )
    assert reporter.reports == [(RECORD, "t", "s", DETAILS)] and len(reporter.tool_reports) == 1


def test_a_failing_reporter_is_swallowed():
    report = UsageReport(RecordingUsageReporter(fail=True))
    report.report_request(RECORD, "t", "s", DETAILS)
    report.report_tool_call(
        ToolCallRecord.of("x", "ok", 1),
        "t",
        "s",
        DETAILS,
    )


def test_no_reporter_is_no_report():
    report = UsageReport()
    report.report_request(RECORD, "t", "s", DETAILS)
    report.report_tool_call(
        ToolCallRecord.of("x", "ok", 1),
        "t",
        "s",
        DETAILS,
    )
