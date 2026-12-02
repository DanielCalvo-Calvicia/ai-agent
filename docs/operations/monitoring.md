# Monitoring and operations

## Probes

| Endpoint | Meaning |
|---|---|
| `GET /health` | Liveness. Calls no LLM and no dependency |
| `GET /available` | Readiness-like: a provider key or `OLLAMA_URL` is configured. It never calls an LLM, so a bad key or an unreachable provider is not detected. It answers the same whatever happens to the MCP servers; with `AI_AGENT_CHECK_MCP_<NAME>=1` it also lists that server's tools (up to 10 s) and only logs a warning when it is not reachable |

## Logging and tracing

- `shared_logging` (`init_logging("ai-agent")`, `TracingMiddleware`, installed from the wheel in `vendor/`). Messages are constant strings with keyword fields. `LOG_LEVEL`, `LOG_FORMAT`, `APP_ENV` (also what makes the service refuse a switched-on internal route in production, ADR-023; the `environment` field: `development` or `production` when deployed) and `TRACE_EXPORT_*` are read by that package (`shared-logging/docs/logging.md`). In the cluster the logs are one JSON object per line on stdout, as the pod's log.
- The trace headers are forwarded to the MCP servers (`engine/infrastructure/outbound/mcp/connection/client_manager.py`).
- Never log a provider key, a token or the content of `.env`.
- At each request: `Profile refused` (WARNING: the profile name only if it looks like a name, and the reason `unknown_or_disabled_profile`, `no_token` or `wrong_token`; never the token) and `A waiting question was discarded` (the session id). No token and no `inputs` content in any log, metric or span (T-05.9).
- At start (`composition_root/startup/startup_report.py`): `Configuration loaded` (counts of profiles, flows, step declarations and model sets, `profiles_ready` and `problems`), `Configuration problem, run scripts/check_agent.py for the details` (the file and a COUNT of problems, never the text), `Profile disabled` (the name) and `MCP server file has a problem` (the file), the last three at ERROR, and `MCP server left out` (WARNING: the server name and the reason, never a URL). **The service does not start when the `default` profile is unusable** (`StartupError`, with the same advice). A problem message names a file and a key and never a token value. A wrong profile is disabled and the service starts; `scripts/check_agent.py` is the strict check (T-05.6).
- The libraries under the MCP client are kept at WARNING whatever `LOG_LEVEL` says (`quiet_client_libraries()` in `engine/infrastructure/outbound/mcp/quiet_libraries.py`, applied when the client manager is imported and again when the MCP adapter is built after `init_logging`): `httpx` logs the full URL of every request at INFO, `httpcore` the address it connects to and `mcp.client` the whole message it sends (the tool arguments) at DEBUG. A test fails if any of them reaches a log again.
- A failed MCP listing is logged once per minute at most, with the server name and the **class** of the error (`error_type`), never its text, traceback or URL. The optional check (`AI_AGENT_CHECK_MCP_<NAME>=1`) logs `MCP server is not reachable or offers no tools` with the server name, at start-up and on `/available`; for a server that is up its one INFO line `MCP server checked, it is reachable` also carries `not_read_only`, the names of the tools their server does not mark as read-only (`readOnlyHint`), which the fast path never runs (T-08.4).

## The configuration while the service runs (T-12)

- A reload (the admin route `POST /admin/reload`, a definition written through `/admin`, or the watcher) logs `Reload refused: ...` at ERROR with a count or an `error_type` when it is refused (only when `default` cannot run, or the assembly fails; the running snapshot stays), `Profile disabled` with the profile name, and `Configuration change seen` with `status` and `version` when the watcher found a change. The watcher is off unless `AI_AGENT_WATCH_CONFIG=1` and logs `Watching the configuration failed` with `error_type` if it cannot read the files. No log line holds a definition's text.
- The version of the current snapshot is in the start-up report; a message uses the snapshot that was current when it started.

## The trace of a message is not a log (ADR-023, T-13.3)

With `AI_AGENT_INTERNAL_TRACES=1` (a developer machine, never a deployed environment) the service keeps the **events of the last messages in memory**, in a store of its own: `TracePort` (the runtime writes into it) and `TraceStorePort` (the client reads it). The events hold what a log never may: the user's words, final prompts, tool arguments and answers, raw model answers. **They never reach a log line, a metric, a span or Langfuse**; `tests/architecture/application_guard/test_logging.py` still rules every log call. The store is bounded (`AI_AGENT_TRACE_MAX_MESSAGES`, 50, the oldest is dropped; `AI_AGENT_TRACE_MAX_BYTES`, 2,000,000 per message: a longer value is cut and marked `truncated`, and one `trace_truncated` event says where the message stopped being kept) and lost on restart. With the switch off no store, lock or event exists (`NoTrace`). A writer never waits for a reader: a reader asks with the sequence number it has, so one that comes late gets the replay and one that never comes changes nothing. The routes that read it are in [api](../api/api.md) (`/internal/traces`, T-13.5): a list, the events after a sequence number, a live stream (server-sent events) and the deletion.

**What the runner writes (T-13.4).** With the switch on, `MessageService` opens the trace of each message under its `request_id` (a message with none gets an id) and the runner writes: `message_accepted` (profile, flow, the ordered steps, snapshot version, `profile_hash`, whether it answers a waiting question, the request **without its token**), per step `step_started` (the fields it declares it reads, with their values, and the tool servers its scope allows), `step_state_written` (what it added, changed and removed in the state), `step_ended` (status and time) and `step_attempt` when its answer says retry; per model call `prompt_built` (the final prompt and the schema), `model_call_started`, `model_retry`, `model_fallback` and `model_call_ended` (the raw answer and the **same** tokens and cost that `MessageMetrics` recorded, with the `request_id` of that record); per tool call `tool_call_started` and `tool_call_ended` (name, arguments, full answer, outcome, tries, time); `flow_stopped` (a failure, a pause for the user or a refusal) with `step_skipped` for every step not run; and `response_built` and `message_ended` (time, tokens and cost, which are the sums of the metrics). The place of an event in the tree is its `node`: `<step>/<attempt>` for a step and `<step>/<attempt>/model|tool/<n>` for its calls. **With the switch off none of this is built**: the runner gets a trace that is never active and no state is written out. The answer, the prompts and the number of model calls are the same with the trace on and off (tests).
## The developer page logs no body (ADR-023, T-13.10)

`web_ui/` writes one JSON line per event with the event name and small facts only (a route, a code, a count, a time): never a request or response body, a header, the admin token, the profile token or the words of a user (`LoggerPort` cannot hold an object; tests check the lines). What it shows of a message comes from the trace routes above, not from a log.

## What the dashboard counts (ADR-023, T-13.6)

With `AI_AGENT_INTERNAL_DASHBOARD=1` the service counts, in memory and lost on restart, what it has been doing: for each open session when it began, how many messages (and how many failed), which profiles, and the tokens and cost; and the totals since start by profile, flow, step and model. They are built from the records of each message (`MessageMetrics`: the step, the model, the tokens, the cost) when the message ends, so they agree with the events of the trace and with Langfuse; they hold no word of a user and no tool argument, and a failure to count never reaches the message. With the switch off nothing is built and nothing is counted. The views that show them are in [api](../api/api.md) (`/internal/dashboard/sessions` and `/usage`).

## Metrics

**One record per LLM call (T-05.15)**: `profile`, `flow`, `step` (the step name; `phase_id` stays beside it as a label, so the numbers of `config/measured_runs.json` still read), `model`, `client` (the `client` of the request, trust-based; empty when none), the tokens, the cost in USD (`cost_usd`: none when the model has no price in `config/`) `duration_ms` (T-08.2, in the record and the log line, not in the summary that the golden file holds: the wall time of the call of the step in milliseconds, measured by the runner with a monotonic clock; the waits and the fallback model are inside it; empty when nobody timed the call) and `profile_hash`, the SHA-256 of the assembled profile **without its token hash** (it changes when a model, a model set, the flow file, a tool or a prompt of the profile changes, and not when the token changes). The same call is one INFO log line, `LLM call`, with those fields (the hash cut to 12 characters) and the token counts, never a text, a token of a client, an `inputs` value or a tool value. `SessionMetrics.duration_by("step", ...)` totals the milliseconds the same way. Since T-08.3 an independent tool action is called by code, so a message has **no `mcp_operator` and no `data_engineer` record** for it (the tool call is still one `MCP tool call` line and one tool call record). A step that fails for good leaves one `WARNING` `LLM step failed` with `phase_id`, `model`, `error_type` and `duration_ms` only (no text). `SessionMetrics.total_by("profile", "model", ...)` totals the tokens by any of `profile`, `flow`, `step`, `model`, `client` and `message_cost()` gives the cost of the message (`summary()` has `total_cost_usd` and the new keys in every record). `SessionMetrics` also records tokens per phase, per model and per call for each message, and, next to them, the **MCP tool calls** of the message (`tool_calls` in `summary()`): for each one the tool name, the outcome, the duration in ms and the number of tries (a retry makes it 2; 0 means no server offered the tool). The outcome is one of `ok`, `timeout`, `input`, `not_found`, `retry_later`, `source_problem`, `internal`, `transport` (a call cut short by the 60 s the tool calls of a message share, or not made because nothing was left, is a `timeout`, with 0 tries in the second case): a tool error is read from the text `error (<kind>): ...` the Go service sends, and anything else is `internal`. **Never an argument or an answer.** Each call also leaves one log line, `MCP tool call` (`tool_name`, `outcome`, `duration_ms`, `attempts`). A tool call is only counted in the metrics when it happens inside an MCP step of the special flow; a call made anywhere else is still logged.

## Langfuse (optional)

Active when `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set (`LANGFUSE_HOST` empty means the EU cloud).

- Each message is a trace and each LLM call a `generation` named after its step: model, tokens (thinking tokens included) and cost (`engine/application/services/files/price_list_loader.py`).
- **Tags and metadata (T-05.15):** the trace is tagged `profile:<name>`, `flow:<name>`, `client:<name>` and `hash:<first 12 characters of the profile hash>` (only the ones that are set); every generation and tool span carries `profile`, `flow`, `client` and `profile_hash` as metadata, and every generation also the `step`. The token of a client and the `inputs` are never sent as tags or metadata.
- **The generations also carry the payload sent and the answer received, so the user's text and the prompts reach Langfuse.** Use a project you trust with them, or leave the keys empty.
- Each MCP tool call is a `span` named after the tool, child of the message's root span, with the outcome, the duration (ms) and the tries as metadata, **no input and no output**, and level `ERROR` when the outcome is not `ok`.
- A failure of the reporter never breaks a call.
- A chat can be named with `session_name` at `/session/start`: its messages are grouped under it.

## MCP tool calls: what slow and failing look like

| What you see | What it means |
|---|---|
| `MCP tool call` with a large `duration_ms` | a slow query; the Go service answers `status: running` after its own wait (about 25 s) and the MCP adapter follows the job up inside the 60 s of the message (T-07, ADR-018); every call is also in `SessionMetrics.tool_calls` and in Langfuse. Its `outcome` says how a followed job ended: `job_done` (read to its result), `job_cancelled` (the time was spent and the job was stopped), `job_running` (spent, with no cancel sent) or `job_unknown_shape` (an answer the protocol does not understand: it also logs the warning `MCP job answer not understood` with `server_name` and `protocol` only); `attempts` counts the call and its reads. Langfuse marks every outcome but `ok` and `job_done` as an error |
| outcome `timeout`, `attempts` 1 | the call hit `AI_AGENT_MCP_CALL_TIMEOUT_SECONDS` (30 s) or what was left of the 60 s of the message; never retried |
| outcome `timeout`, `attempts` 0 | no wait was left for this message: the call was not made |
| outcome `transport`, `attempts` 2 | the server could not be reached or the connection broke, once more tried |
| outcome `retry_later`, `attempts` 2 | the source failed for now, tried twice |
| outcome `input`, `not_found`, `source_problem`, `internal` | a tool error of that kind, never retried; the step is not asked again |
| warning `MCP tool failed for good, not asking again` | the action loop stopped re-asking the model after such a failure |
| warning `MCP action not run: the limit per message was reached` | `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE`; the writer tells the user |
| warning `MCP tool is not in allowed_tools, hiding it` | the server offers a tool the server file does not allow (for example a generic tool) |
| warning `MCP server url is not set, ignoring the server` | `DYNAMICS_MCP_URL` is not set |
| warning `Could not list MCP tools` (once a minute at most) | a server is down; the planner is not shown it and the reply says the data cannot be reached now |

What the user hears for a tool that failed is one honest sentence per kind, written by the last steps of the flow (see the prompts in [schemas-and-prompts](../rules/schemas-and-prompts.md)); an apology of the failure categories below is only for the language model, not for a tool.

## Failures and what the user hears

- A failed LLM call is retried up to `AI_AGENT_MAX_ATTEMPTS` unless the provider answered HTTP 400, 401, 403 or 404, waiting after a lack of capacity (`AI_AGENT_RETRY_WAIT_SECONDS`). Then the fallback models are tried: a `WARNING` "Answered by a fallback model" (phase, chosen model, fallback model; no prompt, no answer) says one answered, and "Fallback model failed too" says one did not. The metrics and Langfuse name the model that answered.
- A step whose answer says `retry` or `error` runs again up to the same limit.
- When it still fails, `/session/message` answers `success = false` with a speakable apology in `response` and the technical reason in `message`.

Categories (`engine/domain/operations/failure/failure_kind.py`): connection, timeout, rate limit, auth, not found, bad request, bad answer, reported error, unknown. The `error_code` of the answer is the kind in upper case (`AUTH`, `RATE_LIMIT`...); a request the domain refuses is `INVALID_REQUEST` and calls no model. A model answer the domain refuses is retried on the same model and then fails as `BAD_ANSWER` (it never goes to the fallback models).

## Debugging

See [debugging-the-flow.md](debugging-the-flow.md): follow one message step by step, run one step many times, stop in a debugger.

## Known operational limits

- The timeout of the **caller** of ai-agent (Orchestrator, or a web chat) is not known: the messages of the real run of 2026-11-11 (T-07.9) took 17.5 to 43.3 s on `claude_mixed` (almost all of it the 8 model calls; a tool call took under 1 s), so wait at least about 45 s, 60 s with a followed job;  a message that follows up a slow query can take up to 60 s of tool waiting (plus a cancel of up to 3 s) plus the model calls. Write the measured value here.
- The Dynamics tools were run only with scripted LLMs and a local fake of the service: nothing says yet how long a real message takes, what it costs or whether a job is followed to its result against the real service (the follow-up is code now and was tested with scripted servers only: T-07.9).

- Sessions are lost on restart (see [api](../api/api.md)).
- One real run since the four-flow redesign (2026-10-28, T-02.10): three messages on `gemini-3-flash-preview` through the manual chat script of the old layout (not ported), 10 calls, 18,203 tokens, correct answers; the active profile could not finish that day (Google 503 "high demand" on `gemini-3.1-flash-lite`: a failing call is retried 3 times with no wait, and one failing message took minutes). The configured profile was never run on a whole message.
- stdio MCP servers (`fetch`, `filesystem`) are skipped with a warning, but the project manager is still told they exist, so it may plan an action that cannot run.
