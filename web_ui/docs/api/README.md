# API of this project's server

The routes the browser calls on its own origin (`src/app/api/v1/**/route.ts`, T-13.10). The web server holds `AI_AGENT_ADMIN_TOKEN` and calls the service; the browser never sees the token and no CORS is opened on the service. **One route file, one contract and one handler each; there is no generic forwarder and a path that is not listed is a 404 of the web server.** The contracts are in `src/contracts/api/v1/`, the handlers in `src/infrastructure/inbound/api-http/`.

Every `POST` and `DELETE` is checked for its origin (`Sec-Fetch-Site` must be `same-origin`, or `Origin` must be this site), the body must be `application/json`, at most 64 KB, and every body is strict (a field it does not know is `400`). Every answer is `Cache-Control: no-store`; every `/api` answer carries the policy `default-src 'none'`.

| Path | Method | Calls on the service | Use case |
|---|---|---|---|
| `/api/v1/switches` | GET | `/health` and a probe of each internal group (a 404 means its switch is off; 200 or 401 means it exists) | `ReadSwitchStatus` |
| `/api/v1/sessions/start` | POST | `POST /session/start` (no token) | `StartSession` |
| `/api/v1/sessions/message` | POST | `POST /session/message`, body as built by the page plus `client` and `request_id`; the answer is the envelope untouched plus `elapsedMs` | `SendMessage` |
| `/api/v1/sessions/end` | POST | `POST /session/end` | `EndSession` |
| `/api/v1/dashboard/{view}` (`?name=` for one entry of `profiles`, `flows`, `steps`) | GET | `/internal/dashboard/<view>`; `view` is one of the ten of the closed list | `ReadView` |
| `/api/v1/dashboard/prompt-preview` (`?profile=&step=`) | GET | `/internal/dashboard/prompts/preview` | `PreviewPrompt` |
| `/api/v1/traces` (`?sessionId=`) | GET | `/internal/traces` | `ListTraces` |
| `/api/v1/traces` | DELETE | `DELETE /internal/traces` | `ForgetTraces` |
| `/api/v1/traces/{id}` | GET | `/internal/traces/{id}`: the answer is `{tree, events}`: the **tree** the server built from the events and the events, which a node names by sequence number | `ReadTrace` |
| `/api/v1/traces/{id}` | DELETE | `DELETE /internal/traces/{id}` | `ForgetTraces` |
| `/api/v1/traces/{id}/stream` (`?after=`, header `Last-Event-ID`) | GET (SSE) | `/internal/traces/{id}/stream`, passed through unread | `FollowTrace` (in the browser, with `EventSource`) |
| `/api/v1/definitions/{kind}` | GET | `GET /admin/definitions/{kind}` (the names) | `ListDefinitionNames` |
| `/api/v1/definitions/{kind}` | POST | `{name, tag, withChain, content?}` (`content` is what the form edited of the definition itself): one `PUT /admin/definitions/{kind}/<name>_<tag>` with `If-None-Match: *` per definition of the chain, in dependency order, rolled back on a refusal | `CreateTaggedDefinition` |
| `/api/v1/definitions/{kind}/{name}` | GET | `GET /admin/definitions/{kind}/{name}` | `ReadDefinition` |
| `/api/v1/definitions/{kind}/{name}` | DELETE | `DELETE /admin/definitions/{kind}/{name}`, only for a name ending in `_v<major>-<minor>` | `RemoveTaggedDefinition` |
| `/api/v1/definitions/{kind}/{name}/dependents` | GET | `GET /admin/definitions/{kind}/{name}/dependents` | `ListDependents` |

A definition `{name}` is one URL segment, encoded: a prompt name such as `prompts/7_draft.txt` is sent as `prompts%2F7_draft.txt`.

## Errors

Every non-2xx answer is `{"error": {"code", "cause"?, "chain"?}}` and nothing else: **never a message, a value or a header of the service**. `code` is one of `API_ERROR_CODES`; `cause` is the code of the failure underneath it (so a view whose switch is off is `{"code": "ReadViewFailed", "cause": "SwitchOff"}` and the page can say which switch); `chain` appears only when a chain of tagged copies was refused: the definition refused, its code, what was removed again and what could not be. `problems` (also inside `chain`) are the reasons the service gave for refusing a definition: they describe the definition, never a value of a user. The status is the one of the failure underneath: `400` a request or a name the domain refuses, `401` no admin token (or the service refused it), `403` another origin, `404` the switch is off or the thing is not there, `405` another method, `409` a name that exists or a refused chain, `422` the service refused the request, `502` the service cannot be reached or answered in a shape the contract does not know, `500` anything else.

## Checked against the service

`tests/contracts/agent-contracts.test.ts` checks the contracts of the service's answers against **recordings of its real answers** (`tests/contracts/recorded/`, made by running the service app in process on the real files with scripted models, so no real model was called) and checks that the domain accepts every event it really writes and builds the whole tree from them. The list of error codes is checked against every sentinel of the domain and the application. The comparison with `/openapi.json` (`npm run contracts:check`, only with `AI_AGENT_INTERNAL_DOCS=1`) is not built; the recordings are the check (T-13.15 records them again against a service that is running).
