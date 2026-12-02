from functools import partial
from typing import Any, Optional

import anyio.to_thread
from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse

from client_connection.application.ports.outbound.dashboard_read_port import DashboardReadPort
from client_connection.infrastructure.inbound.rest.errors.map_error import map_error, unauthorized
from client_connection.infrastructure.inbound.rest.helpers.bearer_token import is_authorized
from client_connection.infrastructure.inbound.rest.response.envelope import Envelope
from contracts.api.common.envelope import ApiEnvelope
from session_runtime.application.dtos.inbound.dashboard.dashboard_view_dto import DashboardViewDTO

NOT_FOUND = 404


# Used by: `RestHandler`.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py
# Used for: The dashboard routes (ADR-023, T-13.6), read-only: `GET /internal/dashboard/{view}` for `sessions`, `profiles`, `flows`, `steps`, `models`,
# `prompts`, `schemas`, `mcp`, `configuration` and `usage`; `GET ...
class DashboardRoutes:
    """The dashboard routes (ADR-023, T-13.6), read-only: `GET /internal/dashboard/{view}` for `sessions`, `profiles`, `flows`, `steps`, `models`, `prompts`, `schemas`, `mcp`,
    `configuration` and `usage`; `GET /internal/dashboard/{view}/{name}` for one profile, flow or step; and `GET /internal/dashboard/prompts/preview?profile=&step=` for the
    final system prompt of a step (no user data). They are registered ONLY when the dashboard switch is on and the admin token is set (without them the paths answer 404); every
    call needs `Authorization: Bearer <token>`, compared in constant time and never logged or answered. They show no key, no address, no token, no email and no word of a user."""

    app: FastAPI
    dashboard_port: DashboardReadPort
    _token: bytes

    def __init__(self, app: FastAPI, dashboard_port: DashboardReadPort, token: str) -> None:
        self.app = app
        self.dashboard_port = dashboard_port
        self._token = token.encode("utf-8")
        self.register()

    def _allowed(self, request: Request) -> bool:
        return is_authorized(
            request.headers.get("authorization", ""),
            self._token,
        )

    async def _answer(self, action: str, call: Any) -> JSONResponse:
        try:
            view: DashboardViewDTO = await anyio.to_thread.run_sync(call)
        except Exception as handling_error:
            return map_error(action, handling_error)
        if not view.found:
            return JSONResponse(
                status_code=NOT_FOUND,
                content=ApiEnvelope.failure(
                    action,
                    view.message or "Not found.",
                    NOT_FOUND,
                ).to_dict(),
            )
        return Envelope.success(
            action,
            "Dashboard view read.",
            {
                "view": view.view,
                "content": view.content,
            },
        )

    def register(self) -> None:
        @self.app.get(
            "/internal/dashboard/prompts/preview",
            tags=["Internal"],
            summary="The final system prompt of a step",
            description="The system prompt a step of a profile would send: the generic rules, what the robot can do, the date and the prompt of the step with what the profile does to it. "
                        "No user data. Needs the dashboard switch and `Authorization: Bearer`.",
        )
        async def preview_prompt(request: Request, profile: str = Query(
            ...,
            min_length=1,
        ), step: str = Query(
            ...,
            min_length=1,
        )):
            if not self._allowed(request):
                return unauthorized()
            return await self._answer(
                "preview_prompt",
                partial(self.dashboard_port.preview_prompt, profile, step),
            )

        @self.app.get(
            "/internal/dashboard/{view}",
            tags=["Internal"],
            summary="A dashboard view",
            description="One of `sessions`, `profiles`, `flows`, `steps`, `models`, `prompts`, `schemas`, `mcp`, `configuration`, `usage`: what the service is configured with and has "
                        "running, read-only. 404 for another name. Needs the dashboard switch and `Authorization: Bearer`.",
        )
        async def read_view(view: str, request: Request):
            if not self._allowed(request):
                return unauthorized()
            return await self._answer(
                "read_dashboard_view",
                partial(self.dashboard_port.read_view, view, None),
            )

        @self.app.get(
            "/internal/dashboard/{view}/{name}",
            tags=["Internal"],
            summary="One entry of a dashboard view",
            description="One profile, flow or step by name from `profiles`, `flows` or `steps`. 404 when there is none.",
        )
        async def read_entry(view: str, name: str, request: Request):
            if not self._allowed(request):
                return unauthorized()
            return await self._answer(
                "read_dashboard_view",
                partial(self.dashboard_port.read_view, view, name),
            )
