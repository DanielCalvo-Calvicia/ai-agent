from dataclasses import asdict
from functools import partial
from typing import Callable

import anyio.to_thread
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from client_connection.infrastructure.inbound.rest.errors.map_error import map_error, unauthorized
from client_connection.infrastructure.inbound.rest.helpers.bearer_token import is_authorized
from client_connection.infrastructure.inbound.rest.response.envelope import Envelope
from session_runtime.application.dtos.inbound.configuration.definition_content_dto import DefinitionContentDTO

# Used by: `RestHandler`.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py
# Used for: The admin door over HTTP: `PUT`, `GET` and `DELETE /admin/definitions/{kind}/{name}`, `GET /admin/definitions/{kind}` and `POST /admin/reload`.
class AdminRoutes:
    """The admin door over HTTP: `PUT`, `GET` and `DELETE /admin/definitions/{kind}/{name}`, `GET /admin/definitions/{kind}` and `POST /admin/reload`. They are registered ONLY when
    `AI_AGENT_ADMIN_TOKEN` is set (without it the routes do not exist). Every call must carry `Authorization: Bearer <token>`; the token is compared in constant time and is never
    logged or answered. The routes only translate between HTTP and the `ConfigurationAdminPort`; a definition that does not validate is an error envelope with its problems and
    changes nothing."""

    app: FastAPI
    admin_port: ConfigurationAdminPort
    _token: bytes

    def __init__(self, app: FastAPI, admin_port: ConfigurationAdminPort, token: str) -> None:
        self.app = app
        self.admin_port = admin_port
        self._token = token.encode("utf-8")
        self.register()

    async def _handle(self, request: Request, action: str, call: Callable) -> JSONResponse:
        if not is_authorized(
            request.headers.get("authorization", ""),
            self._token,
        ):
            return unauthorized()
        try:
            answer = await anyio.to_thread.run_sync(call)
            return Envelope.success(
                action,
                answer.message,
                asdict(answer),
                ok=answer.success,
            )
        except Exception as handling_error:
            return map_error(
                action,
                handling_error,
            )

    def register(self) -> None:
        @self.app.put(
            "/admin/definitions/{kind}/{name:path}",
            tags=["Admin"],
            summary="Add or replace a definition",
            description="Adds or replaces a definition of the agent while it runs (kind: profile, flow, step, model_set, mcp_server, prompt, state_fields or price_list). The body is "
                        "`{\"content\": ...}`. The definition is checked with the rules of the start before any file changes; one that does not validate changes nothing and "
                        "`data.problems` says why. Needs `Authorization: Bearer <AI_AGENT_ADMIN_TOKEN>`.",
        )
        async def upsert_definition(kind: str, name: str, body: DefinitionContentDTO, request: Request):
            return await self._handle(
                request,
                "upsert_definition",
                partial(self.admin_port.upsert_definition, kind, name, body.content),
            )

        @self.app.delete(
            "/admin/definitions/{kind}/{name:path}",
            tags=["Admin"],
            summary="Remove a definition",
            description="Removes a definition. One that something still needs (a flow a profile runs, a step a flow lists, `default`...) is refused and nothing changes.",
        )
        async def remove_definition(kind: str, name: str, request: Request):
            return await self._handle(
                request,
                "remove_definition",
                partial(self.admin_port.remove_definition, kind, name),
            )

        @self.app.get(
            "/admin/definitions/{kind}/{name:path}",
            tags=["Admin"],
            summary="Read a definition",
            description="The content of a definition as it is stored.",
        )
        async def read_definition(kind: str, name: str, request: Request):
            return await self._handle(
                request,
                "read_definition",
                partial(self.admin_port.read_definition, kind, name),
            )

        @self.app.get(
            "/admin/definitions/{kind}",
            tags=["Admin"],
            summary="List the definitions of a kind",
            description="The names of the definitions of a kind.",
        )
        async def list_definitions(kind: str, request: Request):
            return await self._handle(
                request,
                "list_definitions",
                partial(self.admin_port.list_definitions, kind),
            )

        @self.app.post(
            "/admin/reload",
            tags=["Admin"],
            summary="Load the files of the configuration again",
            description="Loads and assembles the files again. A result where `default` cannot run is refused and the current configuration stays.",
        )
        async def reload_configuration(request: Request):
            return await self._handle(
                request,
                "reload_configuration",
                self.admin_port.reload_configuration,
            )
