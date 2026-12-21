"""
Sends every LLM call to Langfuse (langfuse.com) to see, per message: model, tokens (thinking included) and cost.
Uses Langfuse's OpenTelemetry endpoint (OTLP over HTTP/JSON) directly, so it needs no package: the older ingestion API
is deprecated and new Langfuse projects do not show its data live. Each user message is a trace (a root span named after
what the user asked) and each LLM call a `generation` named after its step, with the payload sent (input) and the answer
(output). That includes the user's text and the prompts: only use a Langfuse project you trust with them.
A failed send is logged and dropped; it never touches the agent.
"""
import base64
import hashlib
import json
import queue
import threading
import time
import urllib.request
import uuid
from typing import Any, Dict, List, Optional, Tuple

from engine.application.dtos.outbound.usage import CallDetails, MessageEnd, RequestRecord, ToolCallRecord, billed_output_tokens
from engine.application.ports.outbound.settings_port import SettingsPort
from engine.application.ports.outbound.usage_reporter_port import UsageReporterPort
from shared_logging import get_logger

logger = get_logger(__name__)

DEFAULT_HOST = "https://cloud.langfuse.com"
SERVICE_NAME = "oblivion-ai-agent"
MAX_NAME_CHARS = 120


# Used by: `new_usage_reporter()`; the tests also use it.
# Path: composition_root/dependencies/engine/usage_dependencies.py
# Used for: sending the traces of the model and tool calls to Langfuse, in the background.
class LangfuseUsageReporter(UsageReporterPort):
    url: str
    headers: Dict[str, str]
    root_spans: Dict[str, str]
    queue: "queue.Queue[Dict[str, Any]]"

    def __init__(self, public_key: str, secret_key: str, host: str = DEFAULT_HOST, background: bool = True) -> None:
        self.url = host.rstrip("/") + "/api/public/otel/v1/traces"
        token = base64.b64encode(f"{public_key}:{secret_key}".encode()).decode()
        self.headers = {
            "Authorization": f"Basic {token}",
            "Content-Type": "application/json",
            "x-langfuse-ingestion-version": "4",
        }
        self.root_spans = {}
        self.queue = queue.Queue()
        if background:
            threading.Thread(target=self._worker, name="langfuse-usage", daemon=True).start()

    @classmethod
    def from_settings(cls, settings: SettingsPort) -> Optional["LangfuseUsageReporter"]:
        """The reporter when the Langfuse keys are set, else None (the service then reports nothing)."""
        public, secret = settings.get("LANGFUSE_PUBLIC_KEY") or "", settings.get("LANGFUSE_SECRET_KEY") or ""
        if not public or not secret:
            return None
        return cls(
            public,
            secret,
            settings.get("LANGFUSE_HOST") or DEFAULT_HOST,
        )

    def report(self, record: RequestRecord, trace_id: str, session_id: str, details: Optional[CallDetails] = None) -> None:
        try:
            self.queue.put(self.payload(record, trace_id, session_id, details))
        except Exception:
            logger.exception("Could not queue the usage of an LLM call")

    def report_tool_call(self, call: ToolCallRecord, trace_id: str, session_id: str, details: Optional[CallDetails] = None) -> None:
        try:
            self.queue.put(self.tool_call_payload(call, trace_id, session_id, details))
        except Exception:
            logger.exception("Could not queue a tool call")

    def tool_call_payload(self, call: ToolCallRecord, trace_id: str, session_id: str,
                          details: Optional[CallDetails] = None) -> Dict[str, Any]:
        """The OTLP body of one tool call: a span named after the tool, with the outcome and the duration as metadata.
        No input and no output (not the arguments, not the answer). The root span of the message comes first if no call
        of the message was reported yet."""
        otel_trace = _hex_id(trace_id, 32)
        details = details or CallDetails()
        started = call.started_ns or time.time_ns()
        ended = call.ended_ns or started
        spans = self._root_span_if_new(otel_trace, trace_id, session_id, details, started)

        attributes = {
            "langfuse.observation.type": "span",
            "langfuse.session.id": session_id,
            "langfuse.observation.metadata.kind": "mcp_tool_call",
            **_run_metadata(details),
            "langfuse.observation.metadata.outcome": call.outcome.value,
            "langfuse.observation.metadata.duration_ms": str(call.duration_ms),
            "langfuse.observation.metadata.attempts": str(call.attempts),
        }
        if call.outcome.value not in ("ok", "job_done"):
            attributes["langfuse.observation.level"] = "ERROR"
        spans.append(_span(
            otel_trace,
            _hex_id(
                uuid.uuid4().hex,
                16,
            ),
            self.root_spans[trace_id],
            call.tool,
            started,
            ended,
            attributes,
        ))
        return {"resourceSpans": [{
            "resource": {"attributes": [_attribute("service.name", SERVICE_NAME)]},
            "scopeSpans": [{"scope": {"name": SERVICE_NAME}, "spans": spans}],
        }]}

    def _root_span_if_new(self, otel_trace: str, trace_id: str, session_id: str, details: CallDetails,
                          started: int) -> List[Dict[str, Any]]:
        """The root span of a message (what the user asked), the first time any call of the message is reported."""
        if trace_id in self.root_spans:
            return []
        self.root_spans[trace_id] = _hex_id(
            uuid.uuid4().hex,
            16,
        )
        trace_name = _trace_name(details.message)
        root = {
            "langfuse.observation.type": "span",
            "langfuse.trace.name": trace_name,
            "langfuse.session.id": session_id,
        }
        tags = _tags(details)
        if tags:
            root["langfuse.trace.tags"] = tags
        if details.message:
            root["langfuse.trace.input"] = details.message
            root["langfuse.observation.input"] = details.message
        return [_span(
            otel_trace,
            self.root_spans[trace_id],
            "",
            trace_name,
            started,
            started,
            root,
        )]

    def payload(self, record: RequestRecord, trace_id: str, session_id: str,
                details: Optional[CallDetails] = None) -> Dict[str, Any]:
        """The OTLP body of one call: the root span of its message (first call only) and the generation."""
        otel_trace = _hex_id(trace_id, 32)
        details = details or CallDetails()
        started = details.started_ns or time.time_ns()
        ended = details.ended_ns or started
        spans = self._root_span_if_new(
            otel_trace,
            trace_id,
            session_id,
            details,
            started,
        )   # the message starts with its first call

        billed = billed_output_tokens(
            record.prompt_tokens,
            record.completion_tokens,
            record.total_tokens,
        )
        attributes: Dict[str, Any] = {
            "langfuse.observation.type": "generation",
            "langfuse.session.id": session_id,
            "gen_ai.request.model": record.model,
            "langfuse.observation.model.name": record.model,
            "langfuse.observation.usage_details": json.dumps(
                {
                    "input": record.prompt_tokens,
                    "output": billed,
                    "total": record.prompt_tokens + billed,
                }),
            "langfuse.observation.metadata.phase_id": str(record.phase_id),
            "langfuse.observation.metadata.step": record.phase_name,
            **_run_metadata(None, record),
            "langfuse.observation.metadata.answered_tokens": str(record.completion_tokens),
            "langfuse.observation.metadata.thinking_tokens": str(
                max(0, record.total_tokens - record.prompt_tokens - record.completion_tokens)),
        }
        if details.input_text is not None:
            attributes["langfuse.observation.input"] = details.input_text
        if details.output_text is not None:
            attributes["langfuse.observation.output"] = details.output_text
        if record.action_id:
            attributes["langfuse.observation.metadata.action_id"] = record.action_id
        if record.cost_usd is not None:                        # the cost was worked out when the call was recorded (`MessageMetrics`)
            attributes["langfuse.observation.cost_details"] = json.dumps({"total": float(record.cost_usd)})

        name = record.phase_name + (f" ({record.action_id})" if record.action_id else "")
        spans.append(_span(
            otel_trace,
            _hex_id(record.request_id, 16),
            self.root_spans[trace_id],
            name,
            started,
            ended,
            attributes,
        ))

        return {"resourceSpans": [{
            "resource": {"attributes": [_attribute("service.name", SERVICE_NAME)]},
            "scopeSpans": [{"scope": {"name": SERVICE_NAME}, "spans": spans}],
        }]}

    def send(self, payload: Dict[str, Any]) -> None:
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode(),
            headers=self.headers,
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            report_answer = json.loads(response.read() or b"{}")
        rejected = (report_answer.get("partialSuccess") or {}).get("rejectedSpans")
        if rejected:
            logger.warning("Langfuse refused part of a usage report", rejected_spans=rejected)

    def _worker(self) -> None:
        while True:
            payload = self.queue.get()
            try:
                self.send(payload)
            except Exception as error:
                logger.warning(
                    "Could not send the usage to Langfuse",
                    error_type=type(error).__name__,
                )
            finally:
                self.queue.task_done()

    def report_message_end(self, end: MessageEnd, trace_id: str, session_id: str) -> None:
        """The older reporter closes no run: it sends each call as it comes, so there is nothing to do here."""
        return None

    def close(self) -> None:
        """Called when the service stops: waits for what is queued to be sent (it never raises)."""
        try:
            self.flush(15.0)
        except Exception:
            logger.exception("Could not send the last Langfuse reports")

    def flush(self, timeout: float = 15.0) -> bool:
        """Waits until everything queued was sent (for scripts that end right after a run)."""
        done = threading.Event()

        def wait_then_signal() -> None:
            self.queue.join()
            done.set()

        threading.Thread(
            target=wait_then_signal,
            daemon=True,
        ).start()
        return done.wait(timeout)


def _run_metadata(details: Optional[CallDetails], record: Optional[RequestRecord] = None) -> Dict[str, str]:
    """profile, flow, client and the hash of the assembled profile, as metadata of an observation (only the ones that are set)."""
    source = record or details
    values = {
        "profile": source.profile,
        "flow": source.flow,
        "client": source.client,
        "profile_hash": source.profile_hash,
    }
    metadata: Dict[str, str] = {}
    for name, field_value in values.items():
        if field_value:
            metadata[f"langfuse.observation.metadata.{name}"] = field_value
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
    for name, field_value in pairs:
        if field_value:
            tags.append(f"{name}:{field_value}")
    return tags


def _trace_name(message: str) -> str:
    """The name of a trace is what the user asked, on one line and not too long to group and read."""
    text = " ".join(message.split())
    if len(text) > MAX_NAME_CHARS:
        return text[:MAX_NAME_CHARS - 1] + "…"
    return text or "user message"


def _hex_id(identifier: str, length: int) -> str:
    """OpenTelemetry ids are lowercase hex of a fixed size; any text is mapped to one, the same text to the same id."""
    text = str(identifier).replace("-", "").lower()
    if len(text) == length and all(character in "0123456789abcdef" for character in text):
        return text
    return hashlib.sha256(str(identifier).encode()).hexdigest()[:length]


def _attribute(key: str, attribute_value: Any) -> Dict[str, Any]:
    if isinstance(
        attribute_value,
        list,
    ):                                    # an OTLP array (the tags of a trace)
        return {
            "key": key,
            "value": {"arrayValue": {"values": [{"stringValue": str(element)} for element in attribute_value]}},
        }
    return {"key": key, "value": {"stringValue": str(attribute_value)}}


def _span(trace_id: str, span_id: str, parent_id: str, name: str, start: int, end: int,
          attributes: Dict[str, Any]) -> Dict[str, Any]:
    span: Dict[str, Any] = {
        "traceId": trace_id,
        "spanId": span_id,
        "name": name,
        "kind": 1,
        "startTimeUnixNano": str(start),
        "endTimeUnixNano": str(end),
        "attributes": [_attribute(
            attribute_key,
            attribute_value,
        ) for attribute_key, attribute_value in attributes.items()],
    }
    if parent_id:
        span["parentSpanId"] = parent_id
    return span
