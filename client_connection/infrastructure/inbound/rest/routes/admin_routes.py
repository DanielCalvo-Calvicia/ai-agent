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
CONFLICT = 409
PRICE_LIST = "price_list"
DEFINITION_EXISTS = "DEFINITION_EXISTS"
CREATE_ONLY_HEADER = "if-none-match"       # `If-None-Match: *` on a PUT means: create it, never replace one


# Used by: `RestHandler`.
# Path: client_connection/infrastructure/inbound/rest/rest_handler.py
# Used for: The admin door over HTTP: `PUT`, `GET` and `DELETE /admin/definitions/{pack}/{kind}/{name}`, `GET /admin/definitions/{pack}/{kind}`, the same for
# the price list with no pack (`/admin/prices/{name}`, `GET /admin/prices`) and `POST ...
class AdminRoutes:
    """The admin door over HTTP: `PUT`, `GET` and `DELETE /admin/definitions/{pack}/{kind}/{name}`, `GET /admin/definitions/{pack}/{kind}`, the same for the price list with no pack
    (`/admin/prices/{name}`, `GET /admin/prices`) and `POST /admin/reload`. A definition belongs to a pack (ADR-025). They are registered ONLY when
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
            status_code = 200
            if answer.error_code == DEFINITION_EXISTS:
                status_code = CONFLICT
            return Envelope.success(
                action,
                answer.message,
                asdict(answer),
                ok=answer.success,
                code=status_code,
            )
        except Exception as handling_error:
            return map_error(
                action,
                handling_error,
            )

    def register(self) -> None:
        @self.app.put(
            "/admin/definitions/{pack}/{kind}/{name:path}",
            tags=["Admin"],
            summary="Add or replace a definition of a pack",
            description="Adds or replaces a definition of a pack while the service runs (kind: profile, flow, step, model_set, mcp_server, prompt or state_fields). The body is "
                        "`{\"content\": ...}`. The definition is checked with the rules of the start, inside its pack, before any file changes; one that does not validate changes nothing "
                        "and `data.problems` says why. With `If-None-Match: *` it only CREATES: when a definition of that name exists the answer is `409` with `error_code` "
                        "`DEFINITION_EXISTS` and nothing changes. `PACK_NOT_FOUND` for a pack that does not exist; `PACK_READ_ONLY` for a pack installed as a package. Needs "
                        "`Authorization: Bearer <AI_AGENT_ADMIN_TOKEN>`.",
        )
        async def upsert_definition(pack: str, kind: str, name: str, body: DefinitionContentDTO, request: Request):
            create_only = request.headers.get(CREATE_ONLY_HEADER, "").strip() == "*"
            return await self._handle(
                request,
                "upsert_definition",
                partial(
                    self.admin_port.upsert_definition,
                    kind,
                    name,
                    body.content,
                    create_only,
                    pack,
                ),
            )

        @self.app.delete(
            "/admin/definitions/{pack}/{kind}/{name:path}",
            tags=["Admin"],
            summary="Remove a definition of a pack",
            description="Removes a definition. One that something still needs (a flow a profile runs, a step a flow lists...) is refused and nothing changes.",
        )
        async def remove_definition(pack: str, kind: str, name: str, request: Request):
            return await self._handle(
                request,
                "remove_definition",
                partial(self.admin_port.remove_definition, kind, name, pack),
            )

        @self.app.get(
            "/admin/definitions/{pack}/{kind}/{name:path}/dependents",
            tags=["Admin"],
            summary="The definitions of a pack that use this one",
            description="`data.names` lists, as `<kind>/<name>`, what uses the definition inside the pack: a prompt its steps, a step the flows and the profiles with their own steps that list "
                        "it, a flow the profiles that run it, a model set or an MCP server the profiles and flows that name it. `DEFINITION_NOT_FOUND` when there is no such definition.",
        )
        async def dependents_of(pack: str, kind: str, name: str, request: Request):
            return await self._handle(
                request,
                "dependents_of",
                partial(self.admin_port.dependents_of, kind, name, pack),
            )

        @self.app.get(
            "/admin/definitions/{pack}/{kind}/{name:path}",
            tags=["Admin"],
            summary="Read a definition of a pack",
            description="The content of a definition as it is stored.",
        )
        async def read_definition(pack: str, kind: str, name: str, request: Request):
            return await self._handle(
                request,
                "read_definition",
                partial(self.admin_port.read_definition, kind, name, pack),
            )

        @self.app.get(
            "/admin/definitions/{pack}/{kind}",
            tags=["Admin"],
            summary="List the definitions of a kind of a pack",
            description="The names of the definitions of a kind in a pack.",
        )
        async def list_definitions(pack: str, kind: str, request: Request):
            return await self._handle(
                request,
                "list_definitions",
                partial(self.admin_port.list_definitions, kind, pack),
            )

        @self.app.put(
            "/admin/prices/{name:path}",
            tags=["Admin"],
            summary="Add or replace a price list",
            description="The prices belong to the providers, not to a pack: they live in the global `resources/config/` and are read again on every message. The body is `{\"content\": ...}`.",
        )
        async def upsert_price_list(name: str, body: DefinitionContentDTO, request: Request):
            return await self._handle(
                request,
                "upsert_definition",
                partial(
                    self.admin_port.upsert_definition,
                    PRICE_LIST,
                    name,
                    body.content,
                    False,
                    "",
                ),
            )

        @self.app.delete(
            "/admin/prices/{name:path}",
            tags=["Admin"],
            summary="Remove a price list",
            description="Removes a price list file of the global `resources/config/`.",
        )
        async def remove_price_list(name: str, request: Request):
            return await self._handle(
                request,
                "remove_definition",
                partial(self.admin_port.remove_definition, PRICE_LIST, name, ""),
            )

        @self.app.get(
            "/admin/prices/{name:path}",
            tags=["Admin"],
            summary="Read a price list",
            description="The content of a price list as it is stored.",
        )
        async def read_price_list(name: str, request: Request):
            return await self._handle(
                request,
                "read_definition",
                partial(self.admin_port.read_definition, PRICE_LIST, name, ""),
            )

        @self.app.get(
            "/admin/prices",
            tags=["Admin"],
            summary="List the price lists",
            description="The names of the price lists.",
        )
        async def list_price_lists(request: Request):
            return await self._handle(
                request,
                "list_definitions",
                partial(self.admin_port.list_definitions, PRICE_LIST, ""),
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
