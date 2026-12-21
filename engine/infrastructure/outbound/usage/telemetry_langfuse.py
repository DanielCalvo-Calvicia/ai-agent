"""
Sends every LLM call and tool call to Langfuse through the `telemetry` library (the vendored wheel in `vendor/`), instead of
the hand-made OTLP body of `langfuse.py`. The library owns the OpenTelemetry spans, the masking of the content, the limits,
the queue and the retries; this adapter only turns the records of ai-agent into the AI events of the library (ADR-021 of
that library): one run per user message, sent ONCE when the message ends (the root of the trace, named `profile#user`, with the question, the final reply, the totals, the tags and the
metadata of the profile; no line is sent when the message starts, and a failed message sends it too), one model completion per LLM call (a generation with its tokens, cost, prompt and answer) and one
tool completion per MCP call (the tool, the outcome and the duration; never an argument and never an answer).
The user's text and the prompts and answers of every call are sent (masked and cut by the library): only use a Langfuse
project you trust with them. A failed send is dropped by the library; it never touches the agent.
"""
import dataclasses
import hashlib
import uuid
from typing import Any, Dict, List, Optional

import telemetry

from engine.application.dtos.outbound.usage import CallDetails, MessageEnd, RequestRecord, ToolCallRecord, billed_output_tokens
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort
from shared_logging import get_logger

logger = get_logger(__name__)

SERVICE_NAME = "oblivion-ai-agent"
MAX_NAME_CHARS = 120
MAX_TEXT_CHARS = 100_000              # the library cuts a prompt or an answer at this many characters (its default is 32,768)
FLUSH_INTERVAL_MS = 1000
ACTOR = telemetry.AIActor(id="ai-agent")


# Used by: no other production code; only the tests use it.
# Path: engine/infrastructure/outbound/usage/telemetry_langfuse.py (defined here, not used by another file)
# Used for: Reports the runs, the model calls and the tool calls of every message through the telemetry library; it never raises.
class TelemetryUsageReporter(UsageReporterPort):
    """Reports the runs, the model calls and the tool calls of every message through the telemetry library; it never raises."""

    core: Any

    def __init__(self, core: Any) -> None:
        self.core = core

    def report(self, record: RequestRecord, trace_id: str, session_id: str, details: Optional[CallDetails] = None) -> None:
        try:
            call_details = details or CallDetails()
            with self._message_context(trace_id, session_id, call_details.user_id):
                call_duration_ms = _duration_ms_of_call(record, call_details)
                model_completed = self._model_completed(record, call_details, trace_id)
                emit_result = self.core.record_model_completed(model_completed)
            self._warn_when_dropped(emit_result, "an LLM call")
        except Exception:
            logger.exception("Could not report the usage of an LLM call")

    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: Optional[CallDetails] = None) -> None:
        try:
            call_details = details or CallDetails()
            with self._message_context(trace_id, session_id, call_details.user_id):
                tool_completed = self._tool_completed(call, call_details, trace_id)
                emit_result = self.core.record_tool_completed(tool_completed)
            self._warn_when_dropped(emit_result, "a tool call")
        except Exception:
            logger.exception("Could not report a tool call")

    def report_message_end(self, end: MessageEnd, trace_id: str, session_id: str) -> None:
        """Closes the run of the message: its final reply, its outcome and the totals of every call it made (the library adds up nothing: this does)."""
        try:
            message_details = CallDetails(
                message=end.message,
                profile=end.profile,
                flow=end.flow,
                client=end.client,
                profile_hash=end.profile_hash,
                user_id=end.user_id,
            )
            with self._message_context(trace_id, session_id, end.user_id):
                run_completed = self._run_completed(end, message_details)
                emit_result = self.core.record_run_completed(run_completed)
            self._warn_when_dropped(emit_result, "the end of a message")
        except Exception:
            logger.exception("Could not report the end of a message")

    def flush(self, timeout: float = 15.0) -> bool:
        """Waits until everything queued was sent (for scripts that end right after a run). False when something was not sent."""
        shutdown_result = self.core.flush(int(timeout * 1000))
        return shutdown_result.dropped == 0

    def close(self) -> None:
        """Sends what is queued and stops the workers of the library: call it once, when the service stops."""
        self.core.shutdown(int(15.0 * 1000))

    def _message_context(self, trace_id: str, session_id: str, user_id: str = "") -> Any:
        """The call context of a message: its execution is the trace id of ai-agent, its trace is the same OpenTelemetry id the older reporter made, and it names the user."""
        user_fields = {"user_id": user_id} if user_id else {}
        context_result = telemetry.new_call_context(
            execution_id=trace_id,
            trace_id=_hex_id(trace_id, 32),
            session_id=session_id,
            **user_fields,
        )
        if context_result.error is not None:
            context_result = telemetry.new_call_context(
                execution_id=trace_id,
                trace_id=_hex_id(trace_id, 32),
            )
        return telemetry.with_call_context(context_result.call_context)

    def _model_completed(self, record: RequestRecord, details: CallDetails, trace_id: str) -> Any:
        billed_tokens = billed_output_tokens(
            record.prompt_tokens,
            record.completion_tokens,
            record.total_tokens,
        )
        thinking_tokens = max(0, billed_tokens - record.completion_tokens)
        usage = telemetry.AIUsage(
            input_tokens=record.prompt_tokens,
            output_tokens=record.completion_tokens,
            output_reasoning_tokens=thinking_tokens,
            total_tokens=record.prompt_tokens + billed_tokens,
        )
        cost = None
        if record.cost_usd is not None:
            cost = telemetry.AICost(total=float(record.cost_usd))
        attributes: Dict[str, Any] = {
            "step": record.phase_name,
            "phase_id": record.phase_id,
        }
        run_metadata = _run_metadata(
            record.profile,
            record.flow,
            record.client,
            record.profile_hash,
        )
        attributes.update(run_metadata)
        if record.action_id:
            attributes["action_id"] = record.action_id
        return telemetry.AIModelCompleted(
            invocation_id=record.request_id,
            duration_ms=_duration_ms_of_call(record, details),
            usage=usage,
            actor=ACTOR,
            attributes=attributes,
            model=record.model,
            cost=cost,
            response=details.output_text or "",
            prompt=details.input_text or "",
            parent_execution_id=trace_id,
        )

    def _run_completed(self, end: MessageEnd, details: CallDetails) -> Any:
        """The end of the run: the final reply, the totals of the message and, for a failure, its code."""
        totals = _totals_of(end)
        error = None
        if end.outcome == "failed":
            error = telemetry.AIError(
                category="unknown",
                code=end.error_code or "UNKNOWN",
                retryable=False,
            )
        tool_names = list(end.available_tools)
        return telemetry.AIRunCompleted(
            duration_ms=end.duration_ms,
            outcome=end.outcome,
            error=error,
            name=_trace_name(details),
            input=end.message,
            output=end.final_response,
            tags=_tags(details),
            metadata=_run_metadata(
                details.profile,
                details.flow,
                details.client,
                details.profile_hash,
            ),
            available_tools=tool_names,
            tool_calls=len(end.tool_calls),
            tokens_per_second=totals["tokens_per_second"],
            usage=totals["usage"],
            cost=totals["cost"],
            actor=ACTOR,
        )

    def _tool_completed(self, call: ToolCallRecord, details: CallDetails, trace_id: str) -> Any:
        attributes: Dict[str, Any] = {
            "kind": "mcp_tool_call",
            "tool_outcome": call.outcome.value,
            "attempts": call.attempts,
        }
        run_metadata = _run_metadata(
            details.profile,
            details.flow,
            details.client,
            details.profile_hash,
        )
        attributes.update(run_metadata)
        return telemetry.AIToolCompleted(
            call_id=uuid.uuid4().hex,
            tool_name=call.tool,
            duration_ms=call.duration_ms,
            outcome=_tool_outcome_of(call.outcome.value),
            actor=ACTOR,
            attributes=attributes,
            parent_execution_id=trace_id,
        )

    def _warn_when_dropped(self, emit_result: Any, what: str) -> None:
        """A report the library refused (a schema, a limit, a closed core) is logged with its reason only: never the content."""
        if emit_result.dropped:
            logger.warning(
                "The telemetry library dropped a Langfuse report",
                what=what,
                reason=emit_result.reason,
            )


def new_config() -> Any:
    """The configuration of the core: best effort delivery (nothing is written to a disk), the prompts recorded and the texts cut at MAX_TEXT_CHARS."""
    base_config = telemetry.microservice()
    resource = dataclasses.replace(
        base_config.resource,
        service_name=SERVICE_NAME,
    )
    delivery = dataclasses.replace(
        base_config.delivery,
        flush_interval_ms=FLUSH_INTERVAL_MS,
    )
    ai_content = dataclasses.replace(
        base_config.ai_content,
        record_prompts=True,
        max_prompt_chars=MAX_TEXT_CHARS,
        max_response_chars=MAX_TEXT_CHARS,
    )
    return dataclasses.replace(
        base_config,
        resource=resource,
        delivery=delivery,
        ai_content=ai_content,
    )


def build_core(public_key: str, secret_key: str, host: str, environment: str, release: str) -> Any:
    """The core of the telemetry library with the Langfuse sink as its AI destination."""
    from telemetry.ai_telemetry import langfuse

    settings = langfuse.LangfuseSettings(
        host=host,
        public_key=public_key,
        secret_key=secret_key,
        environment=environment,
        release=release,
    )
    return telemetry.new(
        new_config(),
        telemetry.with_ai_telemetry_sink(langfuse.new_langfuse_sink(settings)),
    )


def _run_metadata(profile: str, flow: str, client: str, profile_hash: str) -> Dict[str, str]:
    """profile, flow, client and the hash of the assembled profile (only the ones that are set), as flat metadata."""
    pairs = (
        ("profile", profile),
        ("flow", flow),
        ("client", client),
        ("profile_hash", profile_hash),
    )
    metadata: Dict[str, str] = {}
    for name, text in pairs:
        if text:
            metadata[name] = text
    return metadata


def _tags(details: CallDetails) -> List[str]:
    """The tags of a trace: profile, flow, client and the first 12 characters of the profile hash."""
    pairs = (
        ("profile", details.profile),
        ("flow", details.flow),
        ("client", details.client),
        ("hash", details.profile_hash[:12]),
    )
    tags: List[str] = []
    for name, text in pairs:
        if text:
            tags.append(f"{name}:{text}")
    return tags


def _totals_of(end: MessageEnd) -> Dict[str, Any]:
    """The sums of every LLM call of a message: the tokens (the output without the thinking, as one call reports them), the cost of the calls that have a price
    (None when none has) and the tokens per second (the billed output over the time the calls took; None when no call was timed)."""
    input_tokens = 0
    output_tokens = 0
    thinking_tokens = 0
    billed_total = 0
    call_milliseconds = 0
    cost_total = 0.0
    has_cost = False
    for record in end.requests:
        billed = billed_output_tokens(
            record.prompt_tokens,
            record.completion_tokens,
            record.total_tokens,
        )
        input_tokens += record.prompt_tokens
        output_tokens += record.completion_tokens
        thinking_tokens += max(0, billed - record.completion_tokens)
        billed_total += billed
        if record.duration_ms is not None:
            measured_milliseconds = int(record.duration_ms)
            call_milliseconds += max(0, measured_milliseconds)
        if record.cost_usd is not None:
            cost_total += float(record.cost_usd)
            has_cost = True
    usage = None
    cost = None
    tokens_per_second = None
    if end.requests:
        usage = telemetry.AIUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            output_reasoning_tokens=thinking_tokens,
            total_tokens=input_tokens + billed_total,
        )
    if has_cost:
        cost = telemetry.AICost(total=cost_total)
    if call_milliseconds > 0:
        tokens_per_second = billed_total / (call_milliseconds / 1000)
    return {"usage": usage, "cost": cost, "tokens_per_second": tokens_per_second}


def _trace_name(details: CallDetails) -> str:
    """The name of a trace is `profile#user`; a message with no profile or no user is named after what the user asked, on one line and not too long to group and read."""
    if details.profile and details.user_id:
        return f"{details.profile}#{details.user_id}"[:MAX_NAME_CHARS]
    text = " ".join(details.message.split())
    if len(text) > MAX_NAME_CHARS:
        return text[:MAX_NAME_CHARS - 1] + "…"
    return text or "user message"


def _duration_ms_of_call(record: RequestRecord, details: CallDetails) -> int:
    """The wall time of the call: the one measured when it was recorded, else the one between its two clock readings, else 0."""
    if record.duration_ms is not None:
        duration_ms = int(record.duration_ms)
        return max(0, duration_ms)
    if details.started_ns is not None and details.ended_ns is not None:
        return max(0, (details.ended_ns - details.started_ns) // 1_000_000)
    return 0


def _tool_outcome_of(outcome_text: str) -> str:
    """The outcome of a tool call in the words of the library: succeeded, timed_out, cancelled or failed."""
    if outcome_text in ("ok", "job_done"):
        return "succeeded"
    if outcome_text in ("timeout", "job_running"):
        return "timed_out"
    if outcome_text == "job_cancelled":
        return "cancelled"
    return "failed"


def _hex_id(identifier: str, length: int) -> str:
    """OpenTelemetry ids are lowercase hex of a fixed size; any text is mapped to one, the same text to the same id (as `langfuse.py` does)."""
    text = str(identifier).replace("-", "").lower()
    if len(text) == length and _is_lowercase_hex(text):
        return text
    return hashlib.sha256(str(identifier).encode()).hexdigest()[:length]


def _is_lowercase_hex(text: str) -> bool:
    for character in text:
        if character not in "0123456789abcdef":
            return False
    return True
