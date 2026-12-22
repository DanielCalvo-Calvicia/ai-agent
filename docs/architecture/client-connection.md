# The client connection (`client_connection/`)

**How the outside world reaches the service** (epic T-12, [PR-006](../proposals/PR-006_engine-and-session-runtime-tree.md)). It is the HTTP side: the FastAPI routes, the envelope of every answer and the admin routes. It has no domain of its own. It reaches the session runtime only through its own port, `SessionRuntimePort` (and `ConfigurationAdminPort` for the admin routes), answered by an adapter that calls the runtime's inbound door.

It holds:

- **the REST adapter** (`infrastructure/inbound/rest/`, the folders of `dynamics_microservice/internal/infrastructure/inbound/rest`): `rest_handler.py` (`RestHandler` declares the endpoints), `routes/` (`SessionRoutes`: `POST /session/start`, `/message`, `/end`; `HealthRoutes`: `GET /health`, `/available`; `AdminRoutes`: only when `AI_AGENT_INTERNAL_ADMIN=1` and `AI_AGENT_ADMIN_TOKEN` are set), `errors/` (`map_error`, `unauthorized`), `helpers/` (`HttpAddress`, the bearer-token check, the OpenAPI answers) and `response/` (the `Envelope`, the session answers);
- **its mappers** (`application/mappers/`): `with_correlation_id` (the id that follows a request across the services) and `MessageAnswer` (the `data` of the answer of a message);
- **its ports and adapters to the runtime** (`application/ports/outbound/`, `infrastructure/outbound/session_runtime_link/`).

The HTTP contract is in [api.md](../api/api.md). The requests and answers are the inbound DTOs of the session runtime, which are also the contract of the routes.

The tree below is generated from the files (`python scripts/describe_layers.py --write`); the sentence after each file is the first sentence of its docstring.

<!-- layers:begin client_connection -->
```
client_connection/application/
    mappers/
        inbound/
            http_request_mapper.py           What the client adds to the request of a route before the runtime sees it: the correlation id that follows a request across the services.
        outbound/
            message_answer.py                The `data` of the answer of /session/message: the reply, the movements to run (the ones asked for, or the gesture of the reply) and which flow answ...
    ports/
        outbound/
            configuration_admin_port.py      What the client (the admin routes) asks of the session runtime to change what the agent is made of while it runs.
            dashboard_read_port.py           What the client (the dashboard routes) asks of the session runtime: one view by name, optionally one entry of it, and the final system prompt of a...
            session_runtime_port.py          What the client (HTTP) asks of the session runtime: the three operations of a session and whether the service can attempt a message.
            trace_read_port.py               What the client (the trace routes) asks of the session runtime: the kept messages, the events of one after a sequence number, a wait for new events...
client_connection/infrastructure/
    inbound/
        rest/
            rest_handler.py                  Declares which REST endpoints the service exposes and wires each one to its route class in `routes/`; it holds no request-handling logic of its own...
            errors/
                map_error.py                 Turns a failure of a route into the error envelope, and the refusal of an admin call into a 401.
            helpers/
                bearer_token.py              Checks the `Authorization: Bearer` header of an admin call against the token, in constant time.
                http_address.py              The address the HTTP server listens on, read from HTTP_ADDR (the name and the format of dynamics_microservice).
                openapi_responses.py         The OpenAPI description of the answers of a session route.
                server_sent_events.py        How a trace is written for the client: the events as JSON (the wire names of PR-007: `seq`, `t_ms`, `type`) and as server-sent events.
            response/
                envelope.py                  The JSON shape of every answer is the project contract ``ApiEnvelope``; ``data`` is the endpoint's contract dataclass (``contracts.api.microservice...
                session_answers.py           The `data` of the answers of `/session/start` and `/session/end`, made from the answers of the runtime.
            routes/
                admin_routes.py              The admin door over HTTP: `PUT`, `GET` and `DELETE /admin/definitions/{pack}/{kind}/{name}`, `GET /admin/definitions/{pack}/{kind}`, the same for t...
                dashboard_routes.py          The dashboard routes (ADR-023, T-13.6), read-only: `GET /internal/dashboard/{view}` for `sessions`, `profiles`, `flows`, `steps`, `models`, `prompt...
                health_routes.py             GET /health and GET /available.
                session_routes.py            POST /session/start, /session/message and /session/end.
                trace_routes.py              The trace routes (ADR-023, T-13.5): `GET /internal/traces` (`?session_id=`), `GET /internal/traces/{trace_id}` (`?after=<seq>`), `GET /internal/tra...
    outbound/
        session_runtime_link/
            configuration_admin_adapter.py   The client's admin port, answered by the runtime's admin door.
            dashboard_adapter.py             The client's dashboard port, answered by the runtime's dashboard door.
            session_runtime_adapter.py       The client's port to the session runtime, answered by the runtime's session door.
            trace_adapter.py                 The client's trace port, answered by the runtime's trace door.
```
<!-- layers:end client_connection -->
