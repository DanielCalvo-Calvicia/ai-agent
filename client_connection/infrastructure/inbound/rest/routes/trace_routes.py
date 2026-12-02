from functools import partial
from typing import Any, AsyncIterator, Callable, Optional

import anyio.to_thread
from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

from client_connection.application.ports.outbound.trace_read_port import TraceReadPort
from client_connection.infrastructure.inbound.rest.errors.map_error import map_error, unauthorized
from client_connection.infrastructure.inbound.rest.helpers.bearer_token import is_authorized
from client_connection.infrastructure.inbound.rest.helpers.server_sent_events import (
    KEEP_ALIVE,
    event_message,
    events_to_wire,
    named_message,
    traces_to_wire,
)
from client_connection.infrastructure.inbound.rest.response.envelope import Envelope
from contracts.api.common.envelope import ApiEnvelope
from session_runtime.application.dtos.inbound.trace.trace_events_dto import TraceEventsDTO

NOT_FOUND = 404
START_WAIT_SECONDS = 10.0        # a stream for a message that has not begun yet waits this long for it (the page opens the stream just before it sends the message)
WAIT_SLICE_SECONDS = 2.0         # a stream asks the store in slices, so no worker thread is held for long; an event wakes the wait at once
SILENT_SLICES_PER_KEEP_ALIVE = 7


# Used by: `RestHandler`.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py
# Used for: The trace routes (ADR-023, T-13.5): `GET /internal/traces` (`?session_id=`), `GET /internal/traces/{trace_id}` (`?after=<seq>`), `GET
# /internal/traces/{trace_id}/stream` (server-sent events: replay from `after` or ...
class TraceRoutes:
    """The trace routes (ADR-023, T-13.5): `GET /internal/traces` (`?session_id=`), `GET /internal/traces/{trace_id}` (`?after=<seq>`), `GET /internal/traces/{trace_id}/stream`
    (server-sent events: replay from `after` or `Last-Event-ID`, then live, a keep-alive about every 14 s, `end` when the message ended, `lost` when it was forgotten while read),
    and `DELETE /internal/traces` and `DELETE /internal/traces/{trace_id}`. They are registered ONLY when the traces switch is on and the admin token is set (without them the
    paths answer 404); every call needs `Authorization: Bearer <token>`, compared in constant time and never logged or answered. A reader never makes the runner wait."""

    app: FastAPI
    trace_port: TraceReadPort
    _token: bytes

    def __init__(self, app: FastAPI, trace_port: TraceReadPort, token: str) -> None:
        self.app = app
        self.trace_port = trace_port
        self._token = token.encode("utf-8")
        self.register()

    def _allowed(self, request: Request) -> bool:
        return is_authorized(
            request.headers.get("authorization", ""),
            self._token,
        )

    async def _answer(self, action: str, message: str, call: Callable[[], Any], to_wire: Callable[[Any], Any]) -> JSONResponse:
        try:
            answer = await anyio.to_thread.run_sync(call)
            return Envelope.success(
                action,
                message,
                to_wire(answer),
            )
        except Exception as handling_error:
            return map_error(action, handling_error)

    @staticmethod
    def _not_found(action: str) -> JSONResponse:
        return JSONResponse(
            status_code=NOT_FOUND,
            content=ApiEnvelope.failure(action, "No such trace.", NOT_FOUND).to_dict(),
        )

    def register(self) -> None:
        @self.app.get(
            "/internal/traces",
            tags=["Internal"],
            summary="The kept traces",
            description="The messages whose trace is kept in memory, newest first (`?session_id=` keeps one session). Needs the traces switch and `Authorization: Bearer`.",
        )
        async def list_traces(request: Request, session_id: Optional[str] = None):
            if not self._allowed(request):
                return unauthorized()
            return await self._answer(
                "list_traces",
                "Traces listed.",
                partial(self.trace_port.list_traces, session_id),
                traces_to_wire,
            )

        @self.app.get(
            "/internal/traces/{trace_id}",
            tags=["Internal"],
            summary="The events of a message",
            description="The events of a message with a `seq` above `after` (default 0), whether it ended and its last `seq`. 404 when no such trace is kept.",
        )
        async def read_trace(trace_id: str, request: Request, after: int = Query(0, ge=0)):
            if not self._allowed(request):
                return unauthorized()
            try:
                answer = await anyio.to_thread.run_sync(
                    self.trace_port.read_events,
                    trace_id,
                    after,
                )
            except Exception as handling_error:
                return map_error("read_trace", handling_error)
            if not answer.found:
                return self._not_found("read_trace")
            return Envelope.success(
                "read_trace",
                "Trace read.",
                events_to_wire(answer),
            )

        @self.app.get(
            "/internal/traces/{trace_id}/stream",
            tags=["Internal"],
            summary="Follow a message live",
            description="Server-sent events: the events of a message from `after` (or `Last-Event-ID`) and then every new one as it happens; the `id` of each is its `seq`. A message that "
                        "has not begun is waited for up to 10 s, then 404. The stream ends with an `end` event once the message ended, or a `lost` event when it was forgotten.",
        )
        async def stream_trace(trace_id: str, request: Request, after: Optional[int] = Query(
            None,
            ge=0,
        )):
            if not self._allowed(request):
                return unauthorized()
            last_sequence = self._start_after(
                after,
                request.headers.get("last-event-id"),
            )
            try:
                first = await anyio.to_thread.run_sync(
                    self.trace_port.wait_for_events,
                    trace_id,
                    last_sequence,
                    START_WAIT_SECONDS,
                )
            except Exception as handling_error:
                return map_error("stream_trace", handling_error)
            if not first.found:
                return self._not_found("stream_trace")
            return StreamingResponse(
                self._follow(trace_id, last_sequence, first),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "X-Accel-Buffering": "no",
                },
            )

        @self.app.delete(
            "/internal/traces",
            tags=["Internal"],
            summary="Forget every trace",
            description="Forgets every kept trace; `data.count` says how many.",
        )
        async def forget_all(request: Request):
            if not self._allowed(request):
                return unauthorized()
            return await self._answer(
                "forget_traces",
                "Traces forgotten.",
                partial(self.trace_port.forget, None),
                self._count_of,
            )

        @self.app.delete(
            "/internal/traces/{trace_id}",
            tags=["Internal"],
            summary="Forget one trace",
            description="Forgets the trace of one message; `data.count` is 1, or 0 when none was kept.",
        )
        async def forget_one(trace_id: str, request: Request):
            if not self._allowed(request):
                return unauthorized()
            return await self._answer(
                "forget_traces",
                "Trace forgotten.",
                partial(self.trace_port.forget, trace_id),
                self._count_of,
            )

    @staticmethod
    def _count_of(forgotten: Any) -> dict:
        return {"count": forgotten.count}

    @staticmethod
    def _start_after(after: Optional[int], last_event_id: Optional[str]) -> int:
        """The sequence number a stream continues after: the query value, else the `Last-Event-ID` a reconnecting client sends, else 0 (everything)."""
        if after is not None:
            return after
        if last_event_id is not None and last_event_id.strip().isdigit():
            return int(last_event_id.strip())
        return 0

    async def _follow(self, trace_id: str, last_sequence: int, first: TraceEventsDTO) -> AsyncIterator[str]:
        """The events of a message as server-sent events: the replay first, then each new event as soon as it is written. The wait is asked of the store in slices of a few
        seconds (an event wakes it at once), so a quiet message holds no worker thread for long and a client that went away is noticed within one slice."""
        answer = first
        silent_slices = 0
        while True:
            for event in answer.events:
                yield event_message(event)
                last_sequence = event.sequence
                silent_slices = 0
            if answer.ended and last_sequence >= answer.last_sequence:
                yield named_message("end", {"trace_id": trace_id, "last_seq": last_sequence})
                return
            if not answer.events:
                silent_slices += 1
                if silent_slices >= SILENT_SLICES_PER_KEEP_ALIVE:
                    silent_slices = 0
                    yield KEEP_ALIVE
            try:
                answer = await anyio.to_thread.run_sync(
                    self.trace_port.wait_for_events,
                    trace_id,
                    last_sequence,
                    WAIT_SLICE_SECONDS,
                )
            except Exception:
                yield named_message("lost", {"trace_id": trace_id, "last_seq": last_sequence})
                return
            if not answer.found:
                yield named_message("lost", {"trace_id": trace_id, "last_seq": last_sequence})
                return
