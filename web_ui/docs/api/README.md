# API of this project's server

The routes the browser calls on its own origin (`src/app/api/v1/**/route.ts`, T-13.10). The web server holds `AI_AGENT_ADMIN_TOKEN` and calls the service; the browser never sees the token and no CORS is opened on the service. **One route file, one contract and one handler each; there is no generic forwarder and a path that is not listed is a 404 of the web server.** The contracts are in `src/contracts/api/v1/`, the handlers in `src/infrastructure/inbound/api-http/`.

Every `POST` and `DELETE` is checked for its origin (`Sec-Fetch-Site` must be `same-origin`, or `Origin` must be this site), the body must be `application/json`, at most 64 KB, and every body is strict (a field it does not know is `400`). Every answer is `Cache-Control: no-store`; every `/api` answer carries the policy `default-src 'none'`.

| Path | Method | Calls on the service | Use case |
|---|---|---|---|
| `/api/v1/switches` | GET | `/health` and a probe of each internal group (a 404 means its switch is off; 200 or 401 means it exists) | `ReadSwitchStatus` |
| `/api/v1/sessions/start` | POST | `POST /session/start` (no token) | `StartSession` |
| `/api/v1/sessions/message` | POST | `POST /session/message`, body as built by the page plus `client` and `request_id`; the `profile` (`<pack>-<profile>`, e.g. `default-default`) is compulsory: with none the server answers `ProfileRequired` (400) before any call, as the service would (`PROFILE_REQUIRED`); the answer is the envelope untouched plus `elapsedMs` | `SendMessage` |
| `/api/v1/sessions/end` | POST | `POST /session/end` | `EndSession` |
| `/api/v1/dashboard/{view}` (`?name=` for one entry of `profiles`, `flows`, `steps`; a profile is named by its public name `<pack>-<profile>`) | GET | `/internal/dashboard/<view>`; `view` is one of the ten of the closed list. In pack mode the entries of `profiles`, `flows` and `steps` carry `pack` (and `local_name`; the `name` of a profile is public, of a flow or step `<pack>/<name>`), `models`, `prompts` and `schemas` answer `{by_pack: {<pack>: <the view of that pack>}}` (the page shows one group of tables per pack; an answer with no `by_pack` is shown as one group), `configuration` adds `packs`; the tables of `profiles`, `flows` and `steps` have a `pack` column and a pack filter | `ReadView` |
| `/api/v1/dashboard/prompt-preview` (`?profile=&step=`) | GET | `/internal/dashboard/prompts/preview` (`profile` is the public name `<pack>-<profile>`) | `PreviewPrompt` |
| `/api/v1/traces` (`?sessionId=`) | GET | `/internal/traces` | `ListTraces` |
| `/api/v1/traces` | DELETE | `DELETE /internal/traces` | `ForgetTraces` |
| `/api/v1/traces/{id}` | GET | `/internal/traces/{id}`: the answer is `{tree, events}`: the **tree** the server built from the events and the events, which a node names by sequence number | `ReadTrace` |
| `/api/v1/traces/{id}` | DELETE | `DELETE /internal/traces/{id}` | `ForgetTraces` |
| `/api/v1/traces/{id}/stream` (`?after=`, header `Last-Event-ID`) | GET (SSE) | `/internal/traces/{id}/stream`, passed through unread | `FollowTrace` (in the browser, with `EventSource`) |
| `/api/v1/definitions/{pack}/{kind}` | GET | `GET /admin/definitions/{pack}/{kind}` (the names; for `price_list`, which belongs to no pack, `GET /admin/prices`) | `ListDefinitionNames` |
| `/api/v1/definitions/{pack}/{kind}` | POST | `{name, tag, withChain, content?}` (`content` is what the form edited of the definition itself): one `PUT /admin/definitions/{pack}/{kind}/<name>_<tag>` with `If-None-Match: *` per definition of the chain, in dependency order, rolled back on a refusal; the chain stays inside the one pack | `CreateTaggedDefinition` |
| `/api/v1/definitions/{pack}/{kind}/{name}` | GET | `GET /admin/definitions/{pack}/{kind}/{name}` | `ReadDefinition` |
| `/api/v1/definitions/{pack}/{kind}/{name}` | DELETE | `DELETE /admin/definitions/{pack}/{kind}/{name}`, only for a name ending in a tag (`_v<major>-<minor>`; for a profile `_v<major>_<minor>`) | `RemoveTaggedDefinition` |
| `/api/v1/definitions/{pack}/{kind}/{name}/dependents` | GET | `GET /admin/definitions/{pack}/{kind}/{name}/dependents` | `ListDependents` |

`{pack}` is a pack name (`[a-z0-9_]`, as the service names them; the page offers the packs found in the `pack` of the profiles view). The service refuses a pack it does not have (`PACK_NOT_FOUND`) and a write into a pack installed as a package (`PACK_READ_ONLY`); both come back as an HTTP 200 with `success: false` and are mapped here to `PackNotFound` (404) and `PackReadOnly` (422). A `price_list` belongs to no pack: the `{pack}` of its paths is ignored and the service's `/admin/prices` routes are used. A **profile** is named `<pack>-<profile>` in the service's public routes, but its definition inside a pack is its local name, which allows no `-`; so the tagged copy of the profile `chat` is `chat_v1_0` (other kinds keep `_v1-0`).

A definition `{name}` is one URL segment, encoded: a prompt name such as `prompts/7_draft.txt` is sent as `prompts%2F7_draft.txt`.

## Errors

Every non-2xx answer is `{"error": {"code", "cause"?, "chain"?}}` and nothing else: **never a message, a value or a header of the service**. `code` is one of `API_ERROR_CODES`; `cause` is the code of the failure underneath it (so a view whose switch is off is `{"code": "ReadViewFailed", "cause": "SwitchOff"}` and the page can say which switch); `chain` appears only when a chain of tagged copies was refused: the definition refused, its code, what was removed again and what could not be. `problems` (also inside `chain`) are the reasons the service gave for refusing a definition: they describe the definition, never a value of a user. The status is the one of the failure underneath: `400` a request or a name the domain refuses, `401` no admin token (or the service refused it), `403` another origin, `404` the switch is off or the thing is not there, `405` another method, `PackNotFound` is `404`, `PackReadOnly` `422`, `ProfileRequired` and `DefinitionPackInvalid` `400`, `409` a name that exists or a refused chain, `422` the service refused the request, `502` the service cannot be reached or answered in a shape the contract does not know, `500` anything else.

## Checked against the service

`tests/contracts/agent-contracts.test.ts` checks the contracts of the service's answers against **recordings of its real answers** (`tests/contracts/recorded/`, made by running the service app in process on the real files with scripted models, so no real model was called) and checks that the domain accepts every event it really writes and builds the whole tree from them. The list of error codes is checked against every sentinel of the domain and the application. The comparison with `/openapi.json` (`npm run contracts:check`, only with `AI_AGENT_INTERNAL_DOCS=1`) is not built; the recordings are the check (T-13.15 records them again against a service that is running).
