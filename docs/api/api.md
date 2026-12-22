# HTTP API of the service

ai-agent answers over HTTP on port `7998` (`HTTP_ADDR`). Only **Orchestrator** (`orchestrator_microservice`) calls it, once per utterance. Everything below was checked against `client_connection/infrastructure/inbound/rest/` (`routes/session_routes.py`, `routes/health_routes.py`, `routes/admin_routes.py`, `response/envelope.py`, `response/session_answers.py`) and `contracts.api.microservices.ai_agent.session`. Swagger UI is served at `/docs`.

A machine-readable description of the three session routes (one operation per profile of `/session/message`, with what the service does with each identity field) is in [openapi.json](openapi.json), and the findings about ownership are in [api-security-notes.md](api-security-notes.md). Both are written by hand from the code (2026-12-01), not served by `/openapi.json`: when a field of a request changes, change them in the same piece of work.

The service **decides and answers**; it never controls hardware (see [ADR-002](../decisions/ADR-002-agent-decides-orchestrator-acts.md)). It is not an MCP server: it is an MCP **client** (see [architecture](../architecture/architecture.md), section 10).

## Routes

| Method and path | Purpose | State |
|---|---|---|
| `POST /session/start` | Create a session (`username`, optional `email`, optional `session_name`) and get a `session_id` | Built |
| `POST /session/message` | Send `session_id` + `message` (+ `speak_movements`, default `true`; + `profile`, `token`, `inputs`, `return`, `pause_id`, `client`, see below) and get the answer | Built |
| `POST /session/end` | End the session | Built |
| `GET /health` | Liveness; calls no LLM | Built |
| `GET /available` | Whether a provider key or `OLLAMA_URL` is configured; calls no LLM, so it cannot tell if a key is valid. Its answer does not depend on the MCP servers; `AI_AGENT_CHECK_MCP_<NAME>=1` only makes it log (see [monitoring](../operations/monitoring.md)) | Built |
| `GET /internal/dashboard/{view}`, `GET /internal/dashboard/{view}/{name}`, `GET /internal/dashboard/prompts/preview` | The dashboard (ADR-023, T-13.6): everything the service is configured with and has running, read-only. **They exist only when `AI_AGENT_INTERNAL_DASHBOARD=1` and `AI_AGENT_ADMIN_TOKEN` are set**; see [Dashboard routes](#dashboard-routes-internal) | Built |
| `GET /internal/traces`, `GET /internal/traces/{trace_id}`, `GET /internal/traces/{trace_id}/stream`, `DELETE /internal/traces`, `DELETE /internal/traces/{trace_id}` | The trace of every message kept in memory (ADR-023, T-13.5): list, read the events after a sequence number, follow one live as server-sent events, forget. **They exist only when `AI_AGENT_INTERNAL_TRACES=1` and `AI_AGENT_ADMIN_TOKEN` are set**; see [Trace routes](#trace-routes-internal) | Built |
| `GET /docs`, `/redoc`, `/openapi.json` | Swagger UI and the OpenAPI document. **They exist only when `AI_AGENT_INTERNAL_DOCS=1`** (T-13.2, ADR-023: an internal route, off by default; no deployed environment sets it); otherwise `404` | Built |
| `PUT`, `GET`, `DELETE /admin/definitions/{pack}/{kind}/{name}`, `GET /admin/definitions/{pack}/{kind}`, the same for the price list with no pack under `/admin/prices`, `POST /admin/reload` | The admin door (T-12.20): add, replace, read and remove a definition of the agent while it runs, list a kind, load the files again. **They exist only when `AI_AGENT_INTERNAL_ADMIN=1` and `AI_AGENT_ADMIN_TOKEN` are set**; see [Admin routes](#admin-routes) | Built |

Every request carries a `user_id` (3 to 128 characters) and may carry a `correlation_id`: when it has none, the service uses the id of the trace the request belongs to (`traceparent`). A body with a field the request does not have, or without a required one, is a `422` of FastAPI before the service sees it.

## Envelope

Every answer uses the same envelope, built in `client_connection/infrastructure/inbound/rest/response/envelope.py`:

```text
action / status / status_code / message / data / timestamp
```

`data` is built from the `contracts.api.microservices.ai_agent.session.*` types of the bundled `contracts` wheel (`vendor/`, version in `requirements.txt`).

## `POST /session/message`

Request: `session_id`, `message`, `speak_movements` (Orchestrator's setting, default `true`) and, since T-05.9, these **optional** fields (the vendored `contracts` wheel does not have them yet: ai-agent reads them from its own request model, `session_runtime/application/dtos/inbound/message/message_received_request_dto.py`, until the maintainer changes the `contracts` repository):

| Field | Meaning |
|---|---|
| `profile`, `token` | The profile asked and its token. No `profile`: the `default` profile, which needs no token. The token is the plain text; the service compares its SHA-256 with the one of the profile. Never logged |
| `inputs` | An object: the fields the profile takes, as the previous profile returned them (`output`), or `reply` for `gesture`. Data, never instructions: each field is read with the code that reads an LLM answer and the domain checks; `tokens_usage` and `raw` are ignored; ignored on the answer to a question |
| `return` | `"text"` (only `response`, as always) or `"full"` (also `output`). None: the `default_return` of the profile (`identification`: `full`; the rest: `text`) |
| `pause_id` | The id of the question this message answers |
| `client` | A name for the metrics (trust-based; used from T-05.15) |

`/session/start` takes **no** profile. A body with none of these fields gets exactly the answer it always got and runs `default` **while the service runs on the old flat `resources/` layout**; on packs (every deployment since epic T-15) `profile` is compulsory and a body without it is `PROFILE_REQUIRED`.

Answer (`AIAgentMessageResponse`, plus the fields of a profile request, which appear only when they apply):

| Field | Meaning |
|---|---|
| `success` | `false` when the message could not be processed (unknown session, refused profile, bad input, LLM failure) |
| `response` | What to say. **Always speakable**: an apology when `success` is `false`. Empty only for a movement that goes ahead with `speak_movements` off, or for a profile with no text (`identification`); a refusal or a question is always said |
| `directives` | The movements to run, in order: `[{arm, degrees, direction}]`. `degrees` is signed (left 90 then left -90 returns the arm). Set by the `movement` profile, and by the `gesture` profile with `gesture: true` |
| `awaiting_user_input` | `true` when `response` is a question: the next message of the session is its answer |
| `flow` | Which flow answered: `identification`, `conversation`, `special`, `movement`, `expression`, `fast` or, for a profile with its own steps, the name of the profile (the flow of the profile that ran) |
| `message`, `error_code` | The technical reason of a failure and a code |
| `profile` | The profile that ran. Only when the request named one |
| `output` | The `Response` of the run as JSON, in the shape of the sections of an LLM answer (`intent`, `user_goal`, `task_category`, `actions`, ...), **without** `tokens_usage` and `raw`. `user_goal` has `summary`, `expected_outcome` (the outcome the user wants, written by the triage) and `agent_response` (the reply; empty until a writer step writes it, so empty in the output of `identification`). Only when `return` is `full` (or the profile's default is) and the run has a `user_goal`; send it back as `inputs` |
| `pause_id` | Only when `awaiting_user_input` is `true` and the request named a profile or a `pause_id`: send it back with the answer |
| `discarded_pause` | `true` only when a question that was waiting was dropped because this message had a profile and no `pause_id` |

**Errors** (`success: false`, status `error`, the transport status is 200 like every error of this route; read `data.error_code`):

| `error_code` | When | Notes |
|---|---|---|
| `PROFILE_REQUIRED` | the request names no `profile` **and the service runs on packs** (epic T-15, ADR-025; a `packs/` folder exists) | No model is called. On packs there is no default profile and no alias: the client names `<pack>-<profile>` every time. With no `packs/` folder (today) a request with no profile still runs `default` |
| `INVALID_PROFILE` | the profile does not exist, is disabled, or its token is missing or wrong | **One generic answer for all of these** (on packs also an old name such as `chat`, an unknown pack, or a name that is not written `<pack>-<profile>`): the message never says which, so a client cannot find out which profiles exist. The reason is only in the service's log. Profiles are never listed |
| `MISSING_INPUT` | a required input of the profile is missing | Before any model call. The message names the field |
| `INVALID_INPUT` | an input the profile does not take, or one that is not valid | Added in T-05.9 (not in PR-005): the message names the field, never its content |
| `PROFILE_MISMATCH` | the `pause_id` belongs to a question of another profile | The question stays waiting and keeps its `pause_id` |
| `PAUSE_NOT_FOUND` | the `pause_id` is not the waiting one (unknown, used, or nothing waits) | Treat the message as a new one |
| `SESSION_NOT_FOUND` | the session does not exist | As before |
| `INVALID_REQUEST` | a field the domain refuses: a blank `message` or `session_id`, a blank `username`, a bad `email` | **New (T-10, Q13-3).** No model is called. On `/session/start` it comes with `session_id: ""` |
| `AUTH`, `RATE_LIMIT`, `TIMEOUT`, `CONNECTION`, `NOT_FOUND`, `BAD_REQUEST`, `BAD_ANSWER`, `REPORTED_ERROR`, `UNKNOWN` | the message failed in a step: the kind of the failure, in upper case | Since T-10 the code is the kind of the failure (the old service said `UNKNOWN` for every failure of a step). `BAD_ANSWER`: the model answered something the domain refuses, after the retries |

**A question the user must answer.** When a run asks the user (`awaiting_user_input: true`) and the request named a profile, the answer carries a `pause_id`. Send the answer with the **same profile** and that `pause_id`: the answer is judged and the step that waited runs again (`inputs` is ignored; the token is checked again; the id is consumed). One question waits per session; it is lost when the service restarts. A message that names a profile and has **no** `pause_id` is a new message: the waiting question is discarded (`discarded_pause: true`), which is also how a user leaves a question. A **legacy** request (no `profile` and no `pause_id`) still answers the waiting question, as before: a client that does not know the new fields keeps working.

**Which profile (the client's rule, not the service's).** The service runs ONE profile per message and never chooses between flows. The steps of each profile (PR-005 section 11, `profiles/README.md`):

| Profile | Steps | Tools | Inputs (required) | Returns by default |
|---|---|---|---|---|
| `identification` | triage | none | none | `full` |
| `chat` | draft writer, editor | none | `user_goal`, `task_category` (accepts the rest of the classification) | `text` |
| `special` | triage, project manager, safety gate, action executor, draft writer, editor | every configured MCP server | none | `text` |
| `dynamics` | the same as `special` | only `dynamics_microservice` | none | `text` |
| `default` | the same as `special` | none | none | `text` |
| `movement` | motion planner, motion validator | none | none (accepts the classification) | `text` |
| `gesture` | emotion reader, gesture builder | none | `reply` (accepts `speech_seconds`) | `text` |
| `dynamics_fast` | tool selector, tool caller (code), answer writer: **one read-only tool call**, 2 model calls | only `dynamics_microservice` | `user_goal`, `task_category` (accepts the rest of the classification) | `text` |
| `dynamics_fast_triage` | triage, then the three steps of `dynamics_fast` | only `dynamics_microservice` | none | `text` |

A client that wants the old behaviour chains them: ask `identification` with `return: full`; read `output.task_category.domain`; `communication` -> `chat` with `inputs = output`; `movement` -> `movement`; anything else -> `special` or `dynamics` (they classify again: the service allows it and says nothing, so a client that wants to avoid the extra call asks them directly); then `gesture` with `inputs = {reply}` for a spoken reply (not after `movement`). `tests/session_runtime/golden/scenarios.py` runs that chain in the tests.

The flow runs in a worker thread (`SessionRoutes`); one request is one `MessageService.handle` call.


## Sessions

- Sessions are held **in process memory only** (`SessionRegistry`). They are lost when the service restarts, and nothing expires them: they live until `/session/end`.
- Use one session per conversation, reused across utterances, so the history (`AI_AGENT_HISTORY_TURNS`) means something.
- `error_code == "SESSION_NOT_FOUND"` on `/session/message` or `/session/end` means exactly that the session no longer exists here: open a new one and, for a message, resend it once.
- Any other `error_code` (`CONNECTION`, `TIMEOUT`, `AUTH`, `INVALID_REQUEST`, `UNKNOWN`, ...) is a real failure of that one message, not a reason to reconnect.

## Tools consumed (`dynamics_microservice`)

ai-agent is a **client** of the MCP endpoint of `dynamics_microservice` (Go, read-only). The source of truth is that project: `docs/api/mcp.md` and `docs/decisions/ADR-025-mcp-inbound-adapter.md` (outside this repository; ai-agent never modifies them). What ai-agent depends on, [ADR-011](../decisions/ADR-011-mcp-streamable-http.md) for why:

| | |
|---|---|
| Transport | Streamable HTTP, `POST` to the URL in `DYNAMICS_MCP_URL` (it ends in `/mcp`), stateless, plain JSON, one session per call; no authentication; trace headers forwarded |
| Tools offered to the planner | `customer_orders` (`customer_no`, `scope`, `since`), `order_status` (`customer_no`, `order_no`), `customer_card` (`customer_no`), the SEUR shipment tools `shipment_tracking` (`customer_no`, `page`, `size`: the shipments of a customer, one page), `order_shipments` (`order_no`, optional `customer_no`: the shipments of an order) and `shipment_status` (`shipment_no`: one shipment) (T-07.10), and the helpers `get_guidance`, `list_workflows`, `get_job_result` (`job_id`, `offset_rows`, `limit_rows`), `cancel_job` (`job_id`). All read-only. The list is `allowed_tools` in `mcps/dynamics_microservice.json`; the generic tools (`list_tables`, `describe_table`, `plan_query`, `run_query`) are never offered |
| Never sent | `environment` and `company`: the Go service uses its defaults |
| An answer | since 2026-11-11 (the jobs contract of the Go service, `docs/api/mcp.md` there): a first line `status: ok \| running \| error`, then `returned`, `total`, `complete`, `coverage`, optionally `hint`, a blank line and a table of text delimited with `\|`, at most 500 rows and 64 KB. A query not done after the service's own wait (about 25 s) answers `status: running` with a `job_id` and `retry_after_seconds` and no table; a several-table answer repeats `status` (and `job_id`) in the block of each table under its `## title`. The older shape (`note: pending: … job <id> …`) stays in the Go service until at least 2027-01-11 |
| An error | a tool error (`isError`) whose text, since 2026-11-11, starts with `status: error` and has the line `error (<kind>): <message>` second, kind `input`, `not_found`, `retry_later`, `source_problem` or `internal` |
| What ai-agent does with them | a call is limited to `AI_AGENT_MCP_CALL_TIMEOUT_SECONDS` and the calls of one message to 60 s in total; one retry only after a transport error or `retry_later`; an answer that carries a job is followed to its result **by the MCP adapter in code** (T-07, ADR-018; not by a model): the `job_protocol` of the server file (`dynamics_v1` for this service, `dynamics_pending` for the older shape, `none` for a server with no jobs) finds the job of each table, the adapter reads each with `get_job_result` (a wait of 1 s doubling to 5 s between reads, inside the 60 s of the message) and the answer the operator gets is the final one. With several jobs in one answer it is **all or nothing**: if one does not end in time the ones still running are cancelled with `cancel_job` and no table is given, only a plain "still running"; an answer that cannot be understood fails that action with a reason. A tool of `job_recall_tools` (the shipment tools: a composed answer whose job is one inner query) is called again after 3 s instead of reading its job (T-07.11). A result that is a first page (`complete: no`, `next_offset`) is given as it is with its hint: the other pages are not read; no row limit of its own |

The names and parameters are pinned by a snapshot, `tests/fixtures/dynamics_tools_snapshot.json`, taken from those documents; a test (`tests/engine/infrastructure/outbound/mcp/test_dynamics_contract.py`) checks that every allowed tool is in it and that no file names a host. **Refresh it by hand** from the real `tools/list` when the Go project changes or at the first real run (T-01.9).

## Admin routes

Registered **only when `AI_AGENT_INTERNAL_ADMIN=1` and `AI_AGENT_ADMIN_TOKEN` are set** (T-12.20; the switch since T-13.2); without either these paths answer `404` and are not in `/openapi.json` (itself present only with `AI_AGENT_INTERNAL_DOCS=1`). Every call needs `Authorization: Bearer <token>`; a missing or wrong token (or another scheme) is a `401` with an error envelope. The token is compared in constant time and is never logged or answered. The admin routes use the same envelope as the others (`status` is `success` or `error`; both answer HTTP `200` except `401` and an internal failure `500`).

`{pack}` is the name of a pack (ADR-025): a definition is checked and written inside its own pack, with the names local to it, and only the profiles are named across packs. `{kind}` is one of `profile`, `flow`, `step`, `model_set`, `mcp_server`, `prompt`, `state_fields` (and `price_list`, which has no pack: use `/admin/prices`). A definition is a file: a JSON object (a prompt is a text). `{name}` is the name of the file without `.json` (letters, digits, `_`, `-`, up to 64, not starting with `_` or `-`), the name of the server for `mcp_server`, the path under `prompts/` for a prompt (`prompts/7_drawf_writter.txt`), `state_fields` for the catalog of the fields and `gemini_models` or `other_models` for a price list.

| Call | Does | `data` |
|---|---|---|
| `PUT /admin/definitions/{pack}/{kind}/{name}` with `{"content": ...}` | Adds or replaces a definition; with the header `If-None-Match: *` it only **creates** (T-13.7): a name that exists is refused with HTTP 409 and `DEFINITION_EXISTS`, nothing is written | `success`, `message`, `error_code`, `version` (the configuration after it), `problems` |
| `DELETE /admin/definitions/{pack}/{kind}/{name}` | Removes it | the same |
| `GET /admin/definitions/{pack}/{kind}/{name}` | Reads it as it is stored | the same, with `content` |
| `GET /admin/definitions/{pack}/{kind}` | Lists the names of a kind in a pack | the same, with `names` |
| `PUT`, `DELETE`, `GET /admin/prices/{name}`, `GET /admin/prices` | The price lists (`kind` `price_list`), which belong to the providers and not to a pack: they live in the global `resources/config/` and are read again on every message | the same |
| `GET /admin/definitions/{pack}/{kind}/{name}/dependents` | The definitions that use this one (`step/<name>`, `flow/<name>`, `profile/<name>`), sorted (T-13.7) | the same, with `names` |
| `POST /admin/reload` | Loads the files again | `success`, `status` (`swapped`, `unchanged` or `refused`), `version`, `error_code` |

A change is **assembled in memory with the same checks as the start before any file is written**: it is accepted only if it brings no problem the current configuration does not have, the definition itself has none and `default` can still run. One that does not validate changes nothing and answers `status: error`, `error_code: INVALID_DEFINITION` and `problems` (what is wrong, by file). So a profile cannot be removed while it is `default`, a flow while a profile runs it, a step while a flow lists it, a model set while a profile uses it, a prompt while a step reads it, an MCP server while a profile names its tools. The next message that starts after a change is served by the new configuration; a message that is running, and a question that waits for the user, keep the one they began with. The price list is checked as a price list and is read again on every message.

Error codes of the admin routes: `INVALID_DEFINITION` (it does not validate, or the name or the body is not allowed), `DEFINITION_NOT_FOUND` (no such definition to read or remove), `DEFINITION_EXISTS` (create-only on a name that exists, HTTP 409), `UNKNOWN_KIND`, `PACK_NOT_FOUND` (the pack of the address does not exist, or none was given; ADR-025), `PACK_READ_ONLY` (a write to a pack installed as a package, T-15.10; reading is allowed), `RELOAD_REFUSED` (the files cannot be used: the current configuration stays). A definition lives in its file: see the limit on a restart in [deployment](../deployment/deployment.md).

## Trace routes (internal)

Registered **only when `AI_AGENT_INTERNAL_TRACES=1` and `AI_AGENT_ADMIN_TOKEN` are set** (T-13.5, [ADR-023](../decisions/ADR-023-web-ui.md)); without either these paths answer `404` (and are not in `/openapi.json`). Every call needs `Authorization: Bearer <token>`; a missing or wrong token (or another scheme) is a `401` with an error envelope; the token is compared in constant time and is never logged or answered. A trace holds the user's words, final prompts, tool arguments and answers and raw model answers (see [security](../security/security.md)); it lives in memory, is bounded and is lost on restart. **A reader never makes the runner wait.**

| Route | What it answers |
|---|---|
| `GET /internal/traces` (`?session_id=`) | The kept messages, newest first, in the envelope: `data.traces[]` with `trace_id`, `session_id`, `profile`, `started_at`, `status` (`running` or `ended`) and `events` (how many) |
| `GET /internal/traces/{trace_id}` (`?after=<seq>`, default 0) | The events of the message with a `seq` above `after`: `data.events[]`, `data.ended` and `data.last_seq`; `404` when no such trace is kept; `422` when `after` is negative |
| `GET /internal/traces/{trace_id}/stream` (`?after=<seq>`) | **Server-sent events** (`text/event-stream`): the events from `after` (or from the `Last-Event-ID` header a reconnecting client sends), then every new one as it is written. Each event is `id: <seq>` and `data: <the JSON of the event>`; a comment line `: keep-alive` about every 14 s of silence; `event: end` (with `trace_id` and `last_seq`) once the message ended and every event was sent; `event: lost` when the message was forgotten while it was read. A message that has not begun is waited for up to 10 s (the page opens the stream just before it sends the message), then `404`. Not wrapped in the envelope |
| `DELETE /internal/traces` | Forgets every trace: `data.count` |
| `DELETE /internal/traces/{trace_id}` | Forgets one: `data.count` is 1, or 0 when none was kept |

**The event** (the same in the JSON and in the stream): `trace_id`, `seq` (1, 2, 3 for a message, assigned in order), `t_ms` (milliseconds since the message was accepted), `type`, `step`, `attempt`, `node` (its place in the tree: `<step>/<attempt>` for a step, `<step>/<attempt>/model|tool/<n>` for its calls) and `data`. The types are `message_accepted`, `step_started`, `step_skipped`, `prompt_built`, `model_call_started`, `model_call_ended`, `model_retry`, `model_fallback`, `tool_call_started`, `tool_call_ended`, `step_attempt`, `step_state_written`, `step_ended`, `flow_stopped`, `response_built`, `message_ended` and `trace_truncated`; the data of each is in [monitoring](../operations/monitoring.md). A client links a message to its events with the `request_id` it sends in the body of `/session/message` (the trace id is that id; a repeated id is kept as `<id>.2`).

## Dashboard routes (internal)

Registered **only when `AI_AGENT_INTERNAL_DASHBOARD=1` and `AI_AGENT_ADMIN_TOKEN` are set** (T-13.6, [ADR-023](../decisions/ADR-023-web-ui.md)); without either these paths answer `404` (and are not in `/openapi.json`). Every call needs `Authorization: Bearer <token>`; a missing or wrong token (or another scheme) is a `401`. All of them are `GET`, read-only and answer in the envelope with `data.view` and `data.content` (plain JSON); a view or an entry that is not there is a `404` with an error envelope. **They show no key, no address (an MCP server shows its host name only), no email and no word of a user's message.** A profile shows its file as it is, so its `declaration` has the `token_sha256` and, since 2026-12-02, the development `token` the hash was made from: a check that the profile asked is the profile that runs, not access control (see [security](../security/security.md)).

| Route | `data.content` |
|---|---|
| `GET /internal/dashboard/sessions` | The sessions that are open, newest first: `session_id`, `user_name`, `session_name`, `started_at`, `messages`, `failed_messages`, `profiles`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `cost_usd` (null when no model has a price), `waiting_for_an_answer` and `waiting_profile` |
| `GET /internal/dashboard/profiles` (and `/{name}`) | Each profile: `name`, `enabled`, `flow`, `profile_hash`, `needs_token` and its `declaration` as its file has it (model set, tools, overrides, settings, `initial_state`; never `token_sha256`); a profile that is disabled has `enabled: false` and its `reason` |
| `GET /internal/dashboard/flows` (and `/{name}`) | Each flow: its `declaration`, its `steps` and the `data_flow` between them: for each step what it reads (key, state field, `optional` and **`from`: the earlier step that wrote that field last, or `input`**) and what it writes |
| `GET /internal/dashboard/steps` (and `/{name}`) | Each step: `kind` (`llm`, `llm_per_action` or `code`), `reads`, `writes`, `prompt_file`, `has_schema`, `used_by_flows` and its `declaration` |
| `GET /internal/dashboard/models` | `profiles` (for each profile and each step that calls a model: the ordered `models`, the first answers and the rest are the fallback, and **`source`, the level the choice comes from**: `flows.<flow>.steps.<step>`, `overrides.<step>`, `flows.<flow>`, `models (set <name>)` or `step default`), `model_sets`, `prices` (USD per million tokens of the models named), `budget` and `retries` |
| `GET /internal/dashboard/prompts` | `generic`, `capabilities`, `steps` (file and text of each step's prompt) and `profile_changes` (what each profile `replace`s or `append`s to a step's prompt) |
| `GET /internal/dashboard/prompts/preview?profile=&step=` | The final system prompt a step of a profile would send (`prompt`, with `prompt_file` and `changed_by_profile`): the generic rules, what the robot can do, the date and the prompt of the step with what the profile does to it. **No user data.** `404` for an unknown profile, a step that is not there or has no prompt; `422` when a name is missing |
| `GET /internal/dashboard/schemas` | The response schema of each step that asks a model for a structured answer, as the model is told it |
| `GET /internal/dashboard/mcp` | `servers` (`name`, `transport`, `host`, `allowed_tools`, `job_protocol`), `left_out` and, for each profile and each step of its flow, the `servers` its scope lets it use with the tools (null: every tool the server lists) |
| `GET /internal/dashboard/configuration` | `version`, `loaded_at`, `fingerprint`, `kept_versions`, `pinned` (how many runs and pauses refer to each older version), `profiles_running`, `disabled_profiles` (with the reason), `problems`, the `settings` that are not secret and `internal_groups` (which internal groups are on, true or false) |
| `GET /internal/dashboard/usage` | The totals since start: `total` and `by_profile`, `by_flow`, `by_step` and `by_model`, each with `calls`, the tokens and `cost_usd`; they are the sums of the records of the messages (`MessageMetrics`), so they equal the sums of the `model_call_ended` events of the traces |

The counters of the sessions and the usage exist only while the dashboard switch is on (they start counting at the start of the service); with it off nothing is counted.

## Authentication

The session routes have none in this service: it is called inside the robot workspace by Orchestrator only. The admin routes, when they exist, need the admin token above. See [security](../security/security.md).

> **Profile names (T-13.7):** a profile name may now also contain `-` (`special_v1-0`; a name still starts with a lower-case letter or digit). A definition name allows no dot, so the tagged versions made by the web page are written `<name>_v<major>-<minor>`. Every name that was valid still is.
