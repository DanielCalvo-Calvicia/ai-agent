# Configuration

Everything you can set, where, and what wins. Secrets live only in `.env` (never committed, never printed, never copied
into docs or tests); this file names variables and never shows a value.

## 1. Where settings come from

1. The process environment (what the Kubernetes Secret of the deploy or your shell exports) always wins.
2. `.env` in the ai-agent folder, loaded at startup by `composition_root/config/project_paths.py` (`python-dotenv`, `override=False`). Copy `.env.example` to `.env`. **The application never reads a variable itself**: `engine/infrastructure/outbound/config/environment_settings.py` (`EnvironmentSettings`) gives them through `SettingsPort`, read each time they are needed, so a test gives its own.
3. The code defaults listed below.
4. Files under `config/` (models, prices, budget) and `mcps/` (MCP servers).

`.env.example` and the code agree on every variable below; when you add one, add it to both and to this file, **and to `.env.github` and the `env:` block of `.github/workflows/~step-6-deploy.yml`** if it should be settable in a deployed environment (section 7). In the
Robot workspace, a sibling `deployment/` project used to regenerate its settings files from `.env.example` (`deployment/scripts/env_inventory.py --write`); it is not in this repository.

## 2. Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `HTTP_ADDR` | `:7998` | address the server listens on: `host:port`, or `:port` for every interface (the name and format of `dynamics_microservice`; it replaced `AI_AGENT_HOST` and `AI_AGENT_PORT`, which are no longer read). A wrong value stops the start |
| `AI_AGENT_RELOAD` | `1` | `1` = uvicorn auto-reload (development), `0` for a stable run (the image and the deploy set `0`) |
| `AI_AGENT_ADMIN_TOKEN` | unset | the bearer token of every internal route that holds data (ADR-023, T-13.2): every call needs `Authorization: Bearer <token>` (compared in constant time, never logged or answered). **It enables nothing alone**: each internal group needs its own switch below. A switch of a group that holds data that is on while this is unset is not enabled and one WARNING says so. It is a secret (a GitHub Secret, not a Variable) |
| `AI_AGENT_INTERNAL_ADMIN` | unset (off) | `1` = the `/admin` routes exist (T-12.20: add, replace, remove, read and list the definitions of the agent while it runs, and ask for a reload; `docs/api/api.md`); they need the token too. **Before T-13.2 the token alone enabled them** |
| `AI_AGENT_INTERNAL_DOCS` | unset (off) | `1` = `/docs`, `/redoc` and `/openapi.json` exist (no token: a browser cannot send one, and they hold no data). **Before T-13.2 they always existed** |
| `AI_AGENT_INTERNAL_DASHBOARD` | unset (off) | `1` = the read-only dashboard views (`/internal/dashboard/*`, T-13.6) and the counters of sessions and usage they show (built only with this switch); needs the token |
| `AI_AGENT_INTERNAL_TRACES` | unset (off) | `1` = the trace of every message, kept in memory, and its routes (`/internal/traces/*`, planned in T-13.3 to T-13.5); needs the token. The trace holds the user's words, prompts and tool answers |
| `AI_AGENT_TRACE_MAX_MESSAGES`, `AI_AGENT_TRACE_MAX_BYTES` | 50, 2,000,000 | only read when the traces switch is on: how many messages the trace keeps (the oldest is dropped) and the most one message may hold (a longer value is cut and marked). Not a positive whole number = the default |

**The four `AI_AGENT_INTERNAL_*` switches are never set in a deployed environment** (not in `.env.github`, not in the deploy workflow, not in `k8s/`; a test reads those files): with `APP_ENV=production` and any of them on the service **refuses to start**, and in every environment one WARNING at start names the switches that are on (names only). Only the value `1` turns one on.
| `AI_AGENT_WATCH_CONFIG` | unset (off) | `1` = a thread compares a fingerprint of the configuration files (`profiles/`, `flows/`, `step_defs/`, `model_sets/`, `mcps/`, `config/state_fields.json`, `prompts/`) every 5 seconds and reloads them when it changes (T-12.13). A result where `default` cannot run is refused and the old snapshot stays. The service does not USE the new snapshot yet: the runtime switches to it in T-12.18 |
| `AI_AGENT_PACKS_DIR` | unset (`packs/` of the project) | The folder the packs are read from ([ADR-025](../decisions/ADR-025-resource-packs.md)): one subfolder per pack, each with the layout of `resources/` and an optional `pack.json`. A relative path is relative to the project folder; an absolute one is used as it is. **Read by the service since T-15.14.** A Variable in `.env.github` and passed by the deploy workflow (T-15.11); the packs installed as packages need no setting. |
| `AI_AGENT_HISTORY_TURNS` | `6` (a profile's `settings.history_turns` wins; a value that is not a whole number of zero or more is `6`) | requests remembered per session: the last N entries (T-05.8), each with the user's words, the reply that was sent and the structured `Response` of the run; the steps read them as a user message and its reply (none when the reply is empty). A request whose run has no `user_goal` (the `gesture` profile, a movement nobody classified) adds no entry. Only triage and the project manager read them |
| `AI_AGENT_PARALLEL_ACTIONS` | `1` | independent actions of a plan that run together (`1` = one by one; tool calls stay sequential). Keep `1` on providers with a tokens-per-minute limit |
| `AI_AGENT_MAX_ATTEMPTS` | `3` | tries (the first included) of a failed LLM call, MCP tool or `retry` answer |
| `AI_AGENT_RETRY_WAIT_SECONDS` | `1` | seconds to wait before the second try of an LLM call that failed for lack of capacity (429, 5xx, timeout, no connection); it doubles on every try up to 8 times this value; `0` = no wait |
| `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` | `5` | how many MCP tool actions one message may run; the rest are **not run** (failed with a reason that says the limit was reached, so their dependants are skipped) and the writer is told in the actions' errors. A whole number; `0` = no limit; not a whole number or negative = `5`, with a warning (never `0`). Retries of the same action do not count; actions that are not tool calls are not counted |
| `AI_AGENT_MASK_PERSONAL_DATA` | `1` | hides the cells of personal columns (customer name, e-mail, phone, address, contact, tax and bank numbers) of a tool answer as `[hidden]` before any model sees it; `0`, `false`, `no` or `off` turns it off. Add it for real data; see [security](../security/security.md) |
| `AI_AGENT_MCP_CALL_TIMEOUT_SECONDS` | `30` | seconds one MCP tool call may take (connect, initialize and the call). Keep it above the 20 s a slow query makes `dynamics_microservice` wait before it answers `running`. Not a positive number = `30`, with a warning. Listing the tools of a server keeps its own 10 s limit |
| `AI_AGENT_CHECK_MCP_<NAME>` | unset | `1` = optional reachability check of the MCP server `<NAME>` (its name in upper case, anything that is not a letter or a digit as `_`, for example `AI_AGENT_CHECK_MCP_DYNAMICS_MICROSERVICE`): it lists that server's tools, over the network, at start-up and on every `GET /available`, and **only logs** a warning naming the server when it is not reachable. `/available` answers the same either way; with this set the call takes up to 10 s per checked server. Unset or `0`: nothing is checked |
| `AI_AGENT_SPEECH_CHARS_PER_SECOND` | `14` | how fast the robot talks; the gesture lasts about as long as the reply takes to say at this rate (`AI_AGENT_EXPRESSION` was removed in T-05.7: the client asks the `gesture` profile) |
| `AI_AGENT_EXPRESSION_SEED` | empty | a number makes the gestures repeatable (tests); empty = random |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `MISTRAL_API_KEY`, `GROQ_API_KEY`, `COHERE_API_KEY` | empty | provider keys; set only the providers you use. `ANTHROPIC_API_KEY` is the key of the Claude profiles (`claude_haiku`, `claude_sonnet`). The default models are Google's, so `GOOGLE_API_KEY` is the one a default run needs (the free tier is enough). `GITHUB_PAT` and `GITHUB_API_KEY` are no longer read (GitHub Models is retired, ADR-012). `GET /available` is true when one of them or `OLLAMA_URL` is set |
| `GOOGLE_URL`, `MISTRAL_URL`, `GROQ_URL`, `COHERE_URL`, `OLLAMA_URL` | empty | OpenAI-compatible base URLs of those providers (`GITHUB_URL` is no longer read). No Mistral model can be chosen until an API id is verified, so `MISTRAL_API_KEY` and `MISTRAL_URL` are kept for it but unused. OpenAI and Anthropic are native and need no URL |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST` | empty | optional reporting to Langfuse (section 5). Empty host = the EU cloud |
| `AI_AGENT_LANGFUSE_BACKEND` | empty | `telemetry` = report through the vendored `telemetry` library (development and testing stage); empty or any other value = the simple reporter. Only read with the Langfuse keys set |
| `MCP_FILESYSTEM_DIR` | unset | folder mounted by the `filesystem` server (in no pack since T-15.7; `${NAME}` is expanded in every `mcps/*.json`; a variable that is not set stays as written) |
| `DYNAMICS_MCP_URL` | unset | full URL (with its `/mcp` path) of the Streamable HTTP endpoint of `dynamics_microservice`, read by `mcps/dynamics_microservice.json`. A public IP and port over plain HTTP in the first stage. Never committed. Unset = that server is skipped with a warning |
| `LOG_LEVEL`, `LOG_FORMAT`, `LOG_OUTPUT`, `SERVICE_NAME`, `TRACE_EXPORT_*` | see shared-logging | read by the shared logging package (`shared-logging/docs/logging.md`): level (`INFO`), format (`json`), destination (`stdout`), the `service` field (`ai-agent`) and the optional export of spans |
| `APP_ENV` (also `ENVIRONMENT`) | `development` | the `environment` field of every log line, read by the same package. The deploy sets it to `development` or `production` |

Not settings any more: `AI_AGENT_FAST_PATH_ENABLED` (removed with the four-flow redesign: `task_category.domain` decides which
flow answers) and Orchestrator's `AI_AGENT_FLOWS` (Orchestrator makes one call per utterance). Orchestrator's `AI_AGENT_SPEAK_MOVEMENTS` is
Orchestrator's own setting and arrives with every message as `speak_movements`.

`GET /available` only checks that a provider key or `OLLAMA_URL` is configured. It never calls an LLM, so it cannot tell
whether the key is valid or the provider reachable.

### The developer page `web_ui/` (its own `.env`, not the service's)

`web_ui/` reads its own variables, listed in [`web_ui/.env.example`](../../web_ui/.env.example) and [web_ui/docs/configuration](../../web_ui/docs/configuration/README.md): `WEB_UI_HOST` (default `127.0.0.1`, must be a local address), `WEB_UI_PORT` (default `9003`), `AI_AGENT_BASE_URL` (the service; local unless `WEB_UI_ALLOW_REMOTE_AGENT=1`), `AI_AGENT_ADMIN_TOKEN` (the same value as the service's, server side only) and `WEB_UI_ALLOW_PRODUCTION` (with `NODE_ENV=production` every route answers 404 unless it is `1`). None of them is a repository Variable or Secret, and no deployment sets them.

## 3. Which model answers each step

**No environment variable chooses a model** (`AI_AGENT_MODEL_PHASE_<n>`, `AI_AGENT_MODELS_FILE` and `AI_AGENT_FALLBACK_MODELS` were removed in T-05.5, and
the old `step_models.json` with them). A model change is a file change and a new start: nothing is read again while the service runs.

A step has an **ordered list** of model ids: the first one answers and the next ones are tried, once each, when it is out of capacity (ADR-014). The list comes
from a **model set** (`model_sets/<name>.json`, a table with `default` and one entry per step) or from a profile, and the most specific value wins and replaces the broader
one as a whole (PR-005 section 5). For a step of a flow, in the profile that is asked, first match wins (`session_runtime/domain/operations/models/model_chooser.py`, `ModelChooser`):

1. `flows.<flow>.steps.<step>.models`: that step, in that flow;
2. `overrides.<step>.models`: that step, in every flow;
3. `flows.<flow>.models`: every step of that flow;
4. `models`: every step;
5. the code default (`DEFAULT_MODEL` of the step file: a Google model with a free tier, ADR-012: `gemini-3.1-flash-lite` for triage, data
   engineer, answer checker, clarification and emotion reader, `gemini-3.6-flash` for the others).

A level is a list of ids or the **name of a model set** (a step takes the entry of the set for that step, else its `default`). Until profiles choose theirs (T-05.7) the
service runs on one model set, `proven` (`DEFAULT_MODEL_SET`). A model set file:

```text
{ "schema_version": 1, "name": "<name>", "_about": "...",
  "default": ["<model id>", "<fallback id>", ...],
  "<step name>": ["<model id>", ...] }          one entry per step that differs; keys that start with _ are comments
```

Step names: `triage_specialist`, `project_manager`, `safety_quality_gatekeeper`, `cognitive_worker`, `mcp_operator`,
`data_engineer`, `draft_writer`, `editor_in_chief`, `answer_checker`, `user_clarification`, `motion_planner` and `emotion_reader`. An unknown
step, model set or model fails when the model set is used (at start for the one the service runs on), with the file and the key in the message. A model id must exist in
`engine/domain/base_objects/llm/_shared/value_objects/known_models.py`.

Model sets shipped (the ten tables of the old `step_models.json`, with the fallbacks of each written in its lists): `proven` (**the one the service runs on**: every step on `gemini-3.1-flash-lite`, which has an end-to-end run of 2026-09-21 and answered 10 free-tier calls in a row, then `gemini-3.5-flash-lite` and `gemini-3-flash-preview` as fallback; it replaces `gemini-2.5-flash`, which Google no longer gives to new keys), `budget`, `balanced`,
`quality`, `budget50`, `budget50_groq`, `claude_sonnet`, `claude_haiku` (Claude through Anthropic's OpenAI-compatible endpoint, ADR-013: `claude-haiku-4-5` on every step and `claude-sonnet-5-5` for the planner; needs `ANTHROPIC_API_KEY`; run once on 2026-10-28), `claude_mixed` (`claude-haiku-4-5` on every step except the planner, the writer and the editor, which use `claude-sonnet-5-5`; run on 2026-10-28) and `google_free` (`gemini-3.1-flash-lite` for triage, cleaning, checker, question and emotion reader, `gemini-3.6-flash` for the
other steps; Google models with a free tier, needs only `GOOGLE_API_KEY` and `GOOGLE_URL`; on the free tier `gemini-3.6-flash` returned 429 after about 7 calls in 30 s,
and Google uses free-tier content to improve its products; **untested as a combination**; decided in PR-004). The Claude sets are one-item lists on purpose: customer data must not move to another provider because one had a bad minute.

See what every step of every profile uses and what it costs (nothing is sent to a provider), and write the generated documents
(since T-05.17 these tools read the **assembled profiles**; `tests/manual/show_models.py` is gone):

```powershell
& windows\Scripts\python.exe scripts\check_agent.py --explain special                  # one profile in full: steps, models and where they come from, tools, prompts, hash, cost of a full plan
& windows\Scripts\python.exe scripts\model_tables.py                                   # the model of every step of every profile, with its price
& windows\Scripts\python.exe scripts\model_tables.py --step=project_manager            # every model for a step, cost per call and rating, and which profiles use it
& windows\Scripts\python.exe scripts\model_tables.py --profiles                        # docs/models/profiles.md: one table per profile
& windows\Scripts\python.exe scripts\model_tables.py --write                           # docs/models/gemini_models_per_step.md
& windows\Scripts\python.exe scripts\run_profile.py special --label before             # the fixed set of messages (13, `tests/manual/README.md`) on the REAL models (asks first; costs money); --label names the report, to run a change before and after
```

`config/gemini_models.json`, `other_models.json` (prices and ratings), `budget.json` (the monthly budget) and
`measured_runs.json` feed the cost tools. `docs/models/gemini_models_per_step.md` and `docs/models/models_per_step_budget.md` are
**generated** from them (`model_tables.py --write` and `--budget`); `docs/models/cost_of_a_full_plan.md` by
`tests/manual/estimate_cost.py --write`; `docs/models/profiles.md` (one table per profile, from the assembled profile) by `model_tables.py --profiles`. Do not edit those four by hand. The cost and budget tables cover the text flows'
steps only; `motion_planner` can be set like any step and is left out of those tables.

## 4. MCP servers (`mcps/*.json`)

One file per server, `{ "<name>": { "type": ..., ... } }`. Servers of `type: sse` and `type: streamable_http` work (the transport is chosen by `type`; any other type is skipped with a warning). `aws_microservice` is `sse` (hardcoded
to `http://localhost:8080/mcp/sse`: edit the file when that service runs elsewhere; nothing uses it yet). The
`fetch` and `filesystem` servers are stdio (Docker), so they are skipped with a warning and never offer tools. The special
flow's project manager is still told which servers exist, so it may plan an action that cannot run (a known gap). Servers
that are unreachable offer no tools (listing times out after 10 s). A successful listing is kept for the life of the process; a **failed** one is not tried again for 60 s, so a server that is down costs one 10 s wait per minute, and one that comes back is picked up after that minute. A server that offers no tools is **left out for the message**: the planner is neither told it exists nor allowed to name it (`server_names`, `describe_servers`). That applies when the agent has a tools port (always, in the running service).

- `mcps/dynamics_microservice.json` is `streamable_http` and takes its URL from `DYNAMICS_MCP_URL`. No environment or company is configured or sent: the Go service uses its defaults (the sandbox).
- A server whose `url` still holds a `${NAME}` (the variable is not set), whose type the client cannot speak (`stdio`) or whose job protocol does not exist is **left out when the MCP adapter is built** and logged as `MCP server left out` with the server name and the reason (never a URL); the other servers keep working, and a profile that names it stays enabled and is simply not offered its tools.
- `allowed_tools` (optional list in the server file): the catalog offers only those tools; any other tool the server lists is hidden, never callable, and logged as a warning with its name. A file without the list offers every tool. `mcps/dynamics_microservice.json` allows the workflows `customer_orders`, `order_status` and `customer_card`, the three SEUR shipment workflows (`shipment_tracking`, `order_shipments`, `shipment_status`; T-07.10) and the helpers (`get_guidance`, `list_workflows`, `get_job_result`, `cancel_job`). It also declares `job_protocol` (`dynamics_v1`), `job_read_tool` and `job_cancel_tool` (ADR-018): which protocol finds and follows a job in an answer; each of the three must name a tool of `allowed_tools`.

## 5. Retries, failures and what the user hears

- An MCP **tool call** is tried once more (once, not `AI_AGENT_MAX_ATTEMPTS` times) only after a transport error (the server could not be reached or the connection broke) or `error (retry_later)`. A timeout, `error (input)`, `error (not_found)`, `error (source_problem)` and `error (internal)` are final. A timeout says so in its message, so the planner can tell it from a tool error. The retry is logged with the tool name and the reason only, never an argument or an answer. The tool calls of one message may wait **60 s in total** (a fixed budget, not a setting: `MAX_TOOL_WAIT_SECONDS` in `action_executor.py`), the follow-up of a query that is still running included: each call gets what is left of it, and when nothing is left the call is not made and answers a timeout. When a tool failed for good (including a retry that failed again), the step that used it is **not asked again** by the action loop, whatever `AI_AGENT_MAX_ATTEMPTS` says; a step that produced nothing for another reason still is.
- A failed LLM call is retried up to `AI_AGENT_MAX_ATTEMPTS` unless the provider answered HTTP 400, 401, 403 or 404 (a bad request, bad credentials, not allowed, unknown model: trying again cannot help). After a lack of capacity (429, 5xx, timeout, no connection) it waits `AI_AGENT_RETRY_WAIT_SECONDS` first (doubling), and a 429 that says "per day" stops the tries on that model. Then the `fallback_models` of the active profile (a list in the old `step_models.json`, or `AI_AGENT_FALLBACK_MODELS`) are tried once each; the Claude profiles have none (ADR-014).
- A step whose answer says `retry` or `error` runs again, up to the same limit.
- When it still fails, `/session/message` answers `success = false` with a speakable apology in `response` (what happened, in
  which activity, why) and the technical reason in `message`.
- `error_code = SESSION_NOT_FOUND` means the session does not exist here (sessions are in process memory only and are lost
  when the service restarts): the caller opens a new session and resends the message once.

## 6. Langfuse (optional)

With both keys set, every message is a trace and every LLM call a `generation` (model, tokens with the thinking tokens
counted, cost from the price files of `config/` read by `engine/application/services/files/price_list_loader.py`). **The generations also carry the payload sent and the answer
received, so the user's text and the prompts reach Langfuse.** Use a project you trust with them, or leave the keys empty.
A failure of the reporter never breaks a call. A chat can be named with `session_name` at `/session/start`: its messages
are grouped under it.

## 7. Settings in a deployed environment (GitHub Actions)

In the cluster there is no `.env`: `.github/workflows/~step-6-deploy.yml` writes every setting that is set as a key of the Kubernetes Secret `<PROJECTNAME>-secrets` and the pod reads it with `envFrom`. [`.env.github`](../../.env.github) lists, by name only, the repository Variables and Secrets: every variable of the tables above (keys and private hosts are Secrets, the rest Variables) has one with the same name, except `DYNAMICS_MCP_URL`, which comes from `DYNAMICS_MCP_URL_DEVELOPMENT` or `DYNAMICS_MCP_URL_PRODUCTION` according to the environment. The workflow **computes** `PROJECTNAME`, `APP_ENV` and `HTTP_ADDR` (`:` plus `30000` or `31000` plus the Variable `PORT_OFFSET`), and they win over anything else; the image sets `AI_AGENT_RELOAD=0`. Two Variables belong to the workflows and are not read by the process: `DEPLOY_ENABLED` (`false` = nothing is deployed) and `PYTHON_VERSION` (image and test job, default `3.14`).
