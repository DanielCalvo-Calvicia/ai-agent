from typing import Callable, Optional, Tuple

from shared_logging import get_logger

from session_runtime.application.dtos.inbound.message.message_received_request_dto import MessageReceivedRequestDTO
from session_runtime.application.dtos.inbound.message.message_received_response_dto import MessageReceivedResponseDTO
from session_runtime.application.mappers.inbound.message.message_response_mapper import message_response_of
from session_runtime.application.runtime.messages.messages import INVALID_PROFILE, INVALID_REQUEST, PROFILE_REQUIRED
from engine.domain.base_objects.llm._shared.value_objects.request_record import RequestRecord
from engine.domain.base_objects.llm._shared.value_objects.token_count import TokenCount
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics
from session_runtime.application.ports.outbound.usage_port import UsagePort
from session_runtime.application.ports.outbound.activity_port import ActivityPort
from session_runtime.application.ports.outbound.clock_port import ClockPort
from session_runtime.application.ports.outbound.trace_port import TracePort
from session_runtime.application.runtime.trace.flow_trace import FlowTrace
from session_runtime.application.runtime.trace.helpers.message_events import accepted_event_data, ended_event_data, response_event_data
from session_runtime.application.runtime.trace.trace_event_type import TraceEventType
from session_runtime.application.ports.outbound.ids_port import IdsPort
from session_runtime.application.runtime.messages.helpers.failure_answers import failed_answer, refused_answer
from session_runtime.domain.operations.inputs.inputs_reader import InputsReader
from session_runtime.application.runtime.flow.helpers.resolve_waiting_question import resolve_waiting_question
from session_runtime.application.selector.configuration_selector import ConfigurationSelector
from session_runtime.application.runtime.session.session_registry import SessionRegistry
from session_runtime.application.runtime.settings.runtime_settings import RuntimeSettings
from session_runtime.application.dtos.outbound.configuration.configuration_snapshot_dto import ConfigurationSnapshotDTO
from session_runtime.application.ports.outbound.prices_port import PricesPort
from engine.domain.base_objects.profile.errors.inputs_error import InputsError
from session_runtime.domain.base_objects.session_objects.session.session import Session
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause import Pause
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_id import PauseId
from session_runtime.domain.base_objects.session_objects.session.value_objects.pause_refusal import PauseRefusal
from session_runtime.domain.operations.failure.agent_failure import AgentFailure, apology_for_unexpected
from session_runtime.domain.operations.failure.apology import UNKNOWN_SESSION_APOLOGY
from engine.domain.operations.failure.classify_failure import classify_failure

logger = get_logger(__name__)

_REFUSAL_CODES = {
    PauseRefusal.PAUSE_NOT_FOUND: "PAUSE_NOT_FOUND",
    PauseRefusal.PROFILE_MISMATCH: "PROFILE_MISMATCH",
}


# Used by: `new_session_service()`, `SessionService`; the tests also use it.
# Path: composition_root/dependencies/session_runtime/session_dependencies.py, session_runtime/application/runtime/session/session_service.py
# Used for: One message of a session, from the request to the answer: the request must be valid, the session must exist, the profile must be allowed, the
# waiting question (if any) is resolved, the `inputs` are read, the profile runs, the ...
class MessageService:
    """One message of a session, from the request to the answer: the request must be valid, the session must exist, the profile must be allowed, the waiting question (if any) is
    resolved, the `inputs` are read, the profile runs, the exchange is remembered, and the question the run left (if any) is kept with a new id. It is made ONCE (D5): what belongs to
    one message (its metrics, the run) is made inside `handle`. It was `SessionService.message_received` and `MessageFlowService`. **No model is called for a request the domain
    refuses** (a blank message or session id, Q13-3 A): `INVALID_REQUEST`."""

    _registry: SessionRegistry
    _selector: ConfigurationSelector
    _inputs: InputsReader
    _history: RuntimeSettings
    _ids: IdsPort
    _prices: PricesPort
    _call_log: Callable[[RequestRecord], None]
    _usage_report: UsagePort
    _trace: Optional[TracePort]
    _clock: Optional[ClockPort]
    _activity: Optional[ActivityPort]

    def __init__(self, registry: SessionRegistry, selector: ConfigurationSelector, inputs: InputsReader, history: RuntimeSettings, ids: IdsPort, prices: PricesPort,
                 call_log: Callable[[RequestRecord], None], usage_report: UsagePort, trace: Optional[TracePort] = None, clock: Optional[ClockPort] = None,
                 activity: Optional[ActivityPort] = None) -> None:
        self._registry = registry
        self._selector = selector
        self._inputs = inputs
        self._history = history
        self._ids = ids
        self._prices = prices
        self._call_log = call_log
        self._usage_report = usage_report
        self._trace = trace
        self._clock = clock
        self._activity = activity

    def handle(self, request: MessageReceivedRequestDTO) -> MessageReceivedResponseDTO:
        if not request.message.strip() or not request.session_id.strip():
            return refused_answer(INVALID_REQUEST)
        session = self._registry.get(request.session_id)
        if session is None:
            return failed_answer(
                "Session ID not found.",
                UNKNOWN_SESSION_APOLOGY,
                "SESSION_NOT_FOUND",
            )

        flow_trace = self._begin_trace(request)
        message_started = flow_trace.now()
        metrics: Optional[MessageMetrics] = None
        failed = False
        error_code = ""
        final_reply = ""
        pinned: Optional[int] = None
        try:
            current = self._selector.pin_current()
            pinned = current.version
            previous = session.pause
            lost_pause = False
            snapshot = current
            if previous is not None and previous.run.snapshot_version and previous.run.snapshot_version != current.version:
                kept = self._selector.snapshot_of(previous.run.snapshot_version)
                if kept is None:
                    logger.warning(
                        "A waiting question was discarded: the configuration it began with is gone",
                        session_id=request.session_id,
                    )
                    session.stop_waiting()
                    previous = None
                    lost_pause = True
                elif self._answers(request, previous):
                    snapshot = kept

            if request.profile is None and snapshot.packs:
                return self._refuse(
                    flow_trace,
                    PROFILE_REQUIRED,
                )        # on packs the profile is compulsory (ADR-025): no default, no answer with no profile
            selection = self._selector.select(request, snapshot)
            if selection is None:
                return self._refuse(flow_trace, INVALID_PROFILE)
            profile = selection.profile
            public_name = selection.public_name
            snapshot = self._selector.view_of(
                snapshot,
                selection,
            )         # the configuration of the profile's pack, the names local to it

            resolution = resolve_waiting_question(session, request, public_name)
            if resolution.refusal is not None:
                return self._refuse(flow_trace, _REFUSAL_CODES[resolution.refusal])

            values = {}
            if resolution.run is None:
                try:
                    values = self._inputs.read(profile, request.inputs)
                except InputsError as error:
                    self._stop_with(flow_trace, "refusal", error.code)
                    return failed_answer(
                        str(error),
                        str(error),
                        error.code,
                    )

            metrics = self._metrics_for(
                request,
                session.name.value if session.name else request.session_id,
                profile.name.value,
                snapshot,
                flow_trace.trace_id if flow_trace.active else None,
                public_name.value,
            )
            if flow_trace.active:
                flow_trace.emit(
                    TraceEventType.MESSAGE_ACCEPTED,
                    "message",
                    self._accepted_data(
                        request,
                        profile.name.value,
                        snapshot,
                        resolution.run is not None,
                        public_name.value,
                    ),
                )
            flow_result = self._selector.runner_for(
                snapshot,
                selection.pack,
            ).run(
                profile.name.value,
                request.message,
                session.messages(),
                resolution.run,
                metrics,
                request.speak_movements,
                values,
                flow_trace,
            )

            final_reply = flow_result.reply
            response = flow_result.as_response()
            if response is not None:                     # a run with no user_goal (the gesture, a movement nobody classified) adds no entry
                session.remember(
                    request.message,
                    flow_result.reply,
                    self._history.history_limit(profile.settings.history_turns),
                    response,
                )
            if flow_result.paused is not None:
                flow_result.paused.snapshot_version = snapshot.version
                self._selector.pin(snapshot.version)         # the question keeps the snapshot its run began with, until it is answered
                session.wait_for(Pause(
                    flow_result.paused,
                    PauseId(self._ids.new_pause_id()),
                    public_name,
                ))
            else:
                session.stop_waiting()
            if previous is not None and session.pause is not previous and previous.run.snapshot_version:
                self._selector.release(previous.run.snapshot_version)      # the question that was waiting is answered, replaced or thrown away

            legacy = request.profile is None and request.pause_id is None            # a request with none of the new fields: today's answer
            pause_id = None
            if not legacy and session.pause is not None:
                pause_id = session.pause.pause_id.value
            mode = request.return_ or profile.default_return.value
            output = None
            if mode == "full" and response is not None:
                output = response.to_dict()
            answer = message_response_of(
                flow_result,
                request,
                pause_id,
                output,
                resolution.discarded or lost_pause,
            )
            if flow_trace.active:
                flow_trace.emit(
                    TraceEventType.RESPONSE_BUILT,
                    "message",
                    response_event_data(answer),
                )
            return answer
        except Exception as error:
            logger.exception("Failed to process message", session_id=request.session_id)
            failed = True
            error_code = self._code_of(error)
            if flow_trace.active and not flow_trace.stopped:
                self._stop_with(
                    flow_trace,
                    "failure",
                    self._code_of(error),
                )
            return failed_answer(
                f"Failed to process message: {error}",
                apology_for_unexpected(error),
                self._code_of(error),
            )
        finally:
            if pinned is not None:
                self._selector.release(pinned)
            self._end_trace(flow_trace, metrics, message_started)
            message_duration_ms = flow_trace.elapsed_milliseconds(message_started)
            self._report_message_end(metrics, final_reply, failed, error_code, message_duration_ms)
            self._report_activity(request.session_id, metrics, failed)

    @staticmethod
    def _report_message_end(metrics: Optional[MessageMetrics], final_reply: str, failed: bool, error_code: str, duration_ms: int) -> None:
        """Closes the run of the message in the usage report, with its final reply and its totals. A failure to report never reaches the message."""
        if metrics is None:
            return
        try:
            metrics.end_message(final_reply, failed, error_code, duration_ms)
        except Exception as error:
            logger.warning(
                "The end of a message was not reported",
                error_type=type(error).__name__,
            )

    def _report_activity(self, session_id: str, metrics: Optional[MessageMetrics], failed: bool) -> None:
        """Tells the dashboard's counters that a message ended, with the calls it made (the step, the model, the tokens and the cost: the records of its metrics). Nothing runs
        when the dashboard is off; a failure to count never reaches the message."""
        if self._activity is None or metrics is None:
            return
        calls = []
        for record in metrics.request_log:
            cost = None
            if record.cost_usd is not None:
                cost = float(record.cost_usd)
            calls.append({
                "step": record.phase_name,
                "model": record.model,
                "prompt_tokens": record.prompt_tokens,
                "completion_tokens": record.completion_tokens,
                "total_tokens": record.total_tokens,
                "cost_usd": cost,
            })
        try:
            self._activity.message_finished(
                session_id,
                metrics.profile,
                metrics.flow,
                calls,
                failed,
            )
        except Exception as error:
            logger.warning(
                "Activity not counted",
                error_type=type(error).__name__,
            )

    # ---- the trace of the message (ADR-023): nothing here runs when the traces are off ---------------------------------------------------------

    def _begin_trace(self, request: MessageReceivedRequestDTO) -> FlowTrace:
        """The trace of this message: the request id is its id (a message with none gets one); a silent trace when nobody records."""
        if self._trace is None:
            return FlowTrace.silent()
        trace_id = ""
        if request.request_id:
            trace_id = str(request.request_id)
        else:
            trace_id = self._ids.new_trace_id()
        profile_name = request.profile or "default"
        try:
            message_trace = self._trace.begin(trace_id, request.session_id, profile_name)
        except Exception as error:
            logger.warning(
                "Trace not begun",
                error_type=type(error).__name__,
            )
            return FlowTrace.silent()
        return FlowTrace(
            message_trace,
            self._clock,
        )

    def _accepted_data(self, request: MessageReceivedRequestDTO, profile_name: str, snapshot: ConfigurationSnapshotDTO, resumed: bool, public_name: str = "") -> dict:
        configuration = snapshot.configuration
        flow = configuration.flow_of(configuration.profiles[profile_name])
        step_names = []
        for reference in flow.steps:
            step_names.append(reference.step.value)
        return accepted_event_data(
            request,
            public_name or profile_name,
            flow.name.value,
            step_names,
            snapshot.version,
            self._selector.hash_of(snapshot, profile_name),
            resumed,
        )

    def _refuse(self, flow_trace: FlowTrace, code: str) -> MessageReceivedResponseDTO:
        """A refusal that is the answer (an unknown profile, a question that is not there): the trace says the flow never ran."""
        self._stop_with(flow_trace, "refusal", code)
        return refused_answer(code)

    @staticmethod
    def _stop_with(flow_trace: FlowTrace, kind: str, reason: str) -> None:
        if not flow_trace.active:
            return
        flow_trace.emit(
            TraceEventType.FLOW_STOPPED,
            "flow",
            {
                "kind": kind,
                "reason": reason,
            },
            "",
            0,
        )
        flow_trace.mark_stopped()

    @staticmethod
    def _end_trace(flow_trace: FlowTrace, metrics: Optional[MessageMetrics], started: float) -> None:
        """The last event of every message: its time, tokens and cost, which are the sums of its metrics."""
        if not flow_trace.active:
            return
        try:
            totals = TokenCount()
            cost = None
            if metrics is not None:
                totals = metrics.totals()
                cost = metrics.message_cost()
            flow_trace.emit(
                TraceEventType.MESSAGE_ENDED,
                "message",
                ended_event_data(
                    totals,
                    cost,
                    flow_trace.elapsed_milliseconds(started),
                ),
                "",
                0,
            )
        except Exception as error:
            logger.warning(
                "Trace end not written",
                error_type=type(error).__name__,
            )

    def release_session(self, session: Session) -> None:
        """A session ends: the question it was waiting for, if any, no longer refers to a snapshot."""
        pause = session.pause
        if pause is not None and pause.run.snapshot_version:
            self._selector.release(pause.run.snapshot_version)
            session.stop_waiting()

    @staticmethod
    def _answers(request: MessageReceivedRequestDTO, pause: Pause) -> bool:
        """Whether the message answers the waiting question (the right id, or a legacy message with none): then it runs on the snapshot the question began with."""
        if request.pause_id is not None:
            return request.pause_id == pause.pause_id.value
        return request.profile is None

    @staticmethod
    def _code_of(error: Exception) -> str:
        """The error code of a failure: the kind of an `AgentFailure` (`AUTH`, `RATE_LIMIT`, `TIMEOUT`...), else what the error is. The old service classified the `AgentFailure` itself, which was
        always `UNKNOWN`, so the codes of `api.md` never appeared."""
        if isinstance(error, AgentFailure):
            failure_kind = error.kind
        else:
            failure_kind = classify_failure(error)
        return failure_kind.value.upper()

    def _metrics_for(self, request: MessageReceivedRequestDTO, session_name: str, profile_name: str, snapshot: ConfigurationSnapshotDTO,
                     traced_id: Optional[str] = None, public_name: str = "") -> MessageMetrics:
        configuration = snapshot.configuration
        profile = configuration.profiles[profile_name]
        metrics = MessageMetrics(
            self._ids,
            self._prices.price_list(),
            self._call_log,
            self._usage_report,
        )
        metrics_trace_id = traced_id
        if metrics_trace_id is None and request.request_id:
            metrics_trace_id = str(request.request_id)
        metrics.begin_message(
            metrics_trace_id,
            session_name,
            request.message,
            profile=public_name or profile_name,
            flow=configuration.flow_of(profile).name.value,
            client=request.client or "",
            profile_hash=self._selector.hash_of(snapshot, profile_name),
            user_id=request.user_id,
            available_tools=_tools_named_by(profile),
        )
        return metrics


def _tools_named_by(profile: object) -> Tuple[str, ...]:
    """The tools a profile names: `server.*` for a whole server and the tool names it lists. A profile that sets no limit names none (every tool a server lists is open to it)."""
    limit = getattr(profile, "tools", None)
    if limit is None:
        return ()
    names = [f"{server}.*" for server in sorted(limit.servers)]
    names.extend(sorted(limit.tools))
    return tuple(names)
