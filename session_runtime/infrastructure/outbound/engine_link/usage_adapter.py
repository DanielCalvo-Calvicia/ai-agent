from engine.domain.base_objects.llm._shared.value_objects.call_details import CallDetails
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord
from engine.infrastructure.inbound.session_runtime_link.usage_adapter import UsageAdapter
from session_runtime.application.ports.outbound.usage_port import UsagePort


class UsageLinkAdapter(UsagePort):
    """The runtime's usage port, answered by the engine's usage door. It passes the records on; recording never raises."""

    _door: UsageAdapter

    def __init__(self, door: UsageAdapter) -> None:
        self._door = door

    def report_request(self, record: RequestRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        self._door.report_request(record, trace_id, session_id, details)

    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        self._door.report_tool_call(call, trace_id, session_id, details)
