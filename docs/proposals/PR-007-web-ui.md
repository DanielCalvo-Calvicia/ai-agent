# `web_ui`: an optional developer web project to see the configuration and follow every message live

Status: **ACCEPTED 2026-11-30 by the maintainer** (second version, revised the same day with the answers of [Q15](../setup/questionnaires/Q15_web-ui.md)). Planned in epic [T-13](../tasks/T-13_web-ui/T-13_web-ui.md), decided in [ADR-023](../decisions/ADR-023-web-ui.md). **Nothing is built.** The task numbers of section 8 are the draft ones; the final numbering is in the epic. Branch `feature_ui_web` (from `origin/feature`). The first version of this proposal described a static page with no build step; **this version replaces it**: `web_ui/` is a real web project with the same stack, folder structure and rules as the other web projects of the workspace (Next.js, React, TypeScript, Tailwind with shadcn/ui, zod, Vitest, dependency-cruiser, layer-first hexagonal layout). Their patterns were read from their code and documents (folders, file shapes, tooling, tests, composition roots, scripts); this text adapts them to the AI Agent and does not copy their features. **Built 2026-12-02 (T-13.1 to T-13.14); the choices the build changed are noted in [ADR-023](../decisions/ADR-023-web-ui.md) and in the task files.**

Written after reading `CLAUDE.md`, the architecture documents, `api.md` and the code of `MessageService`, `ProfileRunner`, `FlowBuilder`, `FlowRunner`, `StepAttempts`, `StepBuilder`, `ModelCaller`, `RecordingModelCaller`, `ScopedTools`, `ContextToolActivity`, `MessageMetrics`, `SessionRegistry`, `AdminRoutes`, `RestHandler` and `create_app`. Things I did **not** read yet are marked *(to check)*; the plan has a step for each.

## 1. Goal and scope

**For:** a developer web project, `web_ui/` at the root of this repository, with two menus:

1. **Dashboard**: everything the service is configured with and has running (sessions, profiles, flows, steps, models, prompts, schemas, MCP servers and tools, configuration snapshot, usage totals), read from the service through HTTP, and (Q15-30 B) **new tagged versions of definitions** created from forms (section 2.10); it never overwrites an existing definition.
2. **Testing**: a simulation of what a real client does (`/session/start`, `/message`, `/end`) next to a **live, detailed tree of how the flow runs inside the service** (steps, prompts, model calls, retries, tools, state before and after each step), to debug the flow.

**Not for:** production or any deployed environment; a chat product; overwriting or removing an existing definition (it may only create tagged versions, and remove the ones it created); replacing Langfuse; a second way to reach the service (it gets no privilege a script with the right token would not have).

## 2. Design

### 2.1 What changed from the first version, and why

| First version | This version | Why |
|---|---|---|
| Static HTML, CSS and JS served by the Python service at `/ui/` | A separate Next.js project, run by the developer (`npm run dev`), **not served by the Python service** | Same stack and structure as the other web projects; no second way to serve files from the service |
| Browser calls the service with the admin token typed in the page | The browser calls only the web project's own server (a backend-for-frontend); **the token lives in the web project's server environment** and never reaches the browser | The pattern of the other web projects; a token in the browser is the weakest point |
| `AI_AGENT_INTERNAL_WEB_UI` switch, `/ui/` route, `WebUiRoutes`, `web_ui_root` | **Removed.** Four switches remain (admin, docs, dashboard, traces) | Nothing static is served by the service any more |
| No build, about 800 lines of JS | A TypeScript project with the full tooling; about 300 small files (one type per file is the rule) | The rule of the structure; section 6 gives the real size |
| Tree reducer in JS | The reducer is a **pure domain function** (`buildTraceTree`) with unit tests | Domain is framework-free and tested without a DOM |

### 2.2 The rule behind everything

`web_ui/` is a **pure API client**. Whatever it shows comes from a route of the service; whatever it does is a request to it. It reads no file, no environment variable and no memory of the service. Where no route gives what it needs, the route is added to the service in the right module (ADR-022), with tests and a line in `api.md`. The public routes and the answer a client gets **do not change**.

### 2.3 The web project: tiers and folders

The same four tiers and the same one-way dependency rule as the other web projects, adapted. Folders that do not apply are omitted and said so in its documents (no identity, no session cookie, no JWT).

```
web_ui/
├── src/
│   ├── app/                         # Next.js entry points only: pages mount a screen, route.ts files call a container
│   │   ├── layout.tsx, page.tsx, error.tsx, global-error.tsx, globals.css
│   │   ├── dashboard/page.tsx, testing/page.tsx
│   │   └── api/v1/…/route.ts        # one per use case (section 3.3); no generic forwarder
│   ├── domain/                      # framework-free: Go file shape (banners, one entity or value object per file, errors.ts, rules.ts)
│   │   ├── base/                    #   app-error, brand, result, observable, observable-store
│   │   ├── trace/                   #   value-objects (trace-id, event-seq, node-path), entities (trace-event, trace-node),
│   │   │                            #   operations (build-trace-tree, find-stopped-node, link-step-inputs)
│   │   ├── testing/                 #   value-objects (session-id, profile-name, message-text, pause-id)
│   │   └── dashboard/               #   value-objects (view-name, prompt-selection)
│   ├── application/                 # use cases, ports, dtos, screen services; compiled without DOM or Node typings
│   │   ├── dtos/{testing,trace,dashboard}/      # <name>.inbound.ts / <name>.outbound.ts, one type per file
│   │   ├── ports/inbound/…          # StartSessionPort, SendMessagePort, EndSessionPort, FollowTracePort, ReadViewPort,
│   │   │                            # PreviewPromptPort, ReadSwitchStatusPort, and the screen ports (extend Observable<State>)
│   │   ├── ports/outbound/…         # AgentPublicGatewayPort, AgentInternalGatewayPort, TraceStreamPort, ClockPort, IdGeneratorPort, LoggerPort, NotifierPort
│   │   ├── services/…               # one service per use case, one screen service per screen (testing-screen, view-screen)
│   │   ├── mappers/, errors/, public/<area>.ts   # public/<area>.ts is the only import path from outside an area
│   ├── contracts/api/v1/…           # zod schemas: the browser-to-web-server contract AND the schemas of the AI Agent's answers
│   ├── infrastructure/
│   │   ├── inbound/api-http/        # server: Web-standard handlers (routes/, errors/, response/, helpers/), only *.handlers.ts at the root
│   │   ├── inbound/ui-react/        # browser: dashboard/, testing/, shared/ (bindings, components, messages, design-system-shadcn)
│   │   └── outbound/                # <area>/<port>/<technology>.adapter.ts + helpers; _shared/{http-client, agent-gateway}
│   └── composition-root/{server,browser}/{config,containers,dependencies}   # the only place that sees everything
├── tests/{core,contracts,adapters,api,composition-root,guards,fakes,e2e}
├── config/{tsconfig.core.json, dependency-cruiser.cjs, vitest.config.mts, playwright.config.ts}
├── docs/{architecture,api,configuration,security,development,decisions,tasks}
└── package.json, tsconfig.json, next.config.ts, eslint.config.mjs, postcss.config.mjs, tailwind.config.ts, components.json, .env.example, .gitignore, README.md
```

Rules carried over unchanged: domain imports only the domain; application imports only the domain and itself and is **compiled without DOM or Node typings** (`config/tsconfig.core.json`), so time, ids and `fetch` arrive through ports (`ClockPort`, `IdGeneratorPort`, the gateways); areas talk through `application/public/<area>.ts`; adapters never import each other; UI never imports outbound adapters; only the composition roots import concrete adapters; `process.env` is read only in `composition-root/*/config`; errors are sentinels declared once with a stable `code`; screens are driven by **screen services** that expose observable state, React only renders it and owns the wording; a guard test checks one entity or value object per file and the banners. `npm run check` = lint, typecheck, core compile, dependency boundaries, tests.

**Stack** (same majors as the other web projects, checked against their `package.json`): Next.js 16 (App Router, Turbopack), React 19, TypeScript 6 strict, Tailwind 3 with `tailwindcss-animate`, shadcn/ui over Radix (only the components used are copied into `design-system-shadcn/`), `lucide-react`, zod 4, Vitest 5 with Testing Library and jsdom, dependency-cruiser 18, ESLint with `eslint-config-next`, Playwright for a few end-to-end journeys. Not carried: `jose`, `recharts`, `react-hook-form`, `embla`, the identity and session code. **The Next.js bundled in `node_modules` has breaking changes against what is commonly known; before writing Next code its own docs in `node_modules/next/dist/docs/` are read (the other projects' `AGENTS.md` says so).**

### 2.4 Where the data comes from: a backend-for-frontend

```
browser (ui-react) ──JSON──> web_ui server (api-http handlers, /api/v1/…) ──HTTP──> AI Agent (public routes + internal routes)
        ^                                  holds AI_AGENT_ADMIN_TOKEN                      switches decide what exists
        └──── same-origin stream (SSE) ─────┘
```

- The browser talks only to its own origin; **no CORS is opened on the service**, no token is sent to the browser, and the service needs no change for the page's sake.
- The browser-side **API clients implement the same inbound ports** as the server-side services, over plain JSON HTTP (the portability hinge of the standard), so a screen service cannot tell whether a use case runs in process or across the network; tests run the screen services against fakes, and against the real handlers in process.
- The Testing menu goes through use cases `StartSession`, `SendMessage` and `EndSession` that call **exactly the public routes** (`POST /session/start`, `/message`, `/end`) with the payload the page built; the web server adds nothing to the body (except `request_id`, section 2.6) and returns the service's envelope untouched together with the time it took.
- No generic forwarder exists: every route is one file, one contract, one `route.ts`. A route the page does not know is a 404 of the web server.

### 2.5 The trace: events in, tree out

I propose to **record events, not a tree**. A flat, append-only list of events per message is the single source; the **domain function `buildTraceTree(events)`** turns events into the tree, for the live view and for a finished message alike, so the two cannot differ.

Event shape (JSON, one per line; the zod schema in `contracts/` is its definition):

```json
{
  "trace_id": "<uuid of the message>",
  "seq": 17,
  "t_ms": 1840,
  "type": "model_call_ended",
  "step": "triage",
  "attempt": 1,
  "node": "triage/1/model/1",
  "data": { }
}
```

- `trace_id`: the message. `seq`: 1, 2, 3... per message, assigned under a lock, so the order is total even when actions of a step run in threads. `t_ms`: milliseconds since the message was accepted (monotonic clock of `ClockPort`). `node`: a path that places the event in the tree (`step/attempt/child/index`); a retry or a loop is the same path with the next number.
- Types: `message_accepted` (profile, flow, **the ordered steps of the flow**, snapshot version, `profile_hash`, resumed pause, request without `token`), `step_started` (the state fields the step declares it reads, **with their values**), `step_skipped`, `prompt_built` (final system and user text, schema name), `model_call_started`, `model_call_ended` (raw answer, tokens, cost, duration, model that answered), `model_retry` and `model_fallback` (kind of failure, the model left, the model next), `tool_call_started` and `tool_call_ended` (name, arguments, full answer, outcome, tries, duration), `step_attempt`, `step_state_written` (the diff: fields added, changed, removed, before and after), `step_ended` (status, duration), `flow_stopped` (`kind`: failure, refusal or paused; step; reason), `response_built` (the full answer), `message_ended` (total time, tokens, cost).
- **Interaction between steps**: `link-step-inputs` (domain) knows from the step declarations (`reads`, `writes`, served by the dashboard route) which step writes each field, and from `step_state_written` which one really did: each input field of step N shows the step that wrote it last. No extra events.
- **Tokens and cost** per node come from the same numbers `CallRecorder` hands to `MessageMetrics` (the event is built from the `RequestRecord`), so the sums agree.

### 2.6 Link between a message and its events

The page generates a UUID (through `IdGeneratorPort`) and sends it as **`request_id`** in the body of `/session/message` (a field every request already has; the service already uses it as the trace id of the message, `MessageService._metrics_for`). The web server opens the event stream for that id **before** it forwards the message. The public answer does not change. If a client sent none, the service makes one; the recorder uses that.

### 2.7 Where it is recorded in the service (ADR-022)

- **A port** `TracePort` in `session_runtime/application/ports/outbound/` (`begin(trace_id, ...) -> MessageTrace`) and a small object `MessageTrace` with `emit(type, node, data)`. It is built **per message** in `MessageService` and handed down next to `MessageMetrics` (the D5 pattern), as an optional argument of `ProfileRunner.run` and `FlowBuilder.build`.
- **Switch off: the composition root gives a `NoTrace` adapter** whose `begin` returns an emitter that does nothing: no store, no lock, no copy of any state. Event data, including the state diff, is built only when `MessageTrace.active` is true.
- **Emission points** (all in `session_runtime/application/runtime/`): `MessageService` (accepted, response built, ended); `StepAttempts` and `FlowRunner` (step events and the state before and after, read through a function that gives the state as plain data *(to check: whether `FlowState` already has one)*); `StepCaller` and `RequestBuilder` (prompt built); `ModelCaller`, `RetryingCaller` and `FallbackCaller` (calls, retries, fallback and why); a decorator `TracingTools` around `ScopedTools` (tool name, arguments, answer, duration; the tries come from `ContextToolActivity.report_call`).
- **Store and adapters**: `session_runtime/infrastructure/outbound/trace/` (`MemoryTraceStore`, `NoTrace`); the runtime's inbound door `TraceInboundPort` (list, read after a `seq`, wait for new ones) with its adapter in `infrastructure/inbound/client_link/`; `client_connection` reaches it through its own `TraceReadPort`. `infrastructure/` imports no `domain/`; `application/` has no clock, `uuid` or `random`.
- **Never in logs, metrics or Langfuse.** `test_logging.py` stays as it is and gets one test that the trace code logs no value.

### 2.8 How it is stored and how the live events reach the page

Stored in memory, bounded, lost on restart: the last `AI_AGENT_TRACE_MAX_MESSAGES` messages (default 50), at most `AI_AGENT_TRACE_MAX_BYTES` per message (default 2 MB; a longer value is cut and marked). No disk (Q15-6).

`GET /internal/traces/{trace_id}/stream` is **server-sent events** (`id:` = `seq`, replay from `after`, then live, heartbeat every 15 s). The web server passes it through as a streamed response; the browser reads it from its own origin with `EventSource` (so no `Authorization` header is needed in the browser). `GET /internal/traces/{trace_id}?after=<seq>` returns the same events as JSON (polling fallback and the way to read an old message). Guarantees: **the runner never waits for a reader** (it appends and signals); a late reader gets the replay; a lagging reader is dropped with a `reader_lagged` event, never the runner; events of one message arrive in `seq` order; a stream for an id the service has not seen yet waits up to 10 s, then 404.

### 2.9 The two menus (sketch)

The shell is the same as in the other web projects (a header with the navigation and a content area), with two entries and no login.

```
[ Dashboard ] [ Testing ]       agent http://127.0.0.1:7998 · switches: dashboard ✔ traces ✔ admin ✖ docs ✖
------------------------------------------------------------------------------------------------------
Testing
 profile [special v]  token [        ]  session [a1b2… started]  [start] [end]
 message [ hola, ¿cómo va el pedido 123?                       ]  [send] [send again]
 inputs  [ {}  ]  return [text v]  speak_movements [x]  pause_id [          ]

 request  ▸ {POST /session/message … body without token}        4.2 s total
 response ▸ {envelope}

 Message 3 · profile special · 4.2 s · ✖ stopped at safety_gate    [expand all] [collapse all] [jump to stopped] [copy node]
 ├ ▸ Client request
 ├ ▸ Context          profile, flow, profile_hash, snapshot 7, resumed pause: no
 ├ ▾ Flow: special
 │  ├ ▸ 1 triage ✔ 0.8 s
 │  ├ ▾ 2 project_manager ✔ 1.9 s
 │  │    ▸ Input (from: triage → user_goal, task_category)
 │  │    ▸ Prompt · ▸ Model call 1 (claude…, 3,120 tok, $0.004) · ▸ Tool calls (customer_orders, 1 try)
 │  │    ▸ Output · ▸ State diff (+ actions, ~ next_step)
 │  ├ ▾ 3 safety_gate ✖ stopped: refusal                     <- highlighted
 │  └ ▸ 4 draft_writer ⊘ not run
 └ ▸ Client response
```

While running, the running step is marked, finished steps are final and steps not reached are "pending" (the first event carries the ordered steps). The Dashboard is a set of tabs, one table per view (the shared data-table component of the pattern: columns, empty and error states, pager only where it helps), each collapsible, from `/api/v1/dashboard/{view}`.

### 2.10 Editing definitions: only new tagged versions (Q15-30 B, 38 to 42)

The Dashboard can create definitions, **never overwrite or remove an original**. Decisions: structured forms (one per kind, not a text editor), all kinds that can have a tagged copy, the chain offered, the tag typed by you.

- **Kinds with a form (six):** `profile`, `flow`, `step`, `model_set`, `mcp_server`, `prompt`. `state_fields` and `price_list` are single catalogs the service loads by a fixed name, so a tagged copy would never be used: they are **read-only** in the page (Q15-42).
- **Naming:** the page starts from the stored content of an existing definition `<name>` and saves it as **`<name>_<tag>`**, for example `special_v1-0`. The tag is **typed by you**, required, pattern `v<major>-<minor>` (a dot is not allowed in a definition name, which is also a file name and, for a profile, the `profile` a client sends; 2026-11-30 the maintainer chose the hyphen); the page proposes the next free one. The original file is never touched.
- **Never overwrite, enforced by the service, not only by the page:** the admin route that creates a definition gets a create-only mode (`If-None-Match: *` on the `PUT`): if `<name>_<tag>` already exists the answer is `409` and nothing changes. This is a rework of the admin routes (section 3.2); without it two tabs could race.
- **The chain (offered, Q15-38):** the other definitions still point at the original, so a new step is not used by anything. The form has a checkbox "also create tagged copies of what uses it". The page asks the service for the dependents of the definition (prompt to steps, step to flows, flow to profiles; model set and MCP server to profiles) and creates, **in dependency order**, a copy of each with the same tag and its reference rewritten to the new name (`step_v1-0`, then `flow_v1-0` listing it, then `profile_v1-0` running that flow). Each is checked by the assembly before any file is written (the service already does this); if one is refused, the ones already created in this chain are removed (they are tagged versions made here, so removal is allowed) and the page shows the refusal.
- **Removal (Q15-40):** offered only for definitions whose name ends in a tag the page created (`_v<major>-<minor>`); the service still refuses a removal something uses (Q14-12 A); an original can never be removed from the page.
- **It writes files of the working tree** (the service writes the definition to its file under `resources/`, the rule of Q14-11 A), so git shows a new file per saved version; under K3s the pod loses them on restart. The page says the file it wrote. Nothing is committed by the page.
- **Prerequisites:** `AI_AGENT_INTERNAL_ADMIN=1` and the token; if the admin routes are off the forms are disabled with one line. A new profile with a tag is a profile the Testing menu can then select and compare against the original.

## 3. API inventory

### 3.1 Public routes of the service (a real client uses them; **no change**)

| Route | Used by the web project for |
|---|---|
| `POST /session/start`, `/session/message`, `/session/end` | the Testing client side (through the web server, body unchanged; `/message` carries the page's `request_id`) |
| `GET /health`, `GET /available` | the status line |

### 3.2 Internal routes of the service (every one is off unless its switch is on; **404 when off**; bearer token when on)

Prefix `/internal/` for the new ones. "Module" is the owner of the code in the service.

| Path | Method | Returns | State | Module | Switch |
|---|---|---|---|---|---|
| `/admin/definitions/{kind}/{name}`, `/admin/definitions/{kind}`, `/admin/reload` | PUT, GET, DELETE; GET; POST | what they return today | **Reworked**: today they exist when `AI_AGENT_ADMIN_TOKEN` is set; they will need the switch **and** the token (breaking for a deployment that only set the token). The `PUT` gets a **create-only mode** (`If-None-Match: *`, 409 if the name exists). The web project's definition forms call them (section 2.10). | client_connection, session_runtime, engine | `AI_AGENT_INTERNAL_ADMIN` |
| `/admin/definitions/{kind}/{name}/dependents` | GET | the definitions that use this one (the chain of section 2.10) | **New** (the assembly already knows the references) | engine door, runtime, client_connection | `AI_AGENT_INTERNAL_ADMIN` |
| `/docs`, `/redoc`, `/openapi.json` | GET | Swagger | **Reworked**: today always on with no token; internal by the rule | client_connection | `AI_AGENT_INTERNAL_DOCS` |
| `/internal/dashboard/sessions` | GET | active sessions: id, user name, session name, start, message count, profiles used, tokens, cost, waiting or not | **New** (`SessionRegistry.all()` and a `SessionActivity` counter, built only when this switch is on) | session_runtime | `..._DASHBOARD` |
| `/internal/dashboard/profiles` (and `/{name}`) | GET | flow, model set, tools, overrides, settings, `initial_state`, `profile_hash`, enabled or disabled and why | **New** (a view of the snapshot) | session_runtime | `..._DASHBOARD` |
| `/internal/dashboard/flows`, `/steps` | GET | declarations; step: kind, reads, writes, prompt file, schema, tools, settings; flow: ordered steps, data flow, tools of each level | **New** | session_runtime | `..._DASHBOARD` |
| `/internal/dashboard/models` | GET | per profile and step: ordered model list and **where each value comes from**; model sets, prices, budget, retries, waits | **New** (the level that decided: *to check* in `ModelChooser`) | session_runtime | `..._DASHBOARD` |
| `/internal/dashboard/prompts` and `/prompts/preview?profile=&step=` | GET | every prompt text and append or replace; the final system prompt of a step, **no user data** | **New** (calls `SystemPromptBuilder`) | session_runtime | `..._DASHBOARD` |
| `/internal/dashboard/schemas` | GET | response schema of each step | **New** (`AnswerSchema`) | session_runtime | `..._DASHBOARD` |
| `/internal/dashboard/mcp` | GET | servers, `allowed_tools`, `job_protocol`, **the host name only (Q15-31 B)**, tools per profile and step; never the path, the query, any user info or a key | **New** *(to check: whether the snapshot has the servers)* | session_runtime, engine | `..._DASHBOARD` |
| `/internal/dashboard/configuration` | GET | version, loaded time, hash, pinned older snapshots, disabled profiles and why, non-secret settings | **New** | engine door, runtime | `..._DASHBOARD` |
| `/internal/dashboard/usage` | GET | tokens and cost per profile, flow, step, model since start | **New** (`UsageTotals`, built only when this switch is on) | session_runtime | `..._DASHBOARD` |
| `/internal/traces` | GET | recent messages: id, session, profile, time, status, totals; `?session_id=` | **New** | session_runtime, client_connection | `..._TRACES` |
| `/internal/traces/{trace_id}` | GET | the events of a message (`?after=<seq>`) | **New** | same | `..._TRACES` |
| `/internal/traces/{trace_id}/stream` | GET (SSE) | replay then live | **New** | same | `..._TRACES` |
| `/internal/traces`, `/internal/traces/{trace_id}` | DELETE | forgets all traces or one (Q15-8 B) | **New** | same | `..._TRACES` |

Rules shared by all: switch off, the route is not registered (404, no store, no recorder); switch on, a missing or wrong `Authorization: Bearer` is a 401 (`hmac.compare_digest`, token never logged or answered). If a group is on but `AI_AGENT_ADMIN_TOKEN` is empty, **that group is not enabled** and one WARNING says so (fails closed). The web project **detects** which routes exist (a 404 means off) and shows, in one line per menu, "unavailable: switch `X` is off"; it never breaks.

### 3.3 Routes of the web project itself (its server, `src/app/api/v1/…`)

Internal to the project, not part of the service. One route file, one zod contract and one `route.ts` each; origin check on every POST; no generic forwarder.

| Path | Method | Calls | Use case |
|---|---|---|---|
| `/api/v1/switches` | GET | `/health` and a probe of every internal route | `ReadSwitchStatus` |
| `/api/v1/sessions/start`, `/message`, `/end` | POST | the three public routes | `StartSession`, `SendMessage`, `EndSession` |
| `/api/v1/dashboard/{view}` | GET | `/internal/dashboard/<view>` | `ReadView` (one generic use case over a closed list of view names) |
| `/api/v1/dashboard/prompt-preview` | GET | `/internal/dashboard/prompts/preview` | `PreviewPrompt` |
| `/api/v1/traces`, `/traces/{id}` | GET | `/internal/traces`, `/internal/traces/{id}` | `ListTraces`, `ReadTrace` |
| `/api/v1/traces/{id}/stream` | GET (SSE) | `/internal/traces/{id}/stream` | `FollowTrace` |
| `/api/v1/traces`, `/traces/{id}` | DELETE | the two trace deletes | `ForgetTraces` |
| `/api/v1/definitions/{kind}/{name}` | GET | `GET /admin/definitions/{kind}/{name}` | `ReadDefinition` |
| `/api/v1/definitions/{kind}/{name}/dependents` | GET | the dependents route | `ListDependents` |
| `/api/v1/definitions/{kind}` | POST | `PUT /admin/definitions/{kind}/<name>_<tag>` with `If-None-Match: *` (one call per definition of the chain, in dependency order, rolled back on a refusal) | `CreateTaggedDefinition` |
| `/api/v1/definitions/{kind}/{name}` | DELETE | `DELETE /admin/definitions/{kind}/{name}`, only for a name ending in a tag | `RemoveTaggedDefinition` |

## 4. Environment variables

**Of the service** (all unset by default = off; read through `AgentSettings`):

| Name | What it enables | Production |
|---|---|---|
| `AI_AGENT_INTERNAL_ADMIN` (`1`) | the existing `/admin/*` routes (still need the token) | unset |
| `AI_AGENT_INTERNAL_DOCS` (`1`) | `/docs`, `/redoc`, `/openapi.json` | unset |
| `AI_AGENT_INTERNAL_DASHBOARD` (`1`) | `/internal/dashboard/*`, the session activity counter and the usage totals | unset |
| `AI_AGENT_INTERNAL_TRACES` (`1`) | the recorder, the trace store, `/internal/traces/*` | unset |
| `AI_AGENT_TRACE_MAX_MESSAGES` (50), `AI_AGENT_TRACE_MAX_BYTES` (2,000,000) | the store bounds; read only when traces are on | unset |
| `AI_AGENT_ADMIN_TOKEN` (exists) | the bearer token of every internal route | **enables nothing alone** |

**Of the web project** (its `.env`, never the service's; read only in `composition-root/server/config/env.server.ts`, which validates once and names only the bad variables):

| Name | Default | What |
|---|---|---|
| `AI_AGENT_BASE_URL` | `http://127.0.0.1:7998` | where the service is; must be a local address unless `WEB_UI_ALLOW_REMOTE_AGENT=1` |
| `AI_AGENT_ADMIN_TOKEN` | none | the bearer token the web server sends to internal routes; **server only, never `NEXT_PUBLIC_`** |
| `WEB_UI_HOST`, `WEB_UI_PORT` | `127.0.0.1`, `9003` | where the web project listens (Q15-24); a small launcher passes them to `next dev` / `next start`; the host is refused unless it is a local address |
| `WEB_UI_ALLOW_REMOTE_AGENT` | unset | allows an agent that is not on this machine (Q15-14) |
| `WEB_UI_ALLOW_PRODUCTION` | unset | without it the web server answers 404 to every route when `NODE_ENV=production` (it is a development tool; Q15-15) |

The service's deployment files (`k8s/`, `.github/workflows/`, `.env.github`, `Dockerfile`) never set the four switches (`.env.github` gets the names, a comment and **no value**; the workflow's `env:` list does not name them), `web_ui/` is in `.dockerignore`, and the web project has **no** Dockerfile, no deploy workflow and no K3s file. Extra guard (Q15-4): the service **refuses to start** with a switch on when `APP_ENV=production`. At start, if any switch is on, **one WARNING line** names the switches (names only).

## 5. Security and privacy

- **What the internal routes expose.** Traces hold what the logs must never hold: the user's words, final prompts, tool arguments, tool answers (**customer data from Dynamics: orders, names, addresses**), raw model answers. The dashboard shows configuration and prompt text, never a key, a URL (an MCP server shows its host name only), an `inputs` value of someone else's message or a request `token`.
- **Always redacted in the recorder (so it is never stored)**: the `token` field of a request, any `Authorization` header, any value of a key named like `token`, `api_key`, `secret`, `password` or `authorization` inside arguments or answers, every environment value, the URL of an MCP server (only its host name may be shown on the Dashboard). A test builds a message with each and checks the store.
- **Not redacted by default**: the user's words and tool answers (that is the purpose). Masking is Q15-20.
- **The web project is the only holder of the admin token**; it is in its server environment, absent from the bundle (a guard test searches the build output for the variable name and a sample value), never logged (the logger port never receives a body, a header or a token), never sent to the browser. The `token` of a profile typed in the Testing form travels in the body to the service and is not stored by the page or the web server.
- **The web server is not an open proxy**: closed route list, origin check on POST, a fixed target (`AI_AGENT_BASE_URL`, local unless allowed), security headers as in the other projects (`nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, a JSON-only CSP on `/api`), listening on `127.0.0.1` (`next dev -H 127.0.0.1`).
- **Bounded in memory, no disk, no Langfuse, no logs** for traces; restarting the service clears them.
- Documents to update: `docs/security/security.md` (new section "Internal routes and the web project"), `docs/operations/monitoring.md` (the trace store is not a log), `docs/deployment/deployment.md`.

## 6. Impact

**Service architecture (ADR-022).** New code stays in the three modules: runtime (port, emitter, store, doors, session activity, usage totals, dashboard views), client_connection (`TraceRoutes`, `DashboardRoutes`, ports and adapters to the runtime), composition root (one function per switch in `dependencies/`, the groups chosen in `create_app` like today the admin routes and the watcher). The engine changes only if the snapshot lacks MCP servers or the level that chose a model *(to check)*. `tests/architecture/test_module_rules.py` passes unchanged. **No `/ui/` route, no `WebUiRoutes`, no `web_ui_root`.**

**Repository.** `web_ui/` is a **separate project inside this repository**: its own `package.json`, lockfile, `node_modules` (git-ignored) and tool configuration. `scripts/check_layout.py` does not scan it (it is not one of the three modules); `scripts/check_docs.py` skips `web_ui/` (its documents are checked by its own tools) *(to check how the script lists folders)*; `.dockerignore` excludes it. The Python suite is unchanged.

**Golden file.** Recording is a side channel; `tests/session_runtime/golden/flow_golden.json` **does not change**; a golden run with the emitter active must give the same file (one test).

**Existing code.** `ProfileRunner.run`, `FlowBuilder.build` and `MessageService.__init__` get an optional trace argument that defaults to the null emitter. `AdminRoutes` and `/docs` change as in 3.2; the existing admin tests set `AI_AGENT_INTERNAL_ADMIN`.

**Size of the web project (honest estimate).** The structure puts one type per file, so about **300 small files and 6,000 to 8,000 lines** (domain about 25 files, application about 70, contracts about 25, handlers about 25, screens and components about 35 plus 15 copied shadcn components, outbound adapters about 25, composition roots about 15, `app/` about 25, tests about 45). The six definition forms (section 2.10, Q15-30 B with structured forms) add about 50 files, so the estimate is **about 350 files and 8,000 to 10,000 lines**. To keep it down: **two areas only** (`testing` with the trace, `dashboard`), and the Dashboard is one generic `ReadView` use case over a closed list of views with one column definition per view in the UI, not one use case per table (Q15-19).

**Documents** (each in the same change): the service's `architecture.md`, `README.md` layout, the generated trees, `api.md`, `requirements.md`, `environment-variables.md`, `.env.example`, `.env.github`, `deployment.md`, `security.md`, `monitoring.md`, `CLAUDE.md`, the task files, the board, `ORDER.md`, ADR-023; and, inside `web_ui/`, its own `README.md` and `docs/` in the same layout as the other web projects (Q15-22).

**Performance of the service.** Switch off: one `if` per event point. Switch on: a copy of the state before and after a step and a lock per event; I will measure it with scripted models and report the number.

## 7. Risks and open decisions

The decisions are the answers of [Q15](../setup/questionnaires/Q15_web-ui.md) (answered 2026-11-30, including five follow-ups 38 to 42). Where the answer was not the default: traces can be deleted (8 B), Testing treats every profile alike and only warns that real models cost money (26 B), **no mock profile** (27 B), the Dashboard **creates tagged versions** from forms (30 B, section 2.10), the MCP host name is shown (31 B), and the build is not stopped when it passes the estimate (34 B). The ones that changed the most: the switch names (Q15-1), `/admin` and `/docs` becoming switched (Q15-2), whether any deployed environment may turn switches on (Q15-3), the store (Q15-6), backend-for-frontend or direct browser calls (Q15-13), the level of the structure (Q15-17), the language of the screens (Q15-18) and real models in Testing (Q15-26).

**Risks.**

1. *The instrumented path is the hot path.* Mitigation: null emitter, active-only work, a measured number.
2. *Threads.* The actions of a step may run in threads; emission must be thread-safe and ordered by `seq`. Mitigation: the lock and a test with parallel actions.
3. *A tool answer or customer data in memory and on the screen.* Mitigation: switches off in production, token, redaction, bounds, no disk, the web project is local only.
4. *`FlowState` as plain data* may not exist or may hold objects that do not serialise. Mitigation: a view function and a test per field of `state_fields.json`.
5. *Contract drift between the service and the zod schemas of the web project.* Two codebases describe the same routes. Mitigation: one contract file per route on the web side, a conformance test of each against a recorded real answer of the service, and (Q15-23) an optional check against `/openapi.json`.
6. *Weight of the structure for a developer tool.* About 300 files for a dev page. The structure is a requirement; the mitigation is the two-area limit and the generic dashboard view.
7. *Breaking `/admin` and `/docs` defaults* (Q15-2).
8. *The web project could be exposed by mistake* (a deploy, a port forward). Mitigation: no deploy files, `.dockerignore`, local bind, production guard, local-agent guard.
9. *SSE through the Next server*: a streamed response must not be buffered or cut. To confirm in the first test against the real service.
10. *Next.js and tool versions move*; the lockfile pins them and the bundled docs are read before the first line.
11. *`request_id` from the client* may repeat. Mitigation: a repeated id starts a new run with a suffix; the page always sends a fresh UUID.

## 8. Plan (epic T-13, written only after your OK)

| Task | What | Size |
|---|---|---|
| T-13.1 | Decisions: the questionnaire, the answers, the ADR | S |
| T-13.2 | Service: switches, start WARNING, production refusal, `/admin` and `/docs` under their switches, tests with every switch unset and set | M |
| T-13.3 | Service: trace model and store (`TracePort`, `MessageTrace`, `NoTrace`, `MemoryTraceStore`, redaction, bounds, read door) and tests | M |
| T-13.4 | Service: emission in the runner (message, steps, state diff, prompt, models, tools) and tests; golden unchanged | L |
| T-13.5 | Service: trace routes (list, events, SSE, late, absent and lagging reader, tokens) | M |
| T-13.6 | Service: dashboard (`SessionActivity`, `UsageTotals`, views of the snapshot, prompt preview, routes) and tests | L |
| T-13.7 | `web_ui/` scaffold: project, tooling, guards, `check` script, docs skeleton, design-system components, shell and empty menus | M |
| T-13.8 | `web_ui/` domain and application: trace tree, link of step inputs, use cases, screen services, ports, fakes, tests with no DOM | L |
| T-13.9 | `web_ui/` contracts, BFF handlers, outbound clients, composition roots, switch detection, tests against a fake service | L |
| T-13.10 | `web_ui/` Dashboard screens (generic data table, prompt preview) | M |
| T-13.11 | `web_ui/` Testing screens (client form, payload and response, live tree, finished tree, controls) | L |
| T-13.12 | Service: create-only mode of the admin `PUT` (409), the dependents route, and their tests; the trace delete routes | M |
| T-13.13 | Deployment files and scripts of the service, every document of the table in `CLAUDE.md`, the board, `ORDER.md`, CI for `web_ui` (Q15-21) | M |
| T-13.13b | `web_ui/` definition forms: six forms, tag field, the chain, removal of tagged versions, tests | L |
| T-13.14 | Verification: full Python suite, `check_docs`, `check_layout`, `check_agent`, `npm run check`, then the service and the web project running with the switches on (both menus, a message that succeeds, one that stops, live tree, state diffs, a tagged version created and removed) and with every switch off (no internal route; the page says unavailable). **There is no mock profile (Q15-27 B): the live run uses real models, so I ask you first and state the profile and the budget (1 or 2 messages)** (Q15-43); the service is also covered by scripted-model tests; report of what was and was not checked | M |

Order: T-13.1, 13.2, 13.3 and 13.12 first; 13.4 and 13.5 either order; 13.6 independent of the trace; 13.7 can start in parallel with the service tasks; 13.8 to 13.11 need the contracts of the routes they call; 13.13 and 13.14 last. Real models are not run without your word.
