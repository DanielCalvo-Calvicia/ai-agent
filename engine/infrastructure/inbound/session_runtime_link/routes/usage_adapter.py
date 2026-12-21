from engine.application.dtos.outbound.usage import CallDetails, MessageEnd, RequestRecord, ToolCallRecord
from engine.application.ports.inbound.usage_port import UsagePort


# Used by: `new_usage_adapter()`, `SessionRuntimeLinkHandler`, `UsageLinkAdapter`; the tests also use it.
# Path: composition_root/dependencies/engine/session_runtime_link_dependencies.py,
# engine/infrastructure/inbound/session_runtime_link/session_runtime_link_handler.py, session_runtime/infrastructure/outbound/engine_link/usage_adapter.py
# Used for: The door the runtime calls to record an LLM call or a tool call of a message.
class UsageAdapter:
    """The door the runtime calls to record an LLM call or a tool call of a message. It passes the record to the port; recording never raises."""

    _port: UsagePort

    def __init__(self, port: UsagePort) -> None:
        self._port = port

    def report_request(self, record: RequestRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        self._port.report_request(record, trace_id, session_id, details)

    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: CallDetails) -> None:
        self._port.report_tool_call(call, trace_id, session_id, details)

    def report_message_end(self, end: MessageEnd, trace_id: str, session_id: str) -> None:
        self._port.report_message_end(end, trace_id, session_id)
