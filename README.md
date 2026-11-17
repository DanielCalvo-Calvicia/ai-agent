# ai-agent

> **2026-11-16: fresh start.** `application/`, `composition_root/`, `domain/` and `infrastructure/` are now in `old/` (staged with `git mv`, not committed) and the new `domain/` is written from scratch in epic T-09 ([ADR-020](docs/decisions/ADR-020-domain-base-objects.md); layout in [domain-layout.md](docs/tasks/T-09_domain-base-objects/domain-layout.md)). **Nothing runs until `application/`, `infrastructure/` and `composition_root/` are written again:** the commands, paths and layout below describe the code in `old/` (read them with that prefix); `old/` is read, never edited, run or imported.

The "mind" of OBLIVION. It receives what the user said (text), **decides**, and returns what to say, which arm movements to
run and whether it is waiting for an answer. It **never controls hardware**: `brain_microservice` calls it once per utterance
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
  (`application/runtime/profile/runner.py`); the client asks `identification` and then the profile that answers (T-05.7).
- A flow that asks the user a question is **resumed by the next message** (the answer), without identifying it again.
- A greeting costs 3 LLM calls, a movement 2, a task 5 or more (one per action, plus one per tool result).
- Only the movement flow returns movements. Whether a movement that goes ahead is announced out loud is Brain's setting,
  sent with every message as `speak_movements` (a refusal or a question is always said).

The full explanation (folders, phases, runtime, state, domain, extension recipes) is in
[`docs/architecture/architecture.md`](docs/architecture/architecture.md).

## Quick start

```powershell
# from the ai-agent folder; the venv is `windows` (Python 3.14 on Windows; 3.12+ elsewhere, see requirements.txt)
copy .env.example .env                  # fill in at least one provider key and its URL; never commit .env
& windows\Scripts\python.exe composition_root\main.py
```

Then open `http://<host>:7998/docs` or call `GET /health`. It works from any folder (it changes to the project root).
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
| GET | `/docs` | Swagger UI |

Every request carries a `user_id` (3 to 128 characters). Responses use the envelope
`action / status / status_code / message / data / timestamp`, with `data` built from `contracts.api`.

`/session/message` answers (`AIAgentMessageResponse`):

| Field | Meaning |
|---|---|
| `success` | false when the message could not be processed (unknown session, LLM failure) |
| `response` | what to say. **Always speakable**: an apology when `success` is false. Empty only for a movement that goes ahead with `speak_movements` off |
| `directives` | the movements to run, in order: `[{arm, degrees, direction}]`. `degrees` is signed (left 90 then left -90 returns the arm). Only the movement flow sets it |
| `awaiting_user_input` | true when `response` is a question: the next message of the session is its answer |
| `flow` | which flow answered: `identification` (only when triage itself asks), `conversation`, `special` or `movement` |
| `message`, `error_code` | the technical reason of a failure and a code (below) |

**Session lifecycle.** Sessions are held **in process memory only**: they are lost when ai-agent restarts, and nothing expires
them (they live until `/session/end`). Use one session per conversation, reused across many utterances, so the history
(`AI_AGENT_HISTORY_TURNS`) means something. `error_code = SESSION_NOT_FOUND` on `/session/message` or `/session/end` means
exactly "this session no longer exists here": open a new one and, for a message, resend it once. Any other `error_code`
(`CONNECTION`, `TIMEOUT`, `AUTH`, `UNKNOWN`...) is a real failure of that one message, not a reason to reconnect.

## Where things are

```text
composition_root/   app wiring (main.py)
application/        ports, DTOs, services, runtime/ (profile, flow, step, state), assembly/ (start-up), support/, system prompts
domain/             base_objects/<object>/ (14 objects in 8 layers) and operations/<purpose>/: data and pure rules, see docs/architecture/domain.md (the old one is in old/domain/)
infrastructure/     FastAPI inbound adapter, LLM adapter (ai_sdk), MCP client, Langfuse reporter
profiles/ flows/ step_defs/ model_sets/   data folders of PR-005 (each has a README); `flows/` holds the six flows as JSON (T-05.12), `step_defs/` holds the declaration of every step (T-05.16)
prompts/            one prompt per phase (<id>_<name>.txt), the generic rules and capabilities.txt
schema/response/    JSON Schemas of the answers: general/ (text flows) and motion/ (movement flow)
config/             models per step, prices, budget
mcps/               MCP server configs (has a README: fields, limits, how a profile reaches a server)
scripts/            split_schemas.py (builds the schema tree), check_agent.py (assembles everything; `--explain <profile>`), model_tables.py (the model tables and `docs/models/profiles.md`), run_profile.py (the fixed messages on a profile, `tests/manual/README.md`; asks first)
docs/               documentation (index: docs/README.md)
Dockerfile k8s/ .github/ .env.github   delivery: the image, the Kubernetes manifests, the GitHub Actions workflows and the names of the repository Variables and Secrets (docs/deployment/deployment.md)
tests/              pytest (all mock-based); tests/manual has scripts that call real services and cost money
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
| [`docs/operations/debugging-the-flow.md`](docs/operations/debugging-the-flow.md) | tracing and debugging a message step by step |
| [`docs/README.md`](docs/README.md) | the index of `docs/`, including the generated and the historical files |
| `CLAUDE.md` | the rules for working in this folder |

## Tests

All run without keys, network or cost (about 1,380 tests, 3 to 7 minutes).

| File | Covers |
|---|---|
| `test_router.py`, `test_flows.py`, `test_motion_flow.py` | the client's chain (the old routing, tests/brain_chain.py), the flows, the routes, the movement flow and its validator |
| `test_resume.py` | pausing to ask the user and resuming (answers, confirmations, stop) |
| `test_flow_golden.py` | every LLM call of the pipeline (model, prompts, messages, schema, sampling, tools) against `tests/golden/flow_golden.json`: the client's chain (14 scenarios) and one block per profile |
| `test_profiles_mock.py`, `test_plug_and_play.py` | `default` and `dynamics` (tools, models, token) and "a profile is one file" |
| `test_flow_objects.py` (with `flow_trace.py`) | the real steps traced to files; which step writes which field |
| `test_parallel_actions.py`, `test_failures.py` | the action executor and the apologies for each kind of failure |
| `test_schema_tree.py`, `test_phase_structure.py`, `test_orchestration_layout.py` | the structure: schema tree, one phase per file, one-way dependencies |
| `test_assemble.py`, `test_config_source.py`, `test_step_declarations.py` | `assemble()` (one test for each problem it names), the configuration read through its port, the step declarations (`step_defs/`) |
| `test_profiles.py`, `test_profile_api.py`, `test_profile_tools.py`, `test_tool_scoping.py`, `test_prompt_overrides.py`, `test_metrics_and_hash.py`, `test_history.py` | the nine profiles and the request fields (`profile`, `token`, `inputs`, `return`, `pause_id`), `check_agent.py --explain` and the profile tables, tools per step, prompt overrides, the LLM-call metrics and the profile hash, the session history |
| `test_fallback.py`, `test_anthropic_schema.py`, `test_strip_markup.py`, `test_expression.py` | fallback models after a lack of capacity, the schema Claude receives, stray model markup, the gesture of the `gesture` profile |
| `test_model_config.py`, `test_budget_table.py`, `test_cost_estimate.py`, `test_usage_report.py` | model choice, cost tables, Langfuse reporting |
| `test_agent_behavior.py`, `test_units.py`, `test_session_fastapi.py`, `test_tracing.py`, `test_mcp_*` | settings, providers, tools, the mapper, the HTTP layer, tracing, a real local MCP server, and `test_mcp_dynamics_flow.py`: the Dynamics scenarios with a fake of the Go service |

`tests/manual/` scripts call real LLMs and MCP servers; pytest does not collect them. They were not re-run after the redesign.
The cross-service tests (a real ai-agent process, Brain's real composition root) are in `contracts/tests/e2e/` at the workspace root.

## Known problems and decisions

Open:

1. **One real run since the four-flow redesign (2026-10-28), not on the active profile.** Three messages (a greeting, a request for three tips, a movement) went through the whole agent on `gemini-3-flash-preview` and were answered correctly; the active profile could not finish because Google answered 503 "high demand" for `gemini-3.1-flash-lite` that day (T-02.10). The profile `claude_haiku` (Claude, [ADR-013](docs/decisions/ADR-013-claude-through-sanitized-structured-outputs.md)) also ran once, on 2026-10-28 (three messages, 10 calls, no error; the greeting was answered with a description) and again with `claude-sonnet-5-5` on the planner, the draft writer and the editor (profile `claude_mixed`: 13 calls, no error, all three replies right, the first plan run on Claude). Before that the only real run was `gemini-2.5-flash` (a model Google no longer gives to new keys) on 2026-09-21, before the flows
   existed. The configured profile (`proven`, active since 2026-10-28: every step on `gemini-3.1-flash-lite`, Google free tier) was never run on a whole message. The code defaults are `gemini-3.1-flash-lite` for the small steps and `gemini-3.6-flash` for the rest ([ADR-012](docs/decisions/ADR-012-gemini-free-tier-default-no-github-models.md)), which the free tier cuts off after about 7 calls a minute; GitHub Models is retired and gone from the service.
   Repeat the run on the active profile when Google serves it (`tests/manual/chat_session.py`; free tier, small cost on a billed key).
2. **The routing is only as good as triage's `domain`.** Everything depends on triage separating `communication` from a task ("make a
   table of my family" must be `writing`, not `communication`) and recognising a movement. The prompt explains each value, but only a
   real model can prove it. A wrong domain sends the message to the wrong flow, and a message that mixes a reply and a movement
   goes to one flow only. The movement flow answers a non-movement message with the planner's honest line, never silence.
3. **stdio MCP servers** (`fetch`, `filesystem`) are not supported, but the project manager is still told they exist, so it may plan
   actions that cannot run. `mcps/aws_microservice.json` (SSE, hardcoded to `http://localhost:8080/mcp/sse`) is used by nothing; the Dynamics tools are `mcps/dynamics_microservice.json` (Streamable HTTP, the URL in `DYNAMICS_MCP_URL`).
4. **Langfuse receives the user's text and the prompts** (not only metadata) when its keys are set. Use a project you trust.
5. `SessionService` builds a `MessageFlowService` (a `ProfileRunner` and the pipeline of one profile) per message. It is cheap, but it is not "once".
6. `constraints`, `mcp_routing` and `missing_information` are in the schemas and the domain but no phase writes them; `next_step.retry_action_id`
   is read but nothing acts on it.
7. The movement flow was exercised only with scripted LLMs and fake hardware (never a real LLM or a real stepper).
8. **The Dynamics tools** (read-only Business Central data: orders of a customer, the state of an order, a customer card; [ADR-011](docs/decisions/ADR-011-mcp-streamable-http.md)) were run only with scripted LLMs and a local fake of the Go service. No real model has picked a tool, followed a `running` answer up or worded an error; that is the first real run (T-01.9), done by the maintainer.
9. **Known limits of those tools:** no authentication in either service (the Go endpoint is open, reached by a public IP and port over plain HTTP), no masking of customer data sent to the model provider and, on purpose in the prototype, to Langfuse, and no row limit in ai-agent. Details: [security](docs/security/security.md).

Decisions worth knowing: the client chooses the profile on every request and chains them (ADR-015; Brain still makes one call per utterance and so gets `default`; before the redesign the service routed inside one call, ADR-003 and ADR-004); the fast-path heuristic and
`robot_context` were removed; the answer schemas are one file per node, generated from `full.schema.json`;
`value_objects` and `entities` are grouped by what uses them. History of how it got here: `docs/proposals/PR-001-layered-refactor.md`,
`docs/proposals/PR-002-flows-split.md` and `docs/proposals/PR-003-orchestrator-review/` (all marked historical).
