import hmac
from dataclasses import asdict
from functools import partial
from typing import Callable

import anyio.to_thread
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from client_connection.application.ports.outbound.configuration_admin_port import ConfigurationAdminPort
from client_connection.infrastructure.inbound.http.envelope import Envelope
from contracts.api.common.envelope import ApiEnvelope
from session_runtime.application.dtos.inbound.configuration.definition_content_dto import DefinitionContentDTO

UNAUTHORIZED = 401


# Used by: `new_app()`.
# Path: composition_root/dependencies/client_connection/routes_dependencies.py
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

    def _authorized(self, request: Request) -> bool:
        header = request.headers.get("authorization", "")
        scheme, _, given = header.partition(" ")
        if scheme.lower() != "bearer" or not given:
            return False
        return hmac.compare_digest(
            given.strip().encode("utf-8"),
            self._token,
        )

    @staticmethod
    def _refusal() -> JSONResponse:
        return JSONResponse(
            status_code=UNAUTHORIZED,
            content=ApiEnvelope.failure("admin", "Unauthorized.", UNAUTHORIZED).to_dict(),
        )

    async def _handle(self, request: Request, action: str, call: Callable) -> JSONResponse:
        if not self._authorized(request):
            return self._refusal()
        try:
            answer = await anyio.to_thread.run_sync(call)
            return Envelope.success(
                action,
                answer.message,
                asdict(answer),
                ok=answer.success,
            )
        except Exception as handling_error:
            return Envelope.failure(
                action,
                f"Failed to {action.replace('_', ' ')}: {str(handling_error)}",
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
