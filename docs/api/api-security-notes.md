# API security notes: who can reach whose data

Companion of [`openapi.json`](openapi.json) (OpenAPI 3.1, 11 operations). Written on 2026-12-01 by reading the code of branch `feature_ui_web`; **the service was not run or called**. Every claim has a file and line; where the code did not settle it, it says UNKNOWN. The audience is the gateway that will overwrite identity fields from the caller's login: it needs to know exactly which fields exist and what the service does with them.

## 1. The short version

1. **Nothing on `/session/*` is authenticated and nothing is owned.** No header, cookie or token identifies the caller. A session is found **only** by its `session_id` ([`message_service.py:85`](../../session_runtime/application/runtime/session/message_service.py), [`session_service.py:74-85`](../../session_runtime/application/runtime/session/session_service.py)).
2. **`user_id` is required but does nothing.** It is length-checked (3 to 128) in [`base_request_dto.py:19`](../../session_runtime/application/dtos/inbound/base/base_request_dto.py) and then never read (a search of `client_connection`, `session_runtime`, `engine` and `composition_root` finds no other use). It is not stored in the session. **Overwriting `user_id` at the gateway protects nothing by itself.**
3. **`username` and `email` are stored in the session at `/session/start` and never compared again.** They are not an owner check.
4. **The only thing that binds a session to a person is the secrecy of the `session_id`** (a random UUID v4, `uuid.uuid4()`, [`uuid_ids.py`](../../engine/infrastructure/outbound/ids/uuid_ids.py)). If it leaks, anyone can use it. The gateway must keep its own table `session_id -> verified user` and check it on every `/session/message` and `/session/end`, because the service will not.
5. **Customer data is selected by the words of the message, not by any field.** The profiles `dynamics`, `dynamics_fast`, `dynamics_fast_triage` and `special` can call read-only Business Central tools whose arguments (`customer_no`, `order_no`, `shipment_no`) are picked by the model from the user's text. The API has no customer field to overwrite, so **the gateway cannot fix this by rewriting a field**: it has to decide who may use those profiles at all, and/or inspect or constrain the text.
6. **`profile` and `token` are one shared secret per profile, not per user.** The code itself says the token is "a check against a mistake, not access control" ([`decide_access.py`](../../session_runtime/domain/base_objects/session_objects/profile_access/helpers/decide_access.py), Q08-8). The gateway should choose `profile` and `token` itself and **never accept them from the end user.**

## 2. How a session id is created, tied to a user, and what happens to a stranger

**Creation.** `POST /session/start` calls `UuidIds.new_session_id()` = `str(uuid.uuid4())` (122 random bits) and `SessionRegistry.add(Session.start(session_id, username, email, session_name))` ([`session_service.py:42-57`](../../session_runtime/application/runtime/session/session_service.py)). The registry is an in-memory dict behind a lock ([`session_registry.py`](../../session_runtime/application/runtime/session/session_registry.py)): lost on restart, **no expiry, no limit per user, no limit in total** (a caller can start sessions without end; UNKNOWN whether the pod limits memory).

**Tie to the user.** `Session.user` holds `username` and optional `email` exactly as the client sent them (shape-checked only; [`session.py`](../../session_runtime/domain/base_objects/session_objects/session/session.py), [`user.py`](../../session_runtime/domain/base_objects/session_objects/user/user.py)). Nothing reads them to decide anything. They are only shown as `user_name` by the optional internal dashboard ([`registry_sessions.py:31`](../../session_runtime/application/runtime/session/registry_sessions.py)). The caller is not recorded at all (no IP, no header).

**A stranger who has a valid `session_id`** (verified by reading the code, not by running it):

| Action | What happens | Evidence |
|---|---|---|
| `POST /session/message` | The message runs **inside the victim's session**: it sees the history (last `AI_AGENT_HISTORY_TURNS` exchanges, so earlier replies and anything an earlier tool call said), adds to it, and can resume or discard the victim's waiting question. | `message_service.py:85`, `:122`, `:168-186` |
| answer a waiting question | Needs `session_id` + the `pause_id` + the same profile and token. The `pause_id` is a random UUID hex returned to the owner; also unguessable, also not tied to a user. | `message_service.py:175-182`, `resolve_waiting_question.py` |
| discard a waiting question | Any message that names a profile and has no `pause_id` throws the waiting question away (`discarded_pause: true` in the answer). | `session.py` `resolve_pause`, `resolve_waiting_question.py` |
| `POST /session/end` | The session is deleted. The owner's next message gets `SESSION_NOT_FOUND`. | `session_service.py:73-85` |

**A stranger with an unknown id:** `/session/message` answers HTTP 200, envelope status `error`, `data.error_code: "SESSION_NOT_FOUND"` (`message_service.py:86-91`). `/session/end` answers HTTP 200, envelope status `success` (!), `data.success: false`, `data.error_code: "SESSION_NOT_FOUND"`. The difference between "found" and "not found" is an oracle, but only useful with a UUID v4 that is not guessable. A `/session/end` for an unknown id still tells the dashboard counters a session ended (`session_service.py:77-78` runs before the check).

## 3. Operations where changing one input value reaches another person's data

Both are "no ownership check". Evidence is in the code lines above and in the `x-ownership-check` of each operation.

| # | Operation(s) | Input to change | What the caller gets or changes |
|---|---|---|---|
| F1 | `POST /session/message` (all 9 profile operations) | `session_id` of another user | Talks inside that user's conversation: the replies can draw on that user's history; the exchange is added to it; a waiting question can be resumed or discarded. **High if a `session_id` can leak** (logs, URLs, shared devices, the gateway's own logs). The service can never tell. |
| F2 | `POST /session/end` | `session_id` of another user | Ends someone else's conversation (denial of service of that chat; history lost). |
| F3 | `POST /session/message` with `dynamics-dynamics`, `dynamics-dynamics_fast`, `dynamics-dynamics_fast_triage`, `dynamics-special` | the customer number (or order or shipment number) **written in `message`** | Business Central read-only data of **any customer** the text names: order lists and status (`customer_orders`, `order_status`), customer card (`customer_card`), SEUR shipments (`shipment_tracking`, `order_shipments`, `shipment_status`) ([`packs/dynamics/mcps/dynamics_microservice.json`](../../packs/dynamics/mcps/dynamics_microservice.json) `allowed_tools`). Names, e-mails, phones and addresses are masked as `HIDDEN` before the model sees the answer ([`masking.py`](../../engine/infrastructure/outbound/mcp/execution/masking.py)), but customer and order codes, dates, amounts and states are kept and can be said in the reply. No customer identity is bound to a session or injected into a tool call (a search of the code for `customer` finds only masking, the MCP parameter object, the direct-call object and the job code). The Go service behind `DYNAMICS_MCP_URL` uses no authentication either (`docs/api/api.md`, "Tools consumed"). **This is the most serious finding for a customer-facing gateway.** The MCP server's own filtering is outside this repository: UNKNOWN. |
| F4 | same operations | `profile` + `token` | A caller that knows (or is given) the token of `dynamics-dynamics` can reach customer data. The token is one per profile for everybody ([`decide_access.py`](../../session_runtime/domain/base_objects/session_objects/profile_access/helpers/decide_access.py): "a check against a mistake, not access control"). The SHA-256 of each token is stored in `packs/<pack>/profiles/*.json` in the repository (hashes only; not copied here). |

For F3 the only ways to constrain customer scope are outside the fields of this API: choose which profile a user may call, build the message server-side, or add a scoped MCP server. Overwriting `user_id`, `username` or `email` does not help.

## 4. Identity values the service believes without checking

| Field | Operation | What the service does with it |
|---|---|---|
| `username` | `/session/start` | Believed. Stored; only checked not blank. Shown as `user_name` in the dashboard when enabled. |
| `email` | `/session/start` | Believed. Stored; only checked to look like `name@domain`. |
| `session_name` | `/session/start` | Believed. A label that groups the messages in Langfuse and the metrics. |
| `session_id` | `/session/message`, `/session/end` | Believed completely: it is the only key. |
| `pause_id` | `/session/message` | Checked against the question waiting **in that session** (not against a user). |
| `client` | `/session/message` | Believed. Free label for metrics (max 64). |
| `message` (customer number inside it) | `/session/message` with tool profiles | Believed; picks which customer is queried (F3). |
| `profile` | `/session/message` | **Validated**: must be a valid name, exist and be enabled; unknown, disabled and wrong-token cases give the same `INVALID_PROFILE`. |
| `token` | `/session/message` | **Validated**: SHA-256 equality against the profile's hash, constant time. Ignored for `default`, which needs none. Never logged; removed from the `message_accepted` trace event. |
| `inputs` | `/session/message` | **Validated** against the profile's allowed names and types; treated as data, never as instructions. Carries no identity: the fields are parts of a `Response` or `reply` / `speech_seconds`. Ignored when the message answers a waiting question. |
| `return` | `/session/message` | Validated (`text` or `full`). Alias: the body may also use `return_` (`populate_by_name=True`). |
| `user_id` | all three | **Ignored** (length-checked only). Required by the model, so a gateway still has to send something of 3 to 128 characters. |
| `metadata`, `timestamp` | all three | Accepted and ignored. |
| `request_id`, `correlation_id` | all three | Tracing ids. `request_id` becomes the trace id when traces are enabled. Not identities. |
| `traceparent`, `X-Correlation-Id` headers | all three | Read by the `shared_logging` tracing middleware (vendored wheel); tracing only. |

Unknown fields in the body are a 422 (`extra="forbid"`), so a gateway cannot add its own fields (such as a verified subject) to the body; it can only overwrite the existing ones, or pass them in a header that this service ignores.

## 5. Other findings

- **Error model.** HTTP 200 for every request the service understood, **including failures**. `/session/message` marks a failure with envelope `status: "error"` (and `data.success: false`); `/session/start` and `/session/end` keep envelope `status: "success"` and only `data.success` / `data.error_code` tell a failure. 422 (FastAPI's own `{"detail": [...]}`, not the envelope) for a malformed body; 500 (envelope) for a crash. A gateway that maps "HTTP 200" to "ok" will treat refusals as success. Codes: see `x-error-codes` in the OpenAPI file.
- **422 echoes the input.** FastAPI's detail items carry an `input` field with the offending value. For a too long `token` (over 256 characters) that would echo the token to the caller that sent it. Low risk (the caller already has it); noted because the service otherwise never repeats a token.
- **Internal routes exist behind switches.** `/admin/*` (read, write and delete the definitions of the agent, including profiles, tokens' hashes, prompts and MCP servers), `/internal/dashboard/*` (lists open sessions with `session_id` and `user_name`) and `/internal/traces*` (traces hold the user's words, prompts and tool arguments) exist only with their own `AI_AGENT_INTERNAL_*` variable and `AI_AGENT_ADMIN_TOKEN` (`rest_handler.py`). **The gateway must not route these paths**, and no deployed environment should set the variables. `/docs`, `/redoc` and `/openapi.json` need `AI_AGENT_INTERNAL_DOCS=1`.
- **Third parties.** Langfuse, when its keys are set, receives the user's text, prompts and answers (`CLAUDE.md`, `docs/security/security.md`). A gateway that forwards personal data in `message` sends it there.
- **No rate limit on the service.** Each message costs LLM calls; `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` limits only tool calls. UNKNOWN whether anything in front of the service limits it.

## 6. Summary table

| Operation | Identity inputs | Returns data of | Ownership check |
|---|---|---|---|
| `POST /session/start` | `user_id` (ignored), `username`, `email` (stored, unchecked), `session_name` | no personal or customer data (a new random id) | no (nothing to check; later checks do not use these values) |
| `POST /session/end` | `session_id`, `user_id` (ignored) | no personal or customer data | **no**: any holder of the id ends the session |
| `POST /session/message` `#profile=default` | `session_id`, `user_id` (ignored), `pause_id`, `client` | no data of any system; the session's history, found by `session_id` without checking whose it is | **no** |
| `#profile=identification` | `session_id`, `profile`, `token`, `user_id` (ignored) | same as above (classification of the text) | **no** |
| `#profile=chat` | `session_id`, `profile`, `token`, `inputs.user_goal`, `inputs.task_category` | same | **no** |
| `#profile=movement` | `session_id`, `profile`, `token` | same (arm movements) | **no** |
| `#profile=gesture` | `session_id`, `profile`, `token`, `inputs.reply` | same (a gesture) | **no** |
| `#profile=special` | `session_id`, `profile`, `token`, free text | the customer the text names, via every configured tool; plus the session history | **no**, and no customer binding |
| `#profile=dynamics` | `session_id`, `profile`, `token`, free text | the customer the text names (Business Central, read-only); plus the session history | **no**, and no customer binding |
| `#profile=dynamics_fast` | `session_id`, `profile`, `token`, `inputs.user_goal`, `inputs.task_category`, free text | the customer the text names, one tool call | **no**, and no customer binding |
| `#profile=dynamics_fast_triage` | `session_id`, `profile`, `token`, free text | the customer the text names, one tool call | **no**, and no customer binding |

## 7. Questions for the maintainer (UNKNOWN)

1. Does the service behind `DYNAMICS_MCP_URL` (`dynamics_microservice`) restrict by caller or by customer in any way, or is `customer_no` accepted for any customer? This repository cannot show it ("no authentication", `docs/api/api.md`).
2. Is `data.flow` for `dynamics_fast_triage` really `dynamics_fast_triage`? `docs/api/api.md` says a profile with its own steps reports its own name; I did not trace it in the code.
3. What are the exact shapes of the structured `inputs` sections (`user_goal`, `task_category`, `intent`, `constraints`, `missing_information`, `next_step`)? They are read by `Response.from_sections` and documented in this file only as "a section of a Response" (UNKNOWN here; source: `packs/<pack>/schema/response/general/full.schema.json`).
4. Which pods or sidecars sit between the gateway and the service in K3s (network policy, rate limits, memory limits on the in-memory session registry)? Not visible from the code.
5. Is `traceparent` / `X-Correlation-Id` the complete list of headers the middleware reads? Read from the vendored wheel `shared_logging-0.1.0` (it also names `x-trace-id`, probably for the answer).
6. Do you want the profile list in `openapi.json` to follow the files in `packs/<pack>/profiles/` (it does today: nine profiles on 2026-12-01)? Profiles can be added at run time by the admin routes, which would not be reflected.
7. Will the gateway hold `profile` tokens? Today they are only SHA-256 hashes in the repository; the plain tokens are known to the clients that call the service (Orchestrator).
