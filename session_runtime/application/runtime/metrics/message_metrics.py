import threading
from typing import Callable, List, Optional, Tuple

from engine.domain.base_objects.llm._shared.value_objects.call_details import CallDetails
from engine.domain.base_objects.llm._shared.value_objects.message_end import MessageEnd
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.mcp.value_objects.tool_call_record import ToolCallRecord
from session_runtime.application.ports.outbound.usage_port import UsagePort
from session_runtime.application.ports.outbound.ids_port import IdsPort
from engine.domain.base_objects.llm._shared.value_objects.cost import CostUsd
from engine.domain.base_objects.llm._shared.value_objects.token_count import TokenCount
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList
from session_runtime.domain.base_objects.session_objects.session.entities.session_metrics import SessionMetrics
from engine.domain.operations.metrics.cost_of_call import cost_of_call
from engine.domain.operations.metrics.message_cost import message_cost
from engine.domain.operations.metrics.total_by import total_by


# Used by: `ProfileRuns`, `CallRecorder`, `ProfileRunner`, `MessageService`, `CodeStepContext`, `McpAction`, `OperatorAttempts`, `ToolCaller`, `FlowBuilder`;
# the tests also use it.
# Path: scripts/run_profile.py, session_runtime/application/runtime/llm/call_recorder.py, session_runtime/application/runtime/profile/profile_runner.py,
# session_runtime/application/runtime/session/message_service.py, session_runtime/application/runtime/steps/code/code_step_context.py,
# session_runtime/application/runtime/steps/code/mcp_action.py, session_runtime/application/runtime/steps/code/operator_attempts.py,
# session_runtime/application/runtime/steps/code/tool_caller.py and 1 more files
# Used for: The records of ONE message: one `RequestRecord` per LLM call (with the profile, flow, step, model, client, tokens, cost and the hash of the profile)
# and one `ToolCallRecord` per tool call, in order, plus the totals by any key.
class MessageMetrics:
    """The records of ONE message: one `RequestRecord` per LLM call (with the profile, flow, step, model, client, tokens, cost and the hash of the profile) and
    one `ToolCallRecord` per tool call, in order, plus the totals by any key. It is made for every message (D5) and handed down; the actions of a step may
    record from several threads, so a lock guards the records. The data is the domain `SessionMetrics`; the sums are `operations/metrics`.

    No record, log line or report holds a tool argument, a tool answer, a client's token or an `inputs` value."""

    _ids: IdsPort
    _prices: PriceList
    _call_log: Callable[[RequestRecord], None]
    _usage_report: UsagePort
    _lock: threading.Lock
    _data: SessionMetrics
    trace_id: str
    session_id: str
    user_message: str
    profile: str
    flow: str
    client: str
    profile_hash: str
    user_id: str
    available_tools: Tuple[str, ...]

    def __init__(self, ids: IdsPort, prices: PriceList, call_log: Callable[[RequestRecord], None], usage_report: UsagePort) -> None:
        self._ids = ids
        self._prices = prices
        self._call_log = call_log
        self._usage_report = usage_report
        self._lock = threading.Lock()
        self._data = SessionMetrics()
        self.trace_id = ""
        self.session_id = ""
        self.user_message = ""
        self.profile = self.flow = self.client = self.profile_hash = ""
        self.user_id = ""
        self.available_tools = ()

    def begin_message(self, trace_id: Optional[str], session_id: str, message: str = "", profile: str = "", flow: str = "", client: str = "",
                      profile_hash: str = "", user_id: str = "", available_tools: Tuple[str, ...] = ()) -> None:
        """Names the message the next calls belong to (the trace of the usage report) and what it runs. A message with no trace id gets one from `IdsPort`."""
        self.trace_id = str(trace_id) if trace_id else self._ids.new_trace_id()
        self.session_id = session_id
        self.user_message = message
        self.profile, self.flow, self.client, self.profile_hash = profile, flow, client, profile_hash
        self.user_id = user_id
        self.available_tools = tuple(available_tools)

    def _details(self, input_text: Optional[str], output_text: Optional[str], started_ns: Optional[int], ended_ns: Optional[int]) -> CallDetails:
        return CallDetails(
            self.user_message,
            input_text,
            output_text,
            started_ns,
            ended_ns,
            self.profile,
            self.flow,
            self.client,
            self.profile_hash,
            self.user_id,
        )

    def record_request(self, phase_id: int, step_name: str, model: str, prompt_tokens: int, completion_tokens: int, total_tokens: int, action_id: Optional[str] = None,
                       input_text: Optional[str] = None, output_text: Optional[str] = None, started_ns: Optional[int] = None, ended_ns: Optional[int] = None,
                       duration_ms: Optional[int] = None) -> RequestRecord:
        """Records one LLM call and returns its record (the trace shows the same numbers). The cost is `None` when the model has no price."""
        cost = cost_of_call(
            self._prices.price_of(model),
            prompt_tokens,
            completion_tokens,
            total_tokens,
        )
        entry = RequestRecord(
            request_id=self._ids.new_request_id(),
            phase_id=phase_id,
            phase_name=step_name,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            action_id=action_id,
            profile=self.profile,
            flow=self.flow,
            client=self.client,
            profile_hash=self.profile_hash,
            cost_usd=cost,
            duration_ms=duration_ms,
        )
        with self._lock:
            self._data.add_request(entry)
        self._call_log(entry)
        self._usage_report.report_request(
            entry,
            self.trace_id,
            self.session_id,
            self._details(input_text, output_text, started_ns, ended_ns),
        )
        return entry

    def record(self, phase_id: int, step_name: str, model: str, prompt_tokens: int, completion_tokens: int, total_tokens: int, action_id: Optional[str] = None,
               input_text: Optional[str] = None, output_text: Optional[str] = None, started_ns: Optional[int] = None, ended_ns: Optional[int] = None,
               duration_ms: Optional[int] = None) -> str:
        """Records one LLM call and returns its id."""
        return self.record_request(
            phase_id,
            step_name,
            model,
            prompt_tokens,
            completion_tokens,
            total_tokens,
            action_id,
            input_text,
            output_text,
            started_ns,
            ended_ns,
            duration_ms,
        ).request_id

    def record_tool_call(self, call: ToolCallRecord) -> None:
        """Records one tool call next to the tokens and hands it to the usage report (which may fail: it never breaks a call)."""
        with self._lock:
            self._data.add_tool_call(call)
        self._usage_report.report_tool_call(
            call,
            self.trace_id,
            self.session_id,
            self._details(None, None, call.started_ns, call.ended_ns),
        )

    def end_message(self, final_response: str, failed: bool, error_code: str, duration_ms: int) -> None:
        """Tells the usage report that the message ended, with every call it made (which may fail: it never breaks the message)."""
        whole_milliseconds = int(duration_ms)
        whole_duration_ms = max(0, whole_milliseconds)
        end = MessageEnd(
            message=self.user_message,
            outcome="failed" if failed else "succeeded",
            error_code=error_code,
            duration_ms=whole_duration_ms,
            final_response=final_response,
            user_id=self.user_id,
            profile=self.profile,
            flow=self.flow,
            client=self.client,
            profile_hash=self.profile_hash,
            available_tools=self.available_tools,
            requests=tuple(self.request_log),
            tool_calls=tuple(self.tool_calls),
        )
        self._usage_report.report_message_end(
            end,
            self.trace_id,
            self.session_id,
        )

    # -- what was recorded -----------------------------------------------------------------------------------------------------

    @property
    def request_log(self) -> List[RequestRecord]:
        with self._lock:
            return list(self._data.request_log)

    @property
    def tool_calls(self) -> List[ToolCallRecord]:
        with self._lock:
            return list(self._data.tool_calls)

    def totals(self) -> TokenCount:
        """The tokens of the whole message and how many calls made them."""
        return total_by(self.request_log).get(
            (),
            TokenCount(),
        )

    def message_cost(self) -> Optional[CostUsd]:
        """The cost in US dollars of the calls that have a price; None when no call has one."""
        return message_cost(self.request_log)
