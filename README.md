# ai-agent

> **2026-11-19: the service runs on the new layers.** `domain/` (epic T-09, [ADR-020](docs/decisions/ADR-020-domain-base-objects.md)) and `application/`, `infrastructure/` and `composition_root/` (epic T-10, [ADR-021](docs/decisions/ADR-021-application-layer.md)) were written again from scratch; `old/` holds the code and tests of before, a read-only reference until T-10.19 deletes it. The first run on real models (T-10.18, 2026-11-20) covered the nine profiles, 75 messages, about $1.28, with the real Dynamics service; two messages failed (the fast profiles asked for shipments the service does not offer today).

The "mind" of the robot. It receives what the user said (text), **decides**, and returns what to say, which arm movements to
run and whether it is waiting for an answer. It **never controls hardware**: `orchestrator_microservice` calls it once per utterance
and acts on the answer (speaks it, moves the arms through the stepper).

- Port `7998` (`HTTP_ADDR`, default `:7998`). Python, FastAPI, hexagonal layout, LLM access through `ai_sdk`, MCP client.
- Logging and tracing: `shared-logging`. Contracts: the bundled `contracts` wheel. Both are wheels in `vendor/` (versions in `requirements.txt`).
- Status: **prototype**. Everything is tested with scripted LLMs; nothing has run against a real LLM since the four-flow
  redesign of 2026-10-05 (see [Known problems](#known-problems-and-decisions)).

## How it works

Every message goes through the **identification** flow (triage: what is this?). The `task_category.domain` it finds then
picks **one** flow that answers:

```text
POST /session/message
        |
   identification            1 triage                       classifies; asks the user if it cannot
        |
        +-- communication --> conversation    7 draft writer -> 8 editor                               a plain reply
        +-- movement ------->  movement       20 motion planner -> 21 motion validator (code)          movements + a spoken line
        +-- anything else --> special         2 project manager -> 3 safety gate -> 4/5/6 action        a task: plan, check,
                                              executor -> 7 draft writer -> 8 editor                    execute, write
```

- The flows never call each other and the service does not choose between them: a request runs the flow of ONE profile
  (`session_runtime/application/runtime/profile/profile_runner.py`); the client asks `identification` and then the profile that answers (T-05.7).
- A flow that asks the user a question is **resumed by the next message** (the answer), without identifying it again.
- A greeting costs 3 LLM calls, a movement 2, a task 5 or more (one per action, plus one per tool result).
- Only the movement flow returns movements. Whether a movement that goes ahead is announced out loud is Orchestrator's setting,
  sent with every message as `speak_movements` (a refusal or a question is always said).

The full explanation (folders, steps, how a message is run, state, extension recipes) is in
[`docs/architecture/architecture.md`](docs/architecture/architecture.md), the modules in [`engine.md`](docs/architecture/engine.md), [`session-runtime.md`](docs/architecture/session-runtime.md), [`client-connection.md`](docs/architecture/client-connection.md) and [`composition-root.md`](docs/architecture/composition-root.md), the layers in [`application.md`](docs/architecture/application.md) and [`domain.md`](docs/architecture/domain.md).

## Quick start

```powershell
# from the ai-agent folder; the venv is `windows` (Python 3.14 on Windows; 3.12+ elsewhere, see requirements.txt)
copy .env.example .env                  # fill in at least one provider key and its URL; never commit .env
& windows\Scripts\python.exe composition_root\main.py
```

Then call `GET /health` (and, with `AI_AGENT_INTERNAL_DOCS=1` in your `.env`, open `http://<host>:7998/docs`). It works from any folder (the files are opened from the project root). **It does not start when the `default` profile is unusable**: run `scripts\check_agent.py` to see why.
`AI_AGENT_RELOAD` defaults to `1` (auto-reload); set `0` for a stable run. Which model answers each step is chosen in the model sets of
`model_sets/` (an ordered list per step; see [`docs/configuration/environment-variables.md`](docs/configuration/environment-variables.md)); no environment variable chooses a model.

```powershell
& windows\Scripts\python.exe -m pytest tests          # no keys, no network, no cost
```

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/session/start` | create a session (`username`, optional `email`, optional `session_name`) and get a `session_id` |
| POST | `/session/message` | send `session_id` + `message` (+ `speak_movements`, default `true`) and get the answer |
| POST | `/session/end` | end the session |
| GET | `/health` | liveness (calls no LLM) |
| GET | `/available` | whether a provider key (or `OLLAMA_URL`) is configured (calls no LLM) |
| GET | `/docs` | Swagger UI; only with `AI_AGENT_INTERNAL_DOCS=1` (404 otherwise) |

Every request carries a `user_id` (3 to 128 characters). Responses use the envelope
`action / status / status_code / message / data / timestamp`, with `data` built from `contracts.api`.

`/session/message` answers (`AIAgentMessageResponse`):

| Field | Meaning |
|---|---|
| `success` | false when the message could not be processed (unknown session, a request the domain refuses, LLM failure) |
| `response` | what to say. **Always speakable**: an apology when `success` is false. Empty only for a movement that goes ahead with `speak_movements` off |
| `directives` | the movements to run, in order: `[{arm, degrees, direction}]`. `degrees` is signed (left 90 then left -90 returns the arm). Only the movement flow sets it |
| `awaiting_user_input` | true when `response` is a question: the next message of the session is its answer |
| `flow` | which flow answered: `identification`, `conversation`, `special`, `movement`, `expression`, `fast` (or the name of a profile with its own steps) |
| `message`, `error_code` | the technical reason of a failure and a code (below) |

**Session lifecycle.** Sessions are held **in process memory only**: they are lost when ai-agent restarts, and nothing expires
them (they live until `/session/end`). Use one session per conversation, reused across many utterances, so the history
(`AI_AGENT_HISTORY_TURNS`) means something. `error_code = SESSION_NOT_FOUND` on `/session/message` or `/session/end` means
exactly "this session no longer exists here": open a new one and, for a message, resend it once. Any other `error_code`
(`CONNECTION`, `TIMEOUT`, `AUTH`, `BAD_ANSWER`, `INVALID_REQUEST`, `UNKNOWN`...) is a real failure of that one message, not a reason to reconnect. The profile fields and their codes are in [`docs/api/api.md`](docs/api/api.md).

## Where things are

```text
engine/             what the agent is and can do: the configuration (loaded, checked, current snapshot, reload), the shared kernel (engine/domain), the one call to a model, MCP, usage, files (docs/architecture/engine.md)
session_runtime/    sessions, messages, the selector, the runner, the steps (docs/architecture/session-runtime.md)
client_connection/  the HTTP routes, the envelope and the admin routes (docs/architecture/client-connection.md)
composition_root/   create_app() wires the three modules; main.py runs it (HTTP_ADDR, AI_AGENT_RELOAD) (docs/architecture/composition-root.md)
packs/              the agent as resource packs (ADR-025): default/ dynamics/ robot/, each with pack.json, profiles/ flows/ step_defs/ model_sets/ mcps/ (one JSON file each), prompts/, schema/response/ and config/state_fields.json; a profile is `<pack>-<profile>`
resources/          only config/: the prices, the budget and the measured runs, global to every pack
scripts/            check_agent.py (assembles everything; `--explain <profile>`), check_docs.py, check_layout.py, describe_class_usage.py, describe_layers.py, model_tables.py, run_profile.py (the fixed messages on a profile; asks first; `--mock`), split_schemas.py
docs/               documentation (index: docs/README.md)
web_ui/             an optional developer page (Next.js): a Dashboard of what the service is configured with and has running, and a Testing menu that follows every message step by step (web_ui/README.md). Local use only, not served by the service, never deployed
Dockerfile k8s/ .github/ .env.github   delivery: the image, the Kubernetes manifests, the GitHub Actions workflows and the names of the repository Variables and Secrets (docs/deployment/deployment.md)
tests/              pytest (all mock-based); tests/manual holds the fixed messages of run_profile.py
old/                the code and tests of before epic T-10, read-only, until T-10.19
```

## Documentation

| Read | For |
|---|---|
| [`docs/api/api.md`](docs/api/api.md) | the routes, the answer, sessions |
| [`docs/architecture/architecture.md`](docs/architecture/architecture.md) | how everything works and how to extend it |
| [`docs/requirements/requirements.md`](docs/requirements/requirements.md) | what it must do, its state and the known gaps |
| [`docs/security/security.md`](docs/security/security.md), [`docs/deployment/deployment.md`](docs/deployment/deployment.md), [`docs/operations/monitoring.md`](docs/operations/monitoring.md) | secrets and exposure, how it runs, probes and Langfuse |
| [`docs/decisions/`](docs/decisions/) | the ADRs |
| [`docs/rules/schemas-and-prompts.md`](docs/rules/schemas-and-prompts.md) | the prompts, the schema trees and how to change an answer |
| [`docs/configuration/environment-variables.md`](docs/configuration/environment-variables.md) | every setting, models per step, MCP servers, retries, Langfuse |
| [`docs/operations/debugging-the-flow.md`](docs/operations/debugging-the-flow.md) | following a message step by step |
| [`docs/README.md`](docs/README.md) | the index of `docs/`, including the generated and the historical files |
| `CLAUDE.md` | the rules for working in this folder |

## Tests

All run without keys, network or cost (about 3,800 tests; the whole suite takes about 6 minutes, the scripts' tests the most).

| Folder | Covers |
|---|---|
| `tests/engine/`, `tests/session_runtime/`, `tests/client_connection/` | one tree for each module, the same folders as the module (`domain/`, `application/`, `infrastructure/`): the objects and their rules, the services, the mappers, the adapters (the files and settings, the AI SDK adapter with no network, Langfuse, the MCP adapter against local SSE and Streamable HTTP servers, the HTTP routes) and the doors between the modules |
| `tests/support/` | what the tests share: the fakes of the ports (`fakes/`), the builders of the application over fakes with the real configuration (`flow.py`, `profile.py`, `session.py`, `steps.py`...) |
| `tests/session_runtime/golden/` | every LLM call of 21 scenarios against `flow_golden.json`, and how it differs from the old one |
| `tests/architecture/` | the plan and the rule of the three modules (`test_layout_plan.py`, `test_module_rules.py`) and the guards of the layers: `application_guard/` (layers, shape, ports, purity, logging) and `domain_guard/` (layers, shape, schema, purity and the data contracts of `domain/`) |
| `tests/composition_root/` | the wiring with a fake for every port, the start rule, tracing, importing `main` |
| `tests/scripts/` | the scripts, the generated documents and the paths the documents name |
| `tests/architecture/test_clean_architecture.py` | `composition_root -> infrastructure -> application -> domain`, and `infrastructure` never imports `domain` |

`tests/e2e/` holds a test of a running service over HTTP only (`e2e_settings.json` lists the steps; skipped when the service is not up, so the suite stays offline). `tests/manual/` holds the fixed messages of `scripts/run_profile.py`; pytest does not collect it. The cross-service tests (a real ai-agent process, Orchestrator's real composition root) are in `contracts/tests/e2e/` at the workspace root.

## Known problems and decisions

Open:

1. **One real run since the four-flow redesign (2026-10-28), not on the active profile.** Three messages (a greeting, a request for three tips, a movement) went through the whole agent on `gemini-3-flash-preview` and were answered correctly; the active profile could not finish because Google answered 503 "high demand" for `gemini-3.1-flash-lite` that day (T-02.10). The profile `claude_haiku` (Claude, [ADR-013](docs/decisions/ADR-013-claude-through-sanitized-structured-outputs.md)) also ran once, on 2026-10-28 (three messages, 10 calls, no error; the greeting was answered with a description) and again with `claude-sonnet-5-5` on the planner, the draft writer and the editor (profile `claude_mixed`: 13 calls, no error, all three replies right, the first plan run on Claude). Before that the only real run was `gemini-2.5-flash` (a model Google no longer gives to new keys) on 2026-09-21, before the flows
   existed. The configured profile (`proven`, active since 2026-10-28: every step on `gemini-3.1-flash-lite`, Google free tier) was never run on a whole message. The code defaults are `gemini-3.1-flash-lite` for the small steps and `gemini-3.6-flash` for the rest ([ADR-012](docs/decisions/ADR-012-gemini-free-tier-default-no-github-models.md)), which the free tier cuts off after about 7 calls a minute; GitHub Models is retired and gone from the service.
   Repeat the run on the active profile when Google serves it (`scripts/run_profile.py`; free tier, small cost on a billed key).
2. **The routing is only as good as triage's `domain`.** Everything depends on triage separating `communication` from a task ("make a
   table of my family" must be `writing`, not `communication`) and recognising a movement. The prompt explains each value, but only a
   real model can prove it. A wrong domain sends the message to the wrong flow, and a message that mixes a reply and a movement
   goes to one flow only. The movement flow answers a non-movement message with the planner's honest line, never silence.
3. **stdio MCP servers** (`fetch`, `filesystem`) are not supported, but the project manager is still told they exist, so it may plan
   actions that cannot run. the servers `aws_microservice`, `fetch` and `filesystem` are in no pack (ADR-025, T-15.7); the Dynamics tools are `packs/dynamics/mcps/dynamics_microservice.json` (Streamable HTTP, the URL in `DYNAMICS_MCP_URL`).
4. **Langfuse receives the user's text and the prompts** (not only metadata) when its keys are set. Use a project you trust.
5. (Closed by T-10: `MessageService` is made once; what belongs to one message is its metrics and the runner of its flow.)
6. `constraints`, `mcp_routing` and `missing_information` are in the schemas and the domain but no phase writes them; `next_step.retry_action_id`
   is read but nothing acts on it.
7. The movement flow was exercised only with scripted LLMs and fake hardware (never a real LLM or a real stepper).
8. **The Dynamics tools** (read-only Business Central data: orders of a customer, the state of an order, a customer card; [ADR-011](docs/decisions/ADR-011-mcp-streamable-http.md)) were run only with scripted LLMs and a local fake of the Go service. No real model has picked a tool, followed a `running` answer up or worded an error; that is the first real run (T-01.9), done by the maintainer.
9. **Known limits of those tools:** no authentication in either service (the Go endpoint is open, reached by a public IP and port over plain HTTP), no masking of customer data sent to the model provider and, on purpose in the prototype, to Langfuse, and no row limit in ai-agent. Details: [security](docs/security/security.md).

Decisions worth knowing: the client chooses the profile on every request and chains them (ADR-015; Orchestrator still makes one call per utterance and so gets `default`; before the redesign the service routed inside one call, ADR-003 and ADR-004); the fast-path heuristic and
`robot_context` were removed; the answer schemas are one file per node, generated from `full.schema.json`;
`value_objects` and `entities` are grouped by what uses them. History of how it got here: `docs/proposals/PR-001-layered-refactor.md`,
`docs/proposals/PR-002-flows-split.md` and `docs/proposals/PR-003-orchestrator-review/` (all marked historical).
