# ai-agent: the whole documentation in one file

Combined on 2026-11-30 from the project's own documents so that a reader with no access to the repository can know the project well. 46 files, in the order of the table of contents. Each file starts with a `# FILE:` line and ends with an END marker; headings inside a file belong to that file, and paths inside the text are relative to the project root (`ai-agent/`).

## What the project is (one paragraph)

`ai-agent` is a Python/FastAPI service (port 7998) that is the "mind" of the robot robot: it receives what the user said and decides what to do, returning a structured answer. It never controls hardware; a client (Orchestrator) acts on the answer. It runs configurable profiles/flows/steps (JSON) over LLM providers (Google, Anthropic), can read Business Central data through MCP, and since epic T-12 is organised in three modules (`engine`, `session_runtime`, `client_connection`) plus a composition root.

## Reading notes (important for a reviewer)

- Some documents describe the PRESENT (README, CLAUDE.md, architecture, api, configuration, rules, requirements, security, operations, deployment); ADRs and the task board are HISTORY with dated notes: when a history text and a present text disagree, the present text wins. The long "Earlier state" paragraph of `CLAUDE.md` is explicitly history.
- Left out on purpose because of size: the 2,000-line generated snapshot `docs/architecture/full-tree.md` (a 2026-11-23 snapshot of the layout before T-12), the 160 per-task files in `docs/tasks/`, `docs/tasks/ORDER.md`, `docs/proposals/`, `docs/setup/` (questionnaires), the generated cost and budget tables of `docs/models/` and `docs/reference/full-examples/`.
- Facts stated in the text that are NOT verified against a real run: the delivery to K3s (`Dockerfile`, `k8s/`, workflows) was written and never run; a job followed to its result has never occurred against the real Dynamics service.
- Suggested review questions: Is the architecture coherent and over- or under-engineered for a prototype? Are the documents consistent with each other? What risks (security, cost, reliability, testing) are not addressed? What is unclear to a newcomer?

## Table of contents

- **Entry points**
  - `README.md`
  - `CLAUDE.md`
  - `docs/README.md`
- **Architecture**
  - `docs/architecture/application.md`
  - `docs/architecture/architecture.md`
  - `docs/architecture/client-connection.md`
  - `docs/architecture/composition-root.md`
  - `docs/architecture/domain.md`
  - `docs/architecture/engine.md`
  - `docs/architecture/session-runtime.md`
- **API**
  - `docs/api/api.md`
  - `docs/api/web-chat-integration.md`
- **Configuration**
  - `docs/configuration/environment-variables.md`
- **Rules (schemas and prompts)**
  - `docs/rules/schemas-and-prompts.md`
- **Requirements**
  - `docs/requirements/requirements.md`
- **Security**
  - `docs/security/security.md`
- **Operations**
  - `docs/operations/debugging-the-flow.md`
  - `docs/operations/monitoring.md`
- **Deployment**
  - `docs/deployment/deployment.md`
- **Profiles and models (generated)**
  - `docs/models/profiles.md`
- **Reference notes**
  - `docs/reference/github-models.md`
  - `docs/reference/model-catalog-notes.md`
  - `docs/reference/model-recommended-per-phase.md`
- **Decisions (ADRs)**
  - `docs/decisions/ADR-001-adopt-documentation-standard.md`
  - `docs/decisions/ADR-002-agent-decides-orchestrator-acts.md`
  - `docs/decisions/ADR-003-one-call-per-utterance.md`
  - `docs/decisions/ADR-004-four-flows-behind-one-router.md`
  - `docs/decisions/ADR-005-schema-tree-generated-from-full-schema.md`
  - `docs/decisions/ADR-006-domain-grouped-by-use.md`
  - `docs/decisions/ADR-007-expression-flow-gestures.md`
  - `docs/decisions/ADR-008-motion-validator-is-plain-code.md`
  - `docs/decisions/ADR-009-sessions-in-process-memory.md`
  - `docs/decisions/ADR-010-llm-adapter-behind-a-port.md`
  - `docs/decisions/ADR-011-mcp-streamable-http.md`
  - `docs/decisions/ADR-012-gemini-free-tier-default-no-github-models.md`
  - `docs/decisions/ADR-013-claude-through-sanitized-structured-outputs.md`
  - `docs/decisions/ADR-014-fallback-models-after-a-lack-of-capacity.md`
  - `docs/decisions/ADR-015-profiles-flows-steps.md`
  - `docs/decisions/ADR-016-runtime-folder-layout.md`
  - `docs/decisions/ADR-017-ci-cd-github-actions-and-kubernetes.md`
  - `docs/decisions/ADR-018-mcp-job-follow-up-per-server.md`
  - `docs/decisions/ADR-019-fast-tool-path.md`
  - `docs/decisions/ADR-020-domain-base-objects.md`
  - `docs/decisions/ADR-021-application-layer.md`
  - `docs/decisions/ADR-022-three-modules.md`
- **Task board**
  - `docs/tasks/README.md`



<!-- ===== BEGIN FILE: README.md ===== -->

# FILE: `README.md`

(Section: Entry points)

---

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

Then open `http://<host>:7998/docs` or call `GET /health`. It works from any folder (the files are opened from the project root). **It does not start when the `default` profile is unusable**: run `scripts\check_agent.py` to see why.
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
resources/          the configuration, one JSON file each: profiles/ flows/ step_defs/ model_sets/ mcps/ (every folder has a README); prompts/ (one per step, the generic rules and capabilities.txt); schema/response/ (JSON Schemas of the answers); config/ (prices, budget, the catalog of state fields)
scripts/            check_agent.py (assembles everything; `--explain <profile>`), check_docs.py, check_layout.py, describe_class_usage.py, describe_layers.py, model_tables.py, run_profile.py (the fixed messages on a profile; asks first; `--mock`), split_schemas.py
docs/               documentation (index: docs/README.md)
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
   actions that cannot run. `mcps/aws_microservice.json` (SSE, hardcoded to `http://localhost:8080/mcp/sse`) is used by nothing; the Dynamics tools are `mcps/dynamics_microservice.json` (Streamable HTTP, the URL in `DYNAMICS_MCP_URL`).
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

<!-- ===== END FILE: README.md ===== -->



<!-- ===== BEGIN FILE: CLAUDE.md ===== -->

# FILE: `CLAUDE.md`

(Section: Entry points)

---

# CLAUDE.md: ai-agent

> **2026-11-26: the code is three modules (epic T-12, [ADR-022](docs/decisions/ADR-022-three-modules.md)).** `engine/` (the configuration and what the agent can do), `session_runtime/` (sessions, the selector, the runner) and `client_connection/` (HTTP), each with its own `domain/`, `application/` and `infrastructure/`, plus `composition_root/` and `resources/` at the root; the documents are [engine.md](docs/architecture/engine.md), [session-runtime.md](docs/architecture/session-runtime.md), [client-connection.md](docs/architecture/client-connection.md) and [composition-root.md](docs/architecture/composition-root.md). The configuration can change while the service runs (a snapshot per message, a run keeps its own); it is **tested with scripted models only, 3,811 tests; the golden file did not change**; a real run of this layout has not been made (T-12.24 asks first). The paragraph below is the state of 2026-11-19 and the folder names it uses were moved by T-12.

> **2026-11-19: the service runs on the new layers.** The new `domain/` (epic T-09, [ADR-020](docs/decisions/ADR-020-domain-base-objects.md), [docs/architecture/domain.md](docs/architecture/domain.md)) and the new `application/`, `infrastructure/` and `composition_root/` (epic T-10, [ADR-021](docs/decisions/ADR-021-application-layer.md), [docs/architecture/application.md](docs/architecture/application.md), plan and differences in [application-layout.md](docs/tasks/T-10_application-layer/application-layout.md)) were written from scratch; `tests/` (about 3,800, scripted models only) is the suite that runs. **`old/`** holds the code and tests of before (staged with `git mv`, not committed): it is read, never edited, run or imported, and T-10.19 deletes it last. **First real run (T-10.18, 2026-11-20): nine profiles on real models, 75 messages, about $1.28, with the real Dynamics service (orders of the test customer answered with real data); 2 messages failed (the fast profiles on a shipments question, because the service behind `DYNAMICS_MCP_URL` does not offer the SEUR shipment tools today); a job followed to its result has still not occurred against the real service;** `python scripts/check_docs.py` checks that every path the documents name exists.

Port **7998** (`HTTP_ADDR`, default `:7998`). Python/FastAPI. The "mind" of the robot: it receives what the user said and **decides what to do**.
Status: prototype. Read `README.md` first, then `docs/architecture/architecture.md` (how it works), `docs/rules/schemas-and-prompts.md`,
`docs/configuration/environment-variables.md` and `../CLAUDE.md` (workspace rules). Each doc says which parts are generated or historical (`docs/README.md`).

**Earlier state (2026-10-30 to 2026-11-12, written about the old layout; the epics T-01 to T-08 are history, their notes say what was built then):** the four-flow redesign and the expression flow are merged into `feature` (PR #3, `e41b8b8`). Working branch
`feature_dynamics_mcp`: epic T-01, the read-only Business Central tools of `dynamics_microservice` through MCP (T-01.2 to T-01.8 and T-01.10 to T-01.12
done on 2026-10-28; T-01.9, the first real run, ran on 2026-10-29 with the real service (findings in its notes); `docs/tasks/README.md`, ADR-011). Tests (2026-10-30): 996 passed, 0 failed, with the real `shared-logging` put on `PYTHONPATH` (`../shared-logging` is not installed in the `windows` venv; nothing was installed); `scripts/split_schemas.py` ignores line endings, so a CRLF checkout passes. Real LLM runs since the redesign (2026-10-28): three messages on `gemini-3-flash-preview` (T-02.10; the active profile got Google 503s that day), and two runs on Claude (T-03.6: `claude_haiku`, `claude_mixed`)
and the Go service was called for real once, on 2026-10-29 (T-01.9). Epic T-02 (model catalog refresh, ADR-012, `docs/proposals/PR-004-model-catalog-gemini-free-tier.md`): T-02.1, T-02.2 and T-02.4 to T-02.9 done on 2026-10-28; T-02.3 (ids with the real key) and T-02.10 (first real run) done on 2026-10-28 with the Anthropic models; what they left on Google (`gemini-3.8-flash` 503, paid-only ids unchecked, token numbers of `proven` not measured) is not scheduled. Epic T-03 (Claude as a provider, ADR-013, `docs/tasks/T-03_claude-provider/`): T-03.1 to T-03.5 done on 2026-10-28, T-03.6 (first real run on Claude) and T-03.7 (prices) done, the epic closed on 2026-10-30: Haiku gave one wrong greeting, then Sonnet 5.5 on planner, writer and editor (`claude_mixed`) and six more greetings on Haiku were right. Epic T-04 (fallback models after a lack of capacity, ADR-014) done on 2026-10-29. Epic T-05 (profiles, flows and steps as pluggable layers, PR-005, ADR-015) is in progress on `feature_reorganitzation`: T-05.1 to T-05.18 done on 2026-11-02, 2026-11-03 and 2026-11-04: epic T-05 is closed (T-05.11, the first real run of `special` on `claude_mixed` with the real Dynamics service, passed on 2026-11-03: 8 calls, 41,513 tokens; 1371 tests pass). Epic T-06 (redesign, `docs/tasks/T-06_redesign/`) is in progress (2026-11-05): T-06.1 done (the seven profiles stay as T-05 built them; no new step, the tool caller is `mcp_operator`), T-06.3 closed with no change, T-06.2 done (14 messages with tickable points in `tests/manual/profile_messages.json`, `run_profile.py --label before|after`, a `Classified as` line for `identification`, `tests/manual/README.md`), and T-06.4 (one prompt per change, each run before and after on the real models, notes and findings in the task file) has seven changes made: the answer checker asks in the user's language, the draft writer's and the project manager's tool rules are appends of `special` and `dynamics`, the triage says each rule once, a request the robot cannot do is `communication`, the generic rules say each thing once, and the editor reads `user_message` to keep the user's language. No flow or model has changed. Folder layout (2026-11-09, T-06.8, ADR-016): `application/engine/` and `session_runtime/application/runtime/steps/` became `runtime/` (profile, flow, step, state), `assembly/` and `support/`; 1382 tests pass (2026-11-10), golden untouched. Epic T-07 (the follow-up of an MCP job is code, chosen per server, ADR-018, `docs/tasks/T-07_mcp-job-follow-up/`, branch `feature_mcp_job_follow_up`) is in progress (2026-11-11): T-07.1 to T-07.8, T-07.10 and T-07.11 done (the interface and `none`, the loop, `dynamics_v1` and `dynamics_pending`, the operator prompt without job rules, the tests through the flow, the documents, the three SEUR shipment tools); **one real run on 2026-11-11 (T-07.9): orders and shipments right, no job occurred, so the follow-up was not exercised against the real service; the `.env` Dynamics URL is an older service** a shipment tool that becomes a job is called again, not read (`job_recall_tools`); open: a call of chained slow steps can take 50 s against a 30 s per-call limit; 1502 tests pass, golden changed on purpose twice. Epic T-08 (the fast tool path, ADR-019, `docs/tasks/T-08_fast-tool-path/`, branch `feature_fast_profile`, 2026-11-11): T-08.1 to T-08.8, T-08.10 and T-08.11 done (`duration_ms`, the direct tool call in code, the `readOnlyHint` check, the flow `fast`, the profiles `dynamics_fast` and `dynamics_fast_triage`, a profile's own steps); first real runs: the fast flow about 10 s, median of `dynamics_fast_triage` 11.2 s; T-08.9 (the fixed messages on the three profiles, 2026-11-11) done, the maintainer has not ticked the reports; 1615 tests pass, nothing committed. Check `git status` before editing.

## MANDATORY: every change updates the documentation

No change is finished until the documents that describe it are true again. Do it in the same piece of work.

| If you change... | Update, in the same change |
|---|---|
| A flow, a phase, a folder or a file name | [docs/architecture/architecture.md](docs/architecture/architecture.md), the layout of [README.md](README.md) |
| An environment variable, a default or a model | `.env.example`, [docs/configuration/environment-variables.md](docs/configuration/environment-variables.md), the tables of [README.md](README.md) |
| A route, a request or answer field, an `error_code` | [docs/api/api.md](docs/api/api.md), [docs/requirements/requirements.md](docs/requirements/requirements.md) |
| A prompt, a schema or a `domain/` object | [docs/rules/schemas-and-prompts.md](docs/rules/schemas-and-prompts.md) and the golden file (on purpose) |
| Logging, tracing, Langfuse, failures | [docs/operations/monitoring.md](docs/operations/monitoring.md) |
| Secrets, exposure, data sent to providers | [docs/security/security.md](docs/security/security.md) |
| How it runs | [docs/deployment/deployment.md](docs/deployment/deployment.md) |
| A requirement or a known gap | [docs/requirements/requirements.md](docs/requirements/requirements.md) |
| The state of a task, a new task, a dependency | the task file, the board in [docs/tasks/README.md](docs/tasks/README.md) section 5 and [docs/tasks/ORDER.md](docs/tasks/ORDER.md) |
| A decision | a new ADR in [docs/decisions/](docs/decisions/) (or a dated note on the one it changes) |

Use dated notes in history (ADRs, proposals); correct the text in documents that describe the present. Mark what is planned as planned. Never describe as working something that is not. The generated files in `docs/models/` are not edited by hand.

## Role

- Only decides and returns a structured answer. It **never controls hardware** and never calls stepper, TTS or speaker; **Orchestrator** acts on
  its answer (speaks it, moves the arms). Orchestrator makes **one call per utterance today** (`../orchestrator_microservice/CLAUDE.md`): it sends no profile, so it gets `default`; the client is meant to chain profiles (ADR-015, Orchestrator's change is the maintainer's, later).
- **Profiles, flows and steps** (PR-005, ADR-015; built in epic T-05, T-05.1 to T-05.18): a request runs **ONE profile**, and a profile
  is one flow (`profiles/<name>.json`): `identification` (the triage alone), `chat` (`conversation` flow: draft writer, editor), `special` and
  `dynamics` (triage, project manager, safety gate, action executor, draft writer, editor; `dynamics` with only the Dynamics tools), `default`
  (the `special` flow with no tools; what a request with no profile gets), `movement` (motion planner, motion validator) and `gesture` (emotion
  reader, gesture builder). **The service no longer routes**: the client (Orchestrator) asks `identification`, reads the domain and asks the profile
  that answers, then `gesture` for the reply; asking `identification` and then `special` runs the triage twice and the service says nothing
  (PR-005 section 3.3). `session_runtime/application/runtime/profile/profile_runner.py` (`ProfileRunner`) runs one profile; `tests/session_runtime/golden/scenarios.py` runs the client's chain in the tests.
  A request with no `profile` runs `default`, so **the robot has no movement and no gesture** until Orchestrator chains the profiles
  (accepted, Q07-14); a request that names a profile (with its token) runs that one. A run that asked the user a question is resumed by the next message of the same profile (`PausedRun.flow`).
- **Gestures**: the `gesture` profile (`emotion_reader`, one cheap model call, then `gesture_builder`, plain code) turns the emotion of an exchange into random
  arm movements (`session_runtime/domain/operations/gesture/build_gesture.py`), with `pause_seconds` between them, about as long as the speech, every arm back where it started. The
  service does not add one to a reply any more (`AI_AGENT_EXPRESSION` is gone): Orchestrator asks the profile with the reply. Orchestrator starts a gesture when the robot starts to speak.

- Reads Business Central data (orders, customer card, SEUR shipments), **read-only**, from `dynamics_microservice` through MCP in the special flow (Streamable HTTP; a query that answers with a job is followed to its result **in code** by the MCP adapter, `job_protocol` of the server file: `dynamics_v1`, ADR-018;
  `mcps/dynamics_microservice.json`, its URL in `DYNAMICS_MCP_URL`, only the tools of its `allowed_tools`; `docs/api/api.md` "Tools consumed", ADR-011).
  Never an environment or a company is sent. `mcps/aws_microservice.json` (SSE) is still used by nothing.

## API

`POST /session/{start,message,end}`, `GET /health`, `GET /available`, `/docs`. Envelope `action / status / status_code / message / data / timestamp`,
`data` built from `contracts.api.microservices.ai_agent.session.*` (`client_connection/infrastructure/inbound/rest/`).

- `/message` takes `session_id`, `message`, `speak_movements` (default true, Orchestrator's setting) and, optional since T-05.9, `profile`, `token`, `inputs`, `return`, `pause_id`, `client` (read from ai-agent's own
  request model until the `contracts` repository has them; `docs/api/api.md`), and answers `response` (what to say; always speakable,
  an apology on failure), `directives` (movements in order, only the movement flow; `degrees` is signed), `awaiting_user_input` and `flow`, plus `profile`, `output`, `pause_id`, `discarded_pause` when they apply. A body with none of the new fields gets today's answer and runs `default`.
  Errors: `INVALID_PROFILE` (one generic answer for an unknown profile and a wrong token), `MISSING_INPUT`, `INVALID_INPUT`, `PROFILE_MISMATCH`, `PAUSE_NOT_FOUND`, `INVALID_REQUEST` (a field the domain refuses: no model is called); the `error_code` of a failed step is its kind (`AUTH`, `RATE_LIMIT`, `TIMEOUT`, `BAD_ANSWER`...).
  `response` is empty only for a movement that goes ahead with `speak_movements` off; a refusal or a question is always said.
- Sessions are in-process memory only (`SessionRegistry`), lost on restart. `error_code == "SESSION_NOT_FOUND"` means exactly that
  (start a new session and retry the message once); any other `error_code` is a real failure, not a reconnect signal.
- `/available` only checks that a provider key or `OLLAMA_URL` is configured; it never calls an LLM.

## Layout (details in `docs/architecture/architecture.md`, `engine.md`, `session-runtime.md`, `client-connection.md`, `composition-root.md`, `application.md` and `domain.md`)

- **Three modules plus the wiring** (ADR-022; `tests/architecture/test_module_rules.py` is strict, `scripts/check_layout.py` reports 339 files, 0 hard imports, 0 imports to rewire). Each module has `domain/`, `application/` (`ports/`, `dtos/`, `mappers/`, services) and `infrastructure/{inbound,outbound}`.
  - **`engine/`**: what the agent IS and CAN DO. `domain/` is the shared kernel (the declarations `Flow`, `Step`, `Profile`, the model request and its `GenericResponse`, the tool, the scope, the usage records); `application/` has `assembly/` (`AgentAssembler`, start-up and reload), `catalog/` (`ConfigurationSnapshot`, `ConfigurationCatalog`: lock, atomic swap, pin and unpin, at most 3 older pinned snapshots; `ConfigurationReloader`, `ConfigurationService`, `DefinitionsService`: a changed definition is checked in memory with the assembly, written to its file, reloaded and rolled back if refused) and `services/` (`model`: ONE call to ONE named model, `ModelCallFailed` carries kind and cause; `tools`, `usage`, `files`, `settings`, `clock`, `platform`); `infrastructure/outbound/` has `config/` (files, variables, `FileConfigSource`), `clock/`, `ids/`, `random/`, `llm/` (`vercel/` is the only code that imports `ai_sdk`), `mcp/` (jobs followed here in code, ADR-018) and `usage/` (Langfuse); `infrastructure/inbound/` has the six **doors** the runtime calls (`session_runtime_link/`: configuration, definitions, model call, tools, usage, platform) and `config_watch/` (`ConfigWatchHandler`, `AI_AGENT_WATCH_CONFIG=1`, every 5 s).
  - **`session_runtime/`**: what the agent DOES for a session. `application/runtime/` has the profile, flow, step, llm and tools code that runs a message (`ProfileRunner`, `FlowRunner`, the steps, `ModelCaller` with the retries and fallback models **decided here**, the tool scope as limits, `ScopedTools`, `WaitBudgetHolder`, `SchemaLoader`); `application/selector/` has `ConfigurationSelector` (`pin_current`, `select`, `runner_for`, `release`) and `MessageService` pins the current snapshot once per message (a pause keeps its own, dropped with `discarded_pause` / `PAUSE_NOT_FOUND`); its own ports (clock, ids, random, resources, settings, prices, model, tools, usage, configuration, definitions) are answered by `infrastructure/outbound/engine_link/`; `infrastructure/inbound/client_link/` is the door for the client; `ConfigurationAdminService` answers `INVALID_DEFINITION`, `DEFINITION_NOT_FOUND`, `UNKNOWN_KIND`, `RELOAD_REFUSED`.
  - **`client_connection/`**: `infrastructure/inbound/rest/` (`rest_handler.py`: `RestHandler`; `routes/`: `SessionRoutes`, `HealthRoutes`, `AdminRoutes`; `errors/map_error.py`; `helpers/`: `HttpAddress`, `is_authorized`, `openapi_responses`; `response/`: `Envelope`, the session answers) and `outbound/session_runtime_link/`. **Admin routes** (`PUT/GET/DELETE /admin/definitions/{kind}/{name}`, `GET /admin/definitions/{kind}`, `POST /admin/reload`) exist only when `AI_AGENT_ADMIN_TOKEN` is set (`Authorization: Bearer`, compared with `hmac.compare_digest`).
  - **Inbound adapters** (the layout of `dynamics_microservice/internal/infrastructure/inbound/rest`): every inbound adapter has the folders of `dynamics_microservice/internal/infrastructure/inbound/rest`: a `<name>_handler.py` at the root that declares and wires what the adapter offers, `routes/` (one file per endpoint group or door), `errors/` (a failure turned into the answer), `helpers/` and `response/`; a folder exists where it has something to hold. So: `client_connection/infrastructure/inbound/rest/`, `engine/infrastructure/inbound/session_runtime_link/` (`SessionRuntimeLinkHandler`, `routes/*_adapter.py`, `helpers/require_type.py`), `engine/infrastructure/inbound/config_watch/` (`ConfigWatchHandler`) and `session_runtime/infrastructure/inbound/client_link/` (`ClientLinkHandler`, `routes/*_adapter.py`, `helpers/require_type.py`).
  - **The rule**: `engine` imports nothing of the others; `session_runtime` reads `engine/domain` and, from `infrastructure/outbound/engine_link`, `ports/outbound`, `dtos/outbound` and `mappers/outbound` only, the engine's inbound DTOs and inbound infrastructure; `client_connection` reads only the runtime's inbound doors; inside a module `composition_root -> infrastructure -> application -> domain` and **`infrastructure/` never imports `domain/`** (an adapter uses `application/dtos` and `application/ports`). `application/` opens no file, reads no variable, has no clock, no `uuid` and no `random`: those are ports. The one call that goes up (the MCP adapter telling the running step what a tool did, `ContextToolActivity`) is an argument given by the composition root.
- `composition_root/` (the layout of `dynamics_microservice/internal/composition_root`): `main.py` at the root of the project is only the entry point (`python main.py`); the real main is `composition_root/main.py` (`app`, `run()`, `HTTP_ADDR`, `AI_AGENT_RELOAD`). `config/project_paths.py` (`ProjectPaths`), `startup/` (`StartupError`, `StartupReport`), `containers/<module>/` and `dependencies/<module>/` (plain functions, one per thing built); `create_app(root, platform, capabilities)` builds the engine's platform and capabilities, the configuration service, the doors, the runtime's session service and the HTTP app, and starts the optional watcher and the admin routes ([composition-root.md](docs/architecture/composition-root.md)). **The service does not start when `default` cannot run**; another profile with a problem is disabled and logged by file and count. A reload is refused only for the same reason.
- **Rules that hold in every layer**: no module singletons, no step registry, no import-time side effects; one class per file, final names; no log line holds a tool argument, a tool answer, a token, an `inputs` value or the user's words (`tests/architecture/application_guard/test_logging.py`).
  - **Flows, steps and profiles are JSON**: `resources/flows/*.json` (six), `step_defs/*.json` (16), `profiles/*.json` (nine); `engine/domain` builds `Flow`, `Step` and `Profile` from them as declarations that run nothing and `AgentAssembler` checks them and the data flow of every profile. Adding an LLM step is one JSON file and a prompt (`tests/session_runtime/application/runtime/profile/test_plug_and_play.py`). The fields a step may read and write are the catalog `resources/config/state_fields.json`.
  - **Tools**: a step may use the tools every level that is set allows (profile `tools`, `flows.<flow>.tools`, the flow file's `tools`, a step's `tools` in the flow file, `overrides.<step>.tools`): `ToolScopes` works it out, `ScopedTools` refuses the others before any server is called, and the planner is shown only those tools.
  - **Prompts per profile**: `overrides.<step>.prompt_append` / `prompt_replace` change a step's prompt for one profile; the generic rules stay in front, the schema is the step's. `special` and `dynamics` append `resources/prompts/profiles/tools/draft_writer.txt` and `project_manager.txt`.
  - **What a model is told** is JSON written from `to_dict()` (`session_runtime/domain/operations/prompting/model_input_text.py`), not the Python `repr` of the objects. A failed step's `error_code` is its kind; a request the domain refuses is `INVALID_REQUEST`; a model answer the domain refuses is retried on the same model and then fails as `BAD_ANSWER` (never to the fallback models); a profile's `settings` and `initial_state` are applied.
  - **Metrics**: one record per LLM call with `profile`, `flow`, `step`, `model`, `client`, tokens, `cost_usd`, duration and `profile_hash` (`MessageMetrics`); an INFO line `LLM call`; Langfuse tags and metadata.
  - In `resources/`: `profiles/`, `flows/`, `step_defs/`, `model_sets/`, `mcps/` (each with a README), `prompts/` (`prompts/profiles/tools/` shared by `special` and `dynamics`), `schema/`, `config/`. `ProjectPaths.resources_root` is the folder the file adapters read. **A definition changed through `/admin` is written to its file; under K3s the folder is inside the image, so it lasts until the pod restarts** (`docs/deployment/deployment.md`).
- `resources/prompts/<id>_<name>.txt` (flat) plus `0_generic_prompt.txt` and `capabilities.txt`; which step uses which is the `prompt.file` of its declaration.
- `resources/schema/response/general/`, `motion/` and `expression/`: **`full.schema.json` is the one file you edit**; every other file is generated by `scripts/split_schemas.py --write` (without the flag it only checks), and `tests/scripts/test_schema_tree.py` fails on drift.
- **Keep prompts, schemas and the domain objects in sync** (`docs/rules/schemas-and-prompts.md`, section 4).
- **Tests** mirror the modules (`tests/engine`, `tests/session_runtime`, `tests/client_connection`, `tests/composition_root`); the fakes and builders every test shares are in `tests/support/`; the guards are in `tests/architecture/` (`application_guard/` and `domain_guard/` still read the code through logical trees and `old-to-new.md`); the golden file is `tests/session_runtime/golden/flow_golden.json`.

## Rules

- Format comprehensions, loop structures, constructors, function calls, and sets across multiple lines for readability. Use descriptive loop-variable names such as `server`, `profile`, or `step`; do not use unclear one-letter names. Preserve existing implementation behavior and do not replace lambdas or otherwise change implementation as part of formatting-only edits.
- **Readable explicit code in every production folder** (the skill `readable-explicit-code`, T-11.4): no lambda, no nested or filtering-and-transforming comprehension, no nested ternary or one longer than 60 characters, one statement per line, no chain of three calls, no single-letter, abbreviated or generic (`data`, `value`, `result`...) names for variables and parameters, and every attribute of an object (`self.x`) declared at the top of the class with its type (`x: Type`, before the methods) and set in `__init__` (checked in all production folders). `tests/readable_code/` fails when a file breaks it in any production folder (`engine`, `session_runtime`, `client_connection`, `composition_root`, `scripts`, `tests`; `python -m tests.readable_code.readable_rules` lists the problems). **A call or collection with two or more elements is written one element per line** when an argument is itself a call, the line is over 100 characters or the elements share a line (rule `crowded call`); `python -m tests.readable_code.call_layout --write <folder or file>` applies it and checks the syntax tree is unchanged. Run it after writing code. Write new code in this style everywhere.
- **Every top-level class, and every top-level function of a `helpers/` module of `application/`, has three comment lines above it** (`# Used by:`, `# Path:`, `# Used for:`) written by `scripts/describe_class_usage.py` from the real imports and the docstring (a helper function must have a docstring); do not edit them by hand. After you add, move or stop using a class or helper function, run `describe_class_usage.py --write` (`tests/scripts/test_describe_class_usage.py` fails otherwise).
- **An object only where something is stored** (T-11.7): a class that sets no `self.x` is plain functions. In `application/` there is none left; do not add a class that only has methods. The modules that hold only functions are in a `helpers/` folder of their unit (T-11.8); a `helpers/` folder holds no class (`tests/architecture/application_guard/test_shape.py`).
- `.env` holds many provider keys. Never read the values out, print them or copy them; use variable names only.
- Uses `shared_logging` (`init_logging("ai-agent")`, `TracingMiddleware`, the bundled `shared_logging` wheel) and the bundled `contracts` wheel in `vendor/`
  (refresh with `contracts/scripts/bundle.py`; the version is in `requirements.txt`).
- Keep the LLM adapter behind `LLMOutboundPort` so providers stay swappable.
- A change to a prompt, schema, model or message format changes the golden file: read the diff first, then regenerate on purpose (`UPDATE_GOLDEN=1`).
- **No log line, metric or span may hold a tool argument or a tool answer** (name, outcome, duration, tries only). The libraries under the MCP client are kept at WARNING for that (`quiet_client_libraries()`).
- Do not hand-edit generated files: the schema tree, `docs/models/gemini_models_per_step.md`, `docs/models/models_per_step_budget.md`, `docs/models/cost_of_a_full_plan.md`, `docs/models/profiles.md` (`scripts/model_tables.py`).

## Config (details in `docs/configuration/environment-variables.md`)

- Models per step: an ordered list in a model set (`model_sets/<name>.json`) or a profile; the first answers, the next ones are the fallback after a lack of capacity (ADR-014, T-05.5). The most specific value wins: `flows.<flow>.steps.<step>`, `overrides.<step>`, `flows.<flow>`, `models`, then the code default (Google free-tier models: `gemini-3.1-flash-lite` for triage, data engineer, answer checker, clarification and emotion reader,
  `gemini-3.6-flash` for the rest (`gemini-3.8-flash` answered 503 "high demand" on 2026-10-28). The profiles choose their model set: `proven` (every step on `gemini-3.1-flash-lite` with two fallbacks, ADR-012) for `default`, `identification`, `movement` and `gesture`, `claude_haiku` for `chat`, `claude_mixed` for `special` and `dynamics`. **No environment variable chooses a model any more** (`AI_AGENT_MODEL_PHASE_<n>`, `AI_AGENT_MODELS_FILE` and `AI_AGENT_FALLBACK_MODELS` are gone, `config/step_models.json` too). Prices and budget: `config/{gemini_models,other_models,budget,measured_runs}.json`.
- **Google free tier** (the default models): Google uses free-tier content to improve its products and does not publish its rate limits (measured 2026-10-28: `gemini-3.6-flash` about 7 calls in 30 s, then 429; `gemini-3.1-flash-lite` 10 of 10 in a row; and a **daily cap of 20 requests per model**, seen on `gemini-3-flash-preview`, about 2 to 5 messages a day); with a billed key the big plan costs about 175 EUR per 1,000 messages at paid prices (budget 50 EUR). `GITHUB_PAT` and `GITHUB_URL` are gone (GitHub Models is retired).
- **Claude** (model sets `claude_haiku`, `claude_mixed`, `claude_sonnet`; `ANTHROPIC_API_KEY`): through Anthropic's OpenAI-compatible endpoint with a strict, sanitized schema per call (`engine/infrastructure/outbound/llm/shared/schemas/anthropic_schema.py`, ADR-013): an action nests at most 3 levels and the endpoint hides Claude's thinking. Run twice on 2026-10-28 (`claude_haiku`, `claude_mixed`: the second with Sonnet 5.5 on planner, writer and editor, all right).
- `AI_AGENT_RETRY_WAIT_SECONDS` (1) and the rest of the ordered list of a step: a model out of capacity is waited for, then replaced by the next one of its list (ADR-014); the Claude model sets are one-item lists on purpose.
- `AI_AGENT_PARALLEL_ACTIONS` (default 1), `AI_AGENT_MAX_ATTEMPTS` (3), `AI_AGENT_HISTORY_TURNS` (6), `AI_AGENT_RELOAD` (defaults to `1`; `0` for a stable run).
- MCP: `DYNAMICS_MCP_URL` (unset: that server is skipped), `AI_AGENT_MCP_CALL_TIMEOUT_SECONDS` (30), `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` (5, `0` = no limit),
  `AI_AGENT_CHECK_MCP_<NAME>=1` (optional check, log only). The tool calls of a message may wait 60 s in total (a constant).
- Removed: `AI_AGENT_FAST_PATH_ENABLED` (the client reads the domain of `identification` and asks the profile that answers).
- **Langfuse** (when its keys are set) receives the user's text and the prompts and answers of every call, not only metadata; it never breaks a call.

## Commands

```powershell
& windows\Scripts\python.exe main.py                          # run from the ai-agent folder (the entry point; `composition_root\main.py` is the real main and runs the same way)
& windows\Scripts\python.exe -m pytest tests                   # about 3,800 tests (6 minutes), no keys, no cost
& windows\Scripts\python.exe scripts\split_schemas.py          # check the schema tree (--write to rebuild it)
& windows\Scripts\python.exe scripts\check_agent.py            # assemble every profile, flow, step and model set; strict, files only (T-05.6)
& windows\Scripts\python.exe scripts\check_agent.py --explain special   # one profile in full: steps, models, tools, prompts, hash, cost of a full plan (T-05.17)
& windows\Scripts\python.exe scripts\model_tables.py --profiles   # docs/models/profiles.md, one table per profile (also --write, --budget, --step=<step>)
& windows\Scripts\python.exe scripts\run_profile.py special       # the fixed messages on the REAL models: asks first, costs money; --mock for no cost
& windows\Scripts\python.exe scripts\describe_layers.py --write   # writes the tree of each module into docs/architecture/engine.md, session-runtime.md and client-connection.md from the files (T-10.15, T-12.22)
& windows\Scripts\python.exe scripts\check_docs.py               # every path the documents name exists (T-10.17)
& windows\Scripts\python.exe scripts\check_layout.py            # the plan of the three-module layout (T-12): counts, files no rule covers, hard imports, imports to rewire (--write-table writes old-to-new.md)
& windows\Scripts\python.exe scripts\move_layout.py --step T-12.5   # one step of the move: a dry run; add --apply to do it (git mv + every import rewritten)
& windows\Scripts\python.exe scripts\describe_class_usage.py --write   # the three comment lines above every class: where it is used and what for (T-11.5)
```

`tests/` is all mock-based and needs no keys (`tests/conftest.py` puts the wheel of `shared_logging` in `vendor/` on the path when it is not installed). `tests/e2e/` talks HTTP to a service you started by hand and is skipped when none answers `/health`. `tests/output/` holds the reports of `run_profile.py`, not documentation. `tests/manual/` holds the fixed messages of `run_profile.py`, which on the REAL models costs money: ask first (`--mock` costs nothing). The cross-service e2e tests are in `../contracts/tests/e2e/`.

## Delivery (2026-11-10, branch `feature_deployment`, ADR-017, written and never run)

`Dockerfile`, `.dockerignore`, `k8s/`, `.github/workflows/` and `.env.github` (names only) deliver the service to K3s, adapted from `dynamics_microservice`: `docs/deployment/deployment.md`. The repository Variable `DEPLOY_ENABLED` = `false` stops every deploy. Every setting of the project is a repository Variable or Secret of the same name (there is no `APP_CONFIG` block); the URL of `dynamics_microservice` is one secret per environment (`DYNAMICS_MCP_URL_DEVELOPMENT`, `DYNAMICS_MCP_URL_PRODUCTION`, written as `DYNAMICS_MCP_URL`). The workflow computes only `PROJECTNAME`, `APP_ENV` and `HTTP_ADDR` (the name `dynamics_microservice` reads; it replaced `AI_AGENT_HOST` and `AI_AGENT_PORT`); a new setting a deployed environment must be able to take goes in `.env.example`, `.env.github`, the `env:` block of `~step-6-deploy.yml` and `docs/configuration/environment-variables.md`. `requirements.txt` installs `shared-logging` from the wheel in `vendor/` (a snapshot: refresh it after a change in `../shared-logging`).

<!-- ===== END FILE: CLAUDE.md ===== -->



<!-- ===== BEGIN FILE: docs/README.md ===== -->

# FILE: `docs/README.md`

(Section: Entry points)

---

# docs/ of ai-agent

Same layout as the other Snow Factory services ([ADR-001](decisions/ADR-001-adopt-documentation-standard.md)). Status 2026-11-26: the documents describe the code after epic T-12, which split it into three modules (`engine`, `session_runtime`, `client_connection`) plus `composition_root` ([ADR-022](decisions/ADR-022-three-modules.md), [composition-root.md](architecture/composition-root.md)). Status 2026-11-19: the documents described the code after epic T-10 (branch `feature_full_reorganitzation`): the new `domain/` (epic T-09, [ADR-020](decisions/ADR-020-domain-base-objects.md)) and the new `application/`, `infrastructure/` and `composition_root/` ([ADR-021](decisions/ADR-021-application-layer.md)); `scripts/check_docs.py` checks that every path they name exists. Under it: profiles, flows and steps as pluggable layers (epic T-05, [ADR-015](decisions/ADR-015-profiles-flows-steps.md)) and the redesign of epic T-06. Before that: the four-flow redesign and the expression flow (merged into `feature`, PR #3), the Dynamics tools (epic T-01, [ADR-011](decisions/ADR-011-mcp-streamable-http.md)) and the model catalog refresh (epic T-02, [ADR-012](decisions/ADR-012-gemini-free-tier-default-no-github-models.md)) and Claude as a provider (epic T-03, [ADR-013](decisions/ADR-013-claude-through-sanitized-structured-outputs.md)).

When you change the code, change the matching document in the same piece of work. If a document and the code disagree, the code is right: fix the document.

```text
docs/
  api/            the HTTP routes and the answer
  architecture/   how the code works
  configuration/  every environment variable, models per step, MCP servers
  decisions/      ADRs
  deployment/     how it runs
  operations/     monitoring, failures, debugging
  proposals/      plans and reviews that explain why (history)
  reference/      notes on the model catalog; full-examples/ (one JSON with every key of flows, mcps, model sets, profiles and steps; for reading only)
  requirements/   what the service must do and its state
  rules/          what must change together (prompts, schemas, domain)
  security/       secrets, exposure, data sent to third parties
  setup/          questionnaires with the questions to answer before building
  tasks/          the task plan: README (protocol, board), ORDER, one folder per epic
  models/         generated tables of models, prices and costs (do not edit by hand)
```

## Current

| File | What it is |
|---|---|
| [`api/api.md`](api/api.md) | routes, the envelope, `/session/message`, sessions, `SESSION_NOT_FOUND`, the MCP tools it consumes |
| [`api/web-chat-integration.md`](api/web-chat-integration.md) | how a web with a built-in chat uses the service: the three calls, profiles, errors, a backend example |
| [`architecture/composition-root.md`](architecture/composition-root.md) | the wiring: the folders of `composition_root/` and the order of `create_app` |
| [`architecture/engine.md`](architecture/engine.md), [`session-runtime.md`](architecture/session-runtime.md), [`client-connection.md`](architecture/client-connection.md) | the three modules (T-12): what each holds and its tree read from the real files (generated by `scripts/describe_layers.py`) |
| [`architecture/domain.md`](architecture/domain.md) | the domain layer (T-09): rules, layers, one paragraph per base object, the guard tests |
| [`architecture/full-tree.md`](architecture/full-tree.md) | every file of `domain/` and `application/` (437) with what it is, what it defines, who imports it and how many tests do (generated, not edited by hand) |
| [`architecture/architecture.md`](architecture/architecture.md) | the request path, the profiles, flows and steps, how a message is run, the state, `infrastructure/`, how to extend it (and, beside it, [`domain.md`](architecture/domain.md) and [`application.md`](architecture/application.md), their trees generated by `scripts/describe_layers.py`) |
| [`configuration/environment-variables.md`](configuration/environment-variables.md) | every variable, which model answers each step, MCP servers, retries, Langfuse |
| [`rules/schemas-and-prompts.md`](rules/schemas-and-prompts.md) | the prompts, the two schema trees (`general`, `motion`), the generator, how to change an answer |
| [`requirements/requirements.md`](requirements/requirements.md) | functional and non-functional requirements with their status and the known gaps |
| [`security/security.md`](security/security.md) | secrets, what the service can do, data that leaves it |
| [`deployment/deployment.md`](deployment/deployment.md) | run it, what it needs, state; the delivery lives outside this repository |
| [`operations/monitoring.md`](operations/monitoring.md) | probes, logging, metrics, Langfuse, failures |
| [`operations/debugging-the-flow.md`](operations/debugging-the-flow.md) | following a message step by step (`check_agent.py --explain`, `run_profile.py`, the scripted tests, where to put a breakpoint) |
| [`decisions/`](decisions/) | ADR-001 to ADR-019 (ADR-019, a fast tool path as a common module whose MCP servers and steps a profile chooses: accepted 2026-11-11, not built; ADR-018, the follow-up of an MCP job as code chosen per server: accepted and built 2026-11-11, not yet run against the real service; ADR-015, profiles, flows and steps: built in epic T-05; ADR-016, the runtime folder layout: built in T-06.8; ADR-017, delivery by GitHub Actions to Kubernetes: written on `feature_deployment`, never run) |
| [`setup/questionnaires/`](setup/questionnaires/00_README.md) | the questions to answer before building (Q01: the `dynamics_microservice` MCP tools) |
| [`tasks/README.md`](tasks/README.md), [`tasks/ORDER.md`](tasks/ORDER.md) | the task plan, the protocol, the board and the order; epic [T-01](tasks/T-01_dynamics-mcp/T-01_dynamics-mcp.md) uses the `dynamics_microservice` MCP tools (T-01.1 to T-01.9: T-01.2 to T-01.8 are built on the branch `feature_dynamics_mcp` and none is closed yet; T-01.9, the first real run, is the maintainer's) |

## `models/`: generated

They stay in `docs/models/` because the tests and the scripts of `tests/manual/` read and write them there.

| File | Written by |
|---|---|
| [`gemini_models_per_step.md`](models/gemini_models_per_step.md) | `scripts/model_tables.py --write`, from `config/gemini_models.json` |
| [`models_per_step_budget.md`](models/models_per_step_budget.md) | `scripts/model_tables.py --budget`, from `config/*.json` and the budget |
| [`profiles.md`](models/profiles.md) | `scripts/model_tables.py --profiles`, from the assembled profiles (T-05.17) |
| [`cost_of_a_full_plan.md`](models/cost_of_a_full_plan.md) | `tests/manual/estimate_cost.py --write` |

## `reference/`: notes

| File | What it is |
|---|---|
| [`github-models.md`](reference/github-models.md), [`model-catalog-notes.md`](reference/model-catalog-notes.md) | notes on the model catalog (ids and providers as the author listed them; GitHub Models is retired) |
| [`model-recommended-per-phase.md`](reference/model-recommended-per-phase.md) | an early, unmeasured recommendation table |

## `proposals/`: history, not the current design

| File | What it is |
|---|---|
| [`PR-001-layered-refactor.md`](proposals/PR-001-layered-refactor.md) | the refactor that made the code layered (2026-09) |
| [`PR-002-flows-split.md`](proposals/PR-002-flows-split.md) | the split into conversation-flow and motion-flow (2026-09-30), **replaced on 2026-10-05 by the four flows** ([ADR-004](decisions/ADR-004-four-flows-behind-one-router.md)) |
| [`PR-003-orchestrator-review/`](proposals/PR-003-orchestrator-review/) | the review of 2026-09-21 of the single-pipeline design (`report.md`, `questionnaire.md`) and the owner's answers (`decisions.md`) |
| [`PR-004-model-catalog-gemini-free-tier.md`](proposals/PR-004-model-catalog-gemini-free-tier.md) | the refresh of the model catalog and the move from GitHub Models to the Google free tier (2026-10-27), implemented in T-02 ([ADR-012](decisions/ADR-012-gemini-free-tier-default-no-github-models.md)) |

The proposals keep the old names (`conversation-flow`, `motion-flow`, `fast_path`, `robot_context`, `Pipeline` with one flow) and old paths. Read them for the reasons behind a decision, never for how the code is laid out.

<!-- ===== END FILE: docs/README.md ===== -->



<!-- ===== BEGIN FILE: docs/architecture/application.md ===== -->

# FILE: `docs/architecture/application.md`

(Section: Architecture)

---

# The application layer (`application/`)

**Written again in epic T-10 (2026-11-18 to 2026-11-19), [ADR-021](../decisions/ADR-021-application-layer.md); the plan and its differences are [application-layout.md](../tasks/T-10_application-layer/application-layout.md) and the Notes of each task `T-10.1` to `T-10.19`.** The domain it uses is [domain.md](domain.md); how a message travels through all the layers is [architecture.md](architecture.md).

`application/` has three kinds of folder (epic T-11, 2026-11-23: the old nine layers were regrouped; nothing changed in how it runs, the golden file is the same):

- **the edges that did not change**: `dtos/`, `ports/` and `mappers/`;
- **`engine/`**: the internal code of the working agent, with no outside call of its own: the assembly of the configuration, the run of a profile and of a flow, the steps, the call to a model (the request, the schemas, the system prompt), the metrics of a message, the texts said to the user and the inspection of the servers;
- **`gateways/`**: every call to the outside through a port, kept apart from the engine: the model (retries and fallback models), the tools (scope, wait budget, direct call), the files (configuration, prompts, schemas, prices), the settings, the clock and the usage report;

It decides nothing about **how** the outside world is reached: that is a port, `gateways/` is the only place of `application/` that uses one to reach it, and `infrastructure/` implements it.

## Rules

1. **Dependencies go one way**, from `session_runtime/application/runtime/session` (the front door) down to the DTOs (the layers below); `gateways/*` never imports `engine/*`; the engine may name a port only as an abstract type handed to it (a constructor argument), and `composition_root -> infrastructure -> application -> domain` outside. `application/` imports `domain/` (`domain.base_objects.*`, `session_runtime.domain.operations.*`), the standard library, `shared_logging` and, in `dtos/inbound` only, `pydantic`. It never imports `infrastructure/`, `composition_root/` or `old/`; **`infrastructure/` never imports `domain/`**: an adapter gets the domain classes it needs from `application/dtos/outbound/*.py` (the domain's own classes re-exported, not copies) and the ports.
2. **Everything outside the process is a port** (`ports/outbound/`): files (`ResourcePort`), variables (`SettingsPort`), the clock and the wait (`ClockPort`), ids (`IdsPort`), randomness (`RandomPort`), the configuration files (`ConfigSourcePort`), the model (`LLMOutboundPort`), the MCP tools (`McpToolsPort`) and the usage report (`UsageReporterPort`). `application/` imports no `os`, `time`, `uuid`, `random`, `datetime` (but the DTO of the request) or `pathlib`, opens no file, reads no variable and does not sleep: `tests/architecture/application_guard/test_purity.py` keeps it so.
3. **No module singletons and no import-time side effects**; nothing registers itself when imported. A step is built from the domain `Step` declaration and two tables of names written in Python (`session_runtime/application/runtime/steps/helpers/named_functions.py`, `session_runtime/application/runtime/steps/code/helpers/code_steps.py`).
4. **The tools of a call are passed to the model port explicitly**: `LLMOutboundPort.ask(request, tools)`, where `tools` is the `ScopedTools` of the step (`McpToolsPort`): a tool outside the scope of the step is refused and no server is called. The signals of a tool call (a failure that asking again cannot fix, the time the message may still wait) go through `ToolActivityPort`, implemented by `session_runtime/application/runtime/tools/context_tool_activity.py` (two context variables).
5. **One class per file, final names, one `Request` builder** (`session_runtime/application/runtime/llm/request_builder.py`), the input and extra functions of the step declarations are in one file (`session_runtime/application/runtime/steps/helpers/named_functions.py`, since T-11.3) and the `apply` functions and the other pure rules are in `domain/operations/flow` (since T-11.2).
6. **No log line holds a tool argument, a tool answer, a token, an `inputs` value or the user's words**: a guard test (`tests/architecture/application_guard/test_logging.py`) checks every log call (a constant message and keyword names from an allow-list).
7. **Sync code**: FastAPI runs the message in a worker thread and the MCP adapter calls `anyio.run` inside it.

## The layers

`tests/architecture/application_guard/layout_rules.py` is the table the guard tests (`test_layers.py`, `test_shape.py`, `test_ports.py`, `test_purity.py`, `test_logging.py`, `test_dtos_outbound.py` and `tests/architecture/test_clean_architecture.py`) read. A unit (`session_runtime/application/runtime/steps`, `gateways/model`...) imports only the ones listed (the layer number is the table of `layout_rules.py`; units of the same layer never import each other):

| Layer | Unit | Imports | What it holds |
|---|---|---|---|
| L0 | `dtos/` | the domain | `inbound/` the request and answer objects of the three routes (pydantic); `outbound/` the domain's classes an adapter may use |
| L1 | `ports/` | `dtos` | `inbound/` (`SessionInboundPort`, `ToolActivityPort`) and `outbound/` (the nine ports above) |
| L2 | `mappers/`, `session_runtime/application/runtime/messages/` | `dtos` | the answer of `/message` from a run's result; the texts said to the user (refusals, pauses, tool failures) and the answer for a refusal or a failure |
| L2 | `gateways/settings/`, `clock/`, `files/`, `tools/`, `usage/` | `ports`, `dtos` | the settings read through `SettingsPort`; the date text and the wait; the configuration, prompts, schemas and prices read through the ports of files; the scope of a step, the tools it sees, the wait budget and the direct call of a tool; the usage report |
| L3 | `gateways/model/` | settings, `ports`, `dtos` | ONE call to a model: the retries, the fallback models, the wait; it records nothing |
| L3 | `session_runtime/application/runtime/metrics/` | `gateways/usage`, settings, `ports`, `dtos` | the records of one message, the log line, the texts that are reported |
| L4 | `session_runtime/application/runtime/llm/` | metrics, gateways | the call of ONE step: the request, the models chosen, the schemas, the system prompt, the record of the call (`RecordingModelCaller`) |
| L5 | `session_runtime/application/runtime/steps/` | L1 to L4 | what a flow runs for a step: the LLM step, the code steps, the inputs, applies and extras of the declarations, the two prompts the runtime runs itself |
| L6 | `session_runtime/application/runtime/flow/`, `engine/application/assembly/` | L1 to L5 | running one flow (steps, retries, pauses, resumes, and what a message does to a waiting question: `resolve_waiting_question`); building the whole agent from the files at start |
| L7 | `session_runtime/application/runtime/profile/` | L1 to L6 | running one message through ONE profile, and which profile a request may run (`ProfileGate`) |
| L8 | `session_runtime/application/runtime/session/` | everything below it that it needs | the front door: the started sessions in memory, starting and ending them, and one message from the request to the answer (`SessionService`, `MessageService`, `SessionRegistry`) |

## A message, from the front door down

`SessionService` (the inbound port) starts and ends sessions and hands each message to **`MessageService`**, made once: it refuses a request the domain refuses (`INVALID_REQUEST`, no model called), finds the session, lets `ProfileGate` choose the profile (the one named with its token, or `default`) and `resolve_waiting_question` decide what the message does to a question the session is waiting for, reads the `inputs` (`InputsReader`), builds the `MessageMetrics` of the message and calls **`ProfileRunner.run`**, which builds the runner of the profile's flow (`FlowBuilder`: the models of each step, the tools of its scope, the prompt with what the profile appends or replaces) and runs it (`FlowRunner`: steps in order, `StepAttempts` for `retry`, `PauseMaker` and `Clarifier` when a step leaves the flow waiting, `ResumeHandler` and `AnswerChecker` for the next message). Each LLM step is a call of **`StepCaller`** (`RecordingModelCaller` asks the gateway `ModelCaller`, which retries one model and goes to the next ones after a lack of capacity, and records the answer in the metrics with `CallRecorder`). The result goes back as a `FlowResult`, the session remembers the exchange, and `MessageResponseMapper` makes the answer.

## What the application does that the old one did not

- A failed step reports its **kind** as `error_code` (`AUTH`, `RATE_LIMIT`, `TIMEOUT`, `BAD_ANSWER`...); the old code gave `UNKNOWN` for every failure of a step.
- `INVALID_REQUEST`: a request field the domain refuses (a blank message, username or session id, a bad email) is refused with no model call.
- A model answer the domain refuses is retried on the same model and then fails as `BAD_ANSWER`; it never goes to the fallback models (Q13-1).
- The `settings` of a profile (`history_turns`, `max_mcp_calls_per_message`) and its `initial_state` are **applied** (the old code checked them and never used them); the number of a profile wins over the variable.
- The text the models are told is JSON written from `to_dict()` (`session_runtime/domain/operations/prompting/model_input_text.py`), not the Python `repr` of the objects (Q13-4 A).
- A tool the domain refuses (a blank name, parameters that are not an object) is skipped and counted, never shown; a blank action output is no result.
- The service does not start when `default` cannot run; any other profile with a problem is disabled and logged by file and count (`composition_root/startup/startup_report.py`).

## The tree

Since epic T-12 (2026-11-26) the trees are written one per module, by `python scripts/describe_layers.py --write` (`tests/scripts/test_describe_layers.py` fails when one drifts).

The tree of the files is in the document of each module (generated from the files by `scripts/describe_layers.py`): [engine.md](engine.md), [session-runtime.md](session-runtime.md) and [client-connection.md](client-connection.md).

<!-- ===== END FILE: docs/architecture/application.md ===== -->



<!-- ===== BEGIN FILE: docs/architecture/architecture.md ===== -->

# FILE: `docs/architecture/architecture.md`

(Section: Architecture)

---

# Architecture

How ai-agent works, from the HTTP request to the LLM call and back. **Rewritten on 2026-11-19 (epic T-10)** and **brought to the three modules on 2026-11-26 (epic T-12, [ADR-022](../decisions/ADR-022-three-modules.md))**: the code is now three modules, `engine/`, `session_runtime/` and `client_connection/`, plus `composition_root/`; the sections below say which module each thing is in. When this file and the code disagree, the code is right: fix this file.

Related: [domain.md](domain.md) (the objects and their rules), [application.md](application.md) (the layers of `application/`); the files of each module are in [engine.md](engine.md), [session-runtime.md](session-runtime.md) and [client-connection.md](client-connection.md), [`schemas-and-prompts.md`](../rules/schemas-and-prompts.md) (the JSON Schemas and prompts the steps use), [`environment-variables.md`](../configuration/environment-variables.md) (every setting), [`debugging-the-flow.md`](../operations/debugging-the-flow.md).

## 1. The big picture

ai-agent is the "mind" of the robot. It receives what the user said (text), decides, and returns a structured answer: what to say, which arm movements to run, and whether it is waiting for the user. **It never controls hardware** and never calls another service except the LLM providers and MCP tool servers. Orchestrator acts on its answer.

```text
POST /session/message
   -> SessionRoutes                  client_connection/infrastructure/inbound/rest/routes/session_routes.py   (HTTP <-> DTOs, runs the flow in a worker thread, puts the correlation id in the request)
   -> SessionService                 session_runtime/application/runtime/session/session_service.py          (start and end a session; hands a message on)
   -> MessageService.handle()        session_runtime/application/runtime/session/message_service.py          (the request, the session, the profile and its token, the question that waits, the inputs, the metrics)
   -> ProfileRunner.run()            session_runtime/application/runtime/profile/profile_runner.py       (ONE profile: its flow, its models, its tools)
        the profile of the request (`default` when it names none) names one flow (a flow file) or lists its own `steps` (an anonymous flow named like the profile):
           identification -> triage                                                      chat -> draft writer, editor
           special, dynamics, default -> triage, project manager, safety gate, action executor, draft writer, editor
           movement -> motion planner, motion validator                                  gesture -> emotion reader, gesture builder
           dynamics_fast -> tool selector, tool caller, answer writer                    dynamics_fast_triage -> the triage first, then the same three
   -> FlowResult(reply, movements, paused, flow, state, gesture)
   -> message_response_of() -> MessageReceivedResponseDTO -> contracts AIAgentMessageResponse (response, directives, awaiting_user_input, flow)
```

A flow is only data (`flows/<name>.json`, the domain `Flow`); `FlowRunner` runs any flow and knows no particular one, and the flows never call each other. **The service does not move a message from one flow to the next**: the client does, by asking one profile after another (section 4.1).

## 2. The folders

The service is **three modules that work like three projects of their own**, plus the place that wires them (ADR-022). Each module has its own `domain/`, `application/` and `infrastructure/` (an `inbound/` side for what calls it and an `outbound/` side for what it calls), with its ports, DTOs and mappers.

```text
engine/                what the agent IS and CAN DO: the configuration (loaded, checked, kept as the current snapshot, changeable while the service runs), the shared kernel, the one call to one
                       model, the MCP client, the usage report, the files, the clock, the ids; engine.md
session_runtime/       what the agent DOES for a session: the sessions and messages, the selector that gives each message its profile and flow from the current snapshot, and the runner; session-runtime.md
client_connection/     how the outside reaches the service: the HTTP routes, the envelope and the admin routes; client-connection.md
composition_root/      builds the app: main.py (the entry point `python main.py` is a file at the root that only calls it), config/, startup/, containers/<module>/ and dependencies/<module>/; composition-root.md
resources/             the data the agent reads: profiles/ flows/ step_defs/ model_sets/ mcps/ (one JSON file each; each has a README), prompts/, schema/, config/
scripts/               check_agent.py, check_docs.py, check_layout.py, describe_class_usage.py, describe_layers.py, model_tables.py, run_profile.py, split_schemas.py (and tables/)
tests/                 pytest, all mock-based, in the same tree as the modules; tests/support holds the fakes and builders, tests/architecture the guards, tests/manual the fixed messages of run_profile.py
docs/                  this documentation
old/                   the code and tests of before epic T-10: a read-only reference until T-10.19 deletes it
```

**The dependency rule** (`tests/architecture/test_module_rules.py`, strict): `engine` imports nothing of the other two; `session_runtime` reads the engine's shared kernel (`engine/domain`) and, from its outbound side only, the engine's inbound doors (`engine/application/dtos/inbound/`, `engine/infrastructure/inbound/`); `client_connection` reads only the inbound doors of the runtime. Inside a module the direction is `composition_root -> infrastructure -> application -> domain`: `domain` imports only the standard library; `application` never imports `infrastructure`; **`infrastructure` never imports `domain`** (it uses `application/dtos` and `application/ports`); `composition_root` is the only place that knows every module. The one call that goes UP (the engine's MCP adapter telling the running step what happened) is an argument the composition root gives, never an import.

## 3. The application layers and the doors between the modules

The layers, the rules and the path of a message through them are in [application.md](application.md); the sections 3.1.1 to 3.1.8 are the doors one by one. In one line each: `dtos`, `ports` and `mappers` are the edges; `gateways/` holds every call to the outside through a port (the model with its retries and fallback models, the tools, the files, the settings, the clock, the usage report); `engine/` is the agent itself: `session_runtime/application/runtime/llm` builds ONE call, `session_runtime/application/runtime/steps` is what a flow runs, `session_runtime/application/runtime/flow` runs a flow, `engine/application/assembly` builds the agent at start, `session_runtime/application/runtime/profile` runs a profile, `session_runtime/application/runtime/metrics` records the message, `session_runtime/application/runtime/messages` holds the texts said to the user, and `session_runtime/application/runtime/session` is the front door: the sessions and the message (since T-11.6 there is no `service/` folder). Since T-11.3 the settings are one class (`AgentSettings`), the helpers of the action executor are in `action_executor.py`, the input and extra functions are in `named_functions.py` and the texts said to the user are in `messages.py`.

### 3.1 Assembling the agent (`engine/application/assembly/`)

`AgentAssembler.assemble()` reads the configuration once at start (profiles, flows, step declarations, model sets, MCP servers and the catalog of fields `config/state_fields.json`, through `ConfigSourcePort`), builds the domain objects, checks them and returns an `AssemblyResult`: the `AgentConfiguration` with the report of what is wrong, the hash of each profile, the prompt changes of each profile, and the MCP servers. Every problem names its file. **A file with a problem disables only what uses it**: a profile that names a bad flow is left out and the others serve (`composition_root/startup/startup_report.py` logs each file with its count of problems and each disabled profile); **the service does not start when the `default` profile is unusable** (`StartupError`); `scripts/check_agent.py` and the tests stop on the first problem. It checks the names and keys of every file, that a profile has `flow` or `steps`, that every step reads only what an input, an `initial_state` or an earlier step provides, that a flow has a `result_from`, the models of every list, the token (`token_sha256`, 64 hex characters; no message repeats it) and the tool names (`server`, `server.tool` or a bare name that only one server has); the files of `schema/response/` a step names exist and have their key; a prompt file exists.

### 3.1.1 The catalog and the reload (`engine/application/catalog/`, T-12.13)

The engine keeps ONE current `ConfigurationSnapshot` (version, `AssemblyResult`, fingerprint of the files) in a `ConfigurationCatalog` and can swap it while the service runs: `ConfigurationService.reload()` (through `ConfigurationReloader`) assembles the files again; a result where `default` cannot run is refused and the old snapshot stays, any other profile with a problem is disabled and the rest serve, and a new agent identical to the current one swaps nothing. A snapshot a run or a pause refers to (`pin`/`unpin`) is kept after a swap, at most three older ones. `ConfigWatchHandler` (`engine/infrastructure/inbound/config_watch/`) compares `ConfigSourcePort.fingerprint()` every 5 s and reloads, only with `AI_AGENT_WATCH_CONFIG=1`. **Planned, not working yet:** the runtime still serves the assembly made at start; it uses the catalog from T-12.18.

### 3.1.2 The five doors of the engine (`engine/application/ports/inbound/`, T-12.14)

The runtime will call the engine only through five doors, each one a port implemented by the service that does the work, with plain-data DTOs in `dtos/inbound/<topic>/` and an adapter in `engine/infrastructure/inbound/session_runtime_link/` that checks the call and passes it on: **configuration** (`ConfigurationService`: describe, reload), **model call** (`ModelCallService`: ONE call to ONE named model; the retries and fallbacks stay the runtime's), **tools** (`ToolsService` over the MCP port: list, call inside a scope), **usage** (`UsageReport`) and **platform** (`PlatformService`: clock, ids, random, settings, project files). `composition_root/containers/engine/session_runtime_link_container.py` builds them and `create_app` keeps them in `app.state.session_runtime_link`. **Planned, not working yet:** nothing in the runtime uses them; T-12.15 to T-12.17 move it onto them. The usage and platform doors take the shared-kernel records and primitives, not DTOs of their own.

### 3.1.3 The runtime's platform ports (`session_runtime/application/ports/outbound/`, T-12.15)

The runtime reads the time, the ids, the randomness, the project files and the settings through five ports of its own (`ClockPort`, which also says the date text of the system prompt, `IdsPort`, `RandomPort`, `ResourcePort`, `SettingsPort`). Their adapters in `session_runtime/infrastructure/outbound/engine_link/` call the engine's platform door; `composition_root/containers/session_runtime/engine_link_container.py` builds them. The settings arrive as `PlatformValuesDTO` (history turns, attempts, retry wait, speech rate, gesture seed, tool calls, parallel actions), read again on every call; `RuntimeSettings` (`runtime/settings/`) gives the runtime what `AgentSettings` gives the engine, and a number a profile sets for itself still wins. The names of the environment variables did not change. **Still on the engine's classes:** the model, the tools and the usage report (T-12.16 and T-12.17).

### 3.1.4 The runtime's model port (`session_runtime/application/ports/outbound/model_port.py`, T-12.16)

The runtime asks for ONE call to ONE named model through `ModelPort` (`ask(ModelRequestDTO, tools)`, `is_available()`); `ModelLinkAdapter` (`session_runtime/infrastructure/outbound/engine_link/`) maps the request to the engine's `ModelCallRequestDTO`, calls the engine's model door and maps the answer to `ModelAnswerDTO`. The request carries everything the model must see (model id, system prompt, message, intent, format, sampling, reasoning, tools) and arrives equal to the one the runtime built. The engine wraps a provider's error with its kind; the adapter raises the error as it came, so the rules that stay in the runtime (`retry_rules`: retry, wait, daily quota, fallback; `classify_failure` for the final failure) read what they always read. `RetryingCaller` and `FallbackCaller` read each answer into the default `Response` inside their attempt. **Still the engine's class:** the tools object that runs the tool calls of the model goes with each call until T-12.17 gives the runtime a tools port.

### 3.1.5 The runtime's tools and usage ports (`session_runtime/application/ports/outbound/`, T-12.17)

The runtime reaches the tools through `ToolsPort` (`list_tools`, `call_tool(name, arguments, scope)`) and records usage through `UsagePort`; `ToolsLinkAdapter` and `UsageLinkAdapter` (`session_runtime/infrastructure/outbound/engine_link/`) call the engine's tools and usage doors. A call carries the limits of its scope, one for each level (profile, flow, step) that sets one, so the engine still refuses a tool outside the scope and calls no server. `ToolServers`, `ScopedTools`, `ContextToolActivity`, `WaitBudgetHolder`, `TOOL_WAIT_SECONDS` and `SchemaLoader` moved from the engine to `session_runtime/application/runtime/tools/` and `runtime/llm/schemas/`: they are the runtime's own logic over a port. **The one call that goes up:** the engine's MCP adapter tells the running step what happened (`ToolActivityPort`) and asks how long the message may still wait; the runtime's `ContextToolActivity` has those calls, and the composition root gives it to the engine's adapter as an argument, so the engine imports nothing of the runtime. The shared kernel (`engine/domain`: the tool, the answer, the scope, the usage records) is imported by its real name. Since this task the only imports left that reach the engine without a door are none from the runtime; `check_layout.py` lists two for the client (`session_port`).

### 3.1.6 The selector reads the current snapshot (`session_runtime/application/selector/configuration_selector.py`, T-12.18)

A message gets its profile, flow, steps, models and tools from the CURRENT configuration snapshot of the engine. `MessageService` pins the current snapshot once per message (`ConfigurationPort`, answered by `ConfigurationLinkAdapter` over the engine's configuration door), `ConfigurationSelector.select` runs `ProfileGate` over it and returns a `Selection` (the profile and the version of the snapshot), and `runner_for` builds the runner of that snapshot's flows (kept while the snapshot may still be used). The message keeps that snapshot to the end of its run and lets it go in a `finally`: a reload changes the messages that start after it, never one that is running.

A run that stops to ask the user records `snapshot_version` in its `PausedRun` and pins that snapshot for the question; the answer runs on it, even after a reload that removed the profile. The pin is let go when the question is answered, replaced, thrown away (`discarded_pause`) or its session ends. The engine keeps at most three old snapshots; when a fourth would be kept the oldest is dropped, and the question that referred to it is discarded: a message that names a profile says `discarded_pause`, an answer with its `pause_id` is `PAUSE_NOT_FOUND`. A profile removed by a reload is `INVALID_PROFILE` (the generic refusal) for the messages that start after it.

### 3.1.7 The link from the client to the runtime (T-12.19)

`client_connection` (the HTTP routes) calls the session runtime only through its own port, `SessionRuntimePort` (`client_connection/application/ports/outbound/`), answered by `SessionRuntimeAdapter` (`client_connection/infrastructure/outbound/session_runtime_link/`), which calls the runtime's door, `SessionLinkAdapter` (`session_runtime/infrastructure/inbound/client_link/`): it checks that each operation got the request of its own kind and passes it to the `SessionInboundPort` that `SessionService` implements. The requests and answers are the runtime's inbound DTOs, which are also the HTTP contract, so **`docs/api/api.md` did not change**. The correlation id is added by `with_correlation_id` (`client_connection/application/mappers/inbound/http_request_mapper.py`; it was `CorrelationId`). The composition root builds both ends (`containers/session_runtime/client_link_container.py`, `containers/client_connection/session_runtime_link_container.py`). With this task no import between the three modules skips a door: `check_layout.py` lists none, and the rewire test of `test_module_rules.py` runs and is strict.

### 3.1.8 Definitions that change while the service runs (T-12.20)

A profile, flow, step, model set, MCP server, prompt, the catalog of the fields of the state or a price list is a FILE of `resources/` and can be added, replaced or removed while the service runs. `DefinitionsService` (`engine/application/catalog/`, behind the engine's `DefinitionsPort`) works in this order: the new content is put over the real source in memory (`OverlayConfigSource`) and ASSEMBLED with the same checks as the start (`CandidateAssembly`); it is accepted only if it brings no problem the current configuration does not have, the definition itself has none and `default` can still run; only then does `ConfigSourcePort.write_definition` write the file (`DefinitionFiles`: a temporary file moved into place) and `ConfigurationReloader` load the files again, which gives the next snapshot (a reload that is refused puts the file back). So what something still needs cannot be removed, and a change that does not validate writes nothing. The price list is not in the assembly: it is checked as a price list and the runtime reads it again on every message (`PricesPort`).

The door goes through the three modules like the others: the engine's `DefinitionsAdapter`, the runtime's `DefinitionsPort` (`DefinitionsLinkAdapter`) and `ConfigurationAdminService` (which gives the error codes), the runtime's `ConfigurationAdminLinkAdapter`, the client's `ConfigurationAdminPort` and `AdminRoutes`, which exist only when `AI_AGENT_ADMIN_TOKEN` is set (`docs/api/api.md`). A changed definition lives in its file: lost on a pod restart until `resources/` is a volume (`docs/deployment/deployment.md`).

### 3.2 What a session remembers

A session (`domain/base_objects/session/`) keeps one `HistoryEntry` per request: the user's words, the reply and the structured `Response` of the run; the messages the steps read are derived from them. `AI_AGENT_HISTORY_TURNS` is the number of **requests** kept; a profile may set its own `history_turns`, which wins. A request adds an entry only when its run has a `user_goal` (the `gesture` profile and a movement nobody classified add none). A request that stopped to ask a question is remembered with the QUESTION as its reply (the old service left the question out). The history is the session's own copy, never read from the `inputs` of a request, and never logged. Sessions live in memory (`SessionRegistry`) and are lost on restart.

## 4. The flows

| Flow | File | Steps | Answers | LLM calls |
|---|---|---|---|---|
| `identification` | `flows/identification.json` | triage | nothing: its `Response` is what the client reads (`default_return: full`) | 1 |
| `conversation` | `flows/conversation.json` | draft writer, editor | a plain reply | 2 (3 with identification) |
| `special` | `flows/special.json` | triage, project manager, safety gate, action executor, draft writer, editor | a reply after planning and executing | 5 or more, plus one per action |
| `movement` | `flows/movement.json` | motion planner, motion validator (plain code) | movements to run and a short spoken line | 1 |
| `expression` | `flows/expression.json` | emotion reader, gesture builder (plain code) | an arm gesture for a reply | 1 |
| `fast` | `flows/fast.json` | tool selector, tool caller (plain code), answer writer | a reply after at most one read-only tool call | 2 |

### 4.1 One profile per message, and the client's chain

The service runs the flow of **one profile** per message (`ProfileRunner.run`): the profile gives the flow, the models and the MCP servers (section 4.4). Nothing routes. The **client** chains the profiles:

```text
identification(message)                      -> the Response (the classification); stops here if the triage asks the user
domain = task_category.domain
  communication -> chat(message, inputs=that Response)       movement -> movement(message)       anything else -> special(message)
reply -> gesture(reply, message)             (not after movement: the user asked for movements, the robot does those)
```

- `MessageService` resolves a request: the profile and its token (`ProfileGate`: SHA-256 compared in constant time; one refusal for an unknown profile and a wrong token), the question it answers (`pause_id`, `resolve_waiting_question`), the `inputs` (`InputsReader`: only the fields the profile takes, read with the same code that reads a model's answer and the same domain checks) and `return`; then `ProfileRunner.run(..., inputs=...)`. A request with no profile runs `default`.
- `special` and `dynamics` start with their own triage: a client that asks `identification` and then `special` classifies twice, and the service does not report it.
- A run that stopped to ask the user is resumed by the next message **of the same profile**; another profile gets `PROFILE_MISMATCH`.
- The domain comes from the triage (`task_category.domain`, nine values, defined in the schema and in `session_runtime/domain/base_objects/default_response/task_category/`); the triage prompt tells the model what each value means.
- `speak_movements` is Orchestrator's setting; it is put in the movement flow's state for the message (also for a resumed run).
- A message that mixes a reply and a movement ("hello, now raise your arm") goes to one flow only: the domain decides.
- `docs/api/api.md` has the table from domain to profile and the whole request.

### 4.2 What each flow's result carries

| Flow | `reply` | `movements` |
|---|---|---|
| conversation, special, fast | `user_goal.expected_outcome` after the last step | none |
| movement | the validator's refusal (always said), else the planner's `spoken_reply`; **empty** when movements go ahead and `speak_movements` is off. When nothing moves and nothing was refused (triage was wrong about the domain), the planner's line is said so the user always hears something | the validated sequence, in order (`degrees` is signed) |
| expression | empty | the gesture, with its pauses (`gesture` is true) |
| identification (paused) | the question for the user | none |

### 4.3 Pausing for the user

A step can say "the flow must stop and ask the user" (`pause_if`). `PauseMaker` then has `Clarifier` write the question (the prompt of `session_runtime/domain/operations/prompting/clarification_prompt.py`), keeps a `PausedRun` (the state, the step that waited, why, the flow) in the session, and the answer carries the question with `awaiting_user_input = true` and a `pause_id`. The next message of the session is read by `ResumeHandler` through `AnswerChecker` (`steps/runtime_prompts/answer_checker_prompt.py`): an **answer** (the step that waited runs again with it), a **yes** or **no** (for a confirmation of the safety gate), **not an answer** (the question is asked again, the run keeps waiting) or **stop** (the run is forgotten). Pausing happens in the triage, the project manager, the safety gate, the motion planner and the tool selector. Stop and decline end the run with a fixed sentence (`FlowResult.ended_early`).

### 4.4 Which tools a step may use

A `tools` object (`{"servers": [...], "tools": [...]}`) can be set at five levels: the profile, `flows.<flow>` of the profile, the flow file, a step of the flow file and `overrides.<step>` of the profile. A level names whole servers and/or single tools (`server.tool`, or a bare name when only one server has it); **a level that sets nothing sets no limit; `{"servers": []}` is no tool**. The tools a step may use are those **every level that is set allows** (the narrowest wins); the outer limit is `allowed_tools` of `mcps/*.json`.

`ToolScopes` (`session_runtime/application/selector/tool_scopes.py`) works out the scope of each step and `FlowBuilder` gives each step a `ScopedTools` and the servers of its scope (`ToolServers`), so the planner and the MCP operator are **shown only** the allowed tools (a server with none left is not shown), and a call of any other tool is refused before any server is called (outcome `not_found`, no try). `ProfileServers` (`application/engine/inspection/`) says which servers a profile or a step may use. A server that cannot be reached (an unset URL, a type the client cannot speak) is left out when the adapter is built and logged by name; a profile that names it stays enabled and is simply not offered its tools.

### 4.5 The prompt of a step in a profile

`overrides.<step>.prompt_append` and `prompt_replace` of a profile (a file under `prompts/` or inline text) change the step's part of the system prompt; the generic rules, the capabilities and the date stay in front. The text is read at assembly (`PromptReader`) and applied by `FlowBuilder`/`SystemPromptBuilder`; a profile cannot change an answer schema. Today `special` and `dynamics` use it for two steps: the draft writer's rules for a tool answer and the project manager's rules for picking a tool, both under `prompts/profiles/tools/`; `chat` and `default` have no tools and do not carry them.

### 4.6 The fast tool path (ADR-019)

A request that needs **at most one read-only tool call** has its own short path, with no MCP server named in the code. Flow `fast`: `tool_selector` (LLM: sees only the read-only tools of its scope and writes ONE `mcp_tool_call`, or `required_inputs`, or one `generation` action when no tool fits), `tool_caller` (code, `session_runtime/application/runtime/steps/code/tool_caller.py`: calls the tool through `session_runtime/application/runtime/tools/direct_tool_call.py` and `McpToolsPort.call_tool`, keeps the answer untouched, refuses a second call and a tool not marked `readOnlyHint`), `answer_writer` (LLM: the reply in the user's language, with the tool-answer rules of `prompts/profiles/tools/draft_writer.txt`). 2 model calls and one code step, against 8 for the full plan. The two profiles that use it: `dynamics_fast` (requires the classification of `identification` as `inputs`) and `dynamics_fast_triage` (its **own steps**: the triage first, no `inputs`). A request that needs more than one tool is answered with a plain sentence; the client asks `dynamics`. The direct call is also used by the action executor of `special` and `dynamics`. Measured: `docs/requirements/requirements.md` NFR-8.

## 5. Steps

An LLM step is a JSON declaration, `step_defs/<name>.json` (the domain `Step`); Python stays for the `code` steps (`steps/code/`) and for the two prompts the runtime runs itself (`steps/runtime_prompts/`). `StepBuilder` turns a `Step` into a `RunnableStep` with the names a declaration may use (`steps/helpers/named_functions.py`, `steps/code/helpers/code_steps.py`).

| Id | Step name | Declaration | Used by | What it does |
|---|---|---|---|---|
| 1 | `triage_specialist` | `step_defs/triage_specialist.json` | identification, special, dynamics_fast_triage | Classifies: `intent`, `user_goal`, `task_category` (its `domain` picks the profile) and `next_step` (asks the user when a detail is missing) |
| 2 | `project_manager` | `step_defs/project_manager.json` | special | Splits the goal into a tree of `actions` (with subactions) and sets `next_step`. Sees the MCP servers and the history |
| 3 | `safety_quality_gatekeeper` | `step_defs/safety_quality_gatekeeper.json` | special | Fills `safety_and_validation`; may require a confirmation |
| 4 | `cognitive_worker` | `step_defs/cognitive_worker.json` | special | Runs one non-MCP action given the outputs it depends on |
| 5 | `mcp_operator` | `step_defs/mcp_operator.json` | special | Runs one `mcp_tool_call` action with the tools of the MCP servers (blocked if a confirmation is pending). **Only for an action that depends on another** or whose `mcp_context` is incomplete, or when the tools port cannot call a tool: an independent action with a complete plan is called by code (`session_runtime/application/runtime/tools/direct_tool_call.py`); a job in its answer is read to its result before the answer reaches it, by the MCP adapter, within the 60 s the tool calls of a message share |
| 6 | `data_engineer` | `step_defs/data_engineer.json` | special | Cleans the result of an MCP action **that does not start with the `key: value` lines of the tool contract**; a contract answer is already clean and goes on as it is |
| 7 | `draft_writer` | `step_defs/draft_writer.json` | conversation, special | Writes the first user-facing answer into `user_goal.expected_outcome`; reads the user's own words (`user_message`) so it answers in their language, short and speakable |
| 8 | `editor_in_chief` | `step_defs/editor_in_chief.json` | conversation, special | Polishes it; the reply is `user_goal.expected_outcome`. It reads `user_message` only so the reply stays in the user's language |
| 9 | `answer_checker` | `session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py` | the runtime | Reads the next message of a session with a saved run (answer / yes / no / not an answer / stop) |
| 20 | `motion_planner` | `step_defs/motion_planner.json` | movement | Writes the ordered movement list, `is_motion_request` and a short `spoken_reply`; asks the user when the arm or the degrees are missing |
| 21 | `motion_validator` | `session_runtime/application/runtime/steps/code/motion_validator.py` | movement | **No LLM call.** Valid arm and direction, degrees within limits, at most 20 movements and 3600 degrees in total; one bad movement refuses the whole sequence (`domain/operations/movement/`) |
| 30 | `emotion_reader` | `step_defs/emotion_reader.json` | expression | Reads the feeling of an exchange: `emotion`, `intensity` 1 to 5 and up to 3 optional movements of its own |
| 31 | `gesture_builder` | `session_runtime/application/runtime/steps/code/gesture_builder.py` | expression | **No LLM call.** Builds the gesture: random movements shaped by the emotion (`session_runtime/domain/operations/gesture/build_gesture.py`), about as long as the speech, every arm back where it started; the motion validator checks it and a refused gesture is dropped |
| 50, 51 | `tool_selector`, `answer_writer` | `step_defs/` | fast | The fast tool path (section 4.6) |
| 99 | `user_clarification` | `session_runtime/domain/operations/prompting/clarification_prompt.py` | the runtime | Writes the question for the user (plain text, temperature 0.7, 2000 tokens) |

A step's answer is one JSON object built from the schema pieces its declaration names (`rules/schemas-and-prompts.md`); steps 4, 5 and 6 answer with the actions schema, one call per action.

The default model of each step is a Google model with a free tier: `gemini-3.1-flash-lite` for triage, data engineer, tool selector, answer checker, clarification and emotion reader, `gemini-3.6-flash` for the others ([ADR-012](../decisions/ADR-012-gemini-free-tier-default-no-github-models.md)). The model really used is chosen from the model sets of `model_sets/` and the profile by `ModelChooser` (`session_runtime/domain/operations/models/model_chooser.py`; see [environment-variables](../configuration/environment-variables.md)): an ordered list per step, the most specific value wins; each profile names its set (`proven` puts `gemini-3.1-flash-lite` on every step).

### 5.1 What a step declaration is

`step_defs/<name>.json` says everything an LLM step is: `kind` (`llm` one call, `llm_per_action` one call per planned action with `for_each: "actions"`, `code` a Python step), `legacy_id` and `group` (labels), `prompt.file`, `default_models`, `intent`, `format_name`, `answer` (`pieces`: `{name, file, key}` of existing schema pieces of `schema/response/`, and `required`; a piece with `mcp_servers` is the actions schema that names the servers the step may use), `reads` and `writes`. **`reads` and `writes` are fields of `config/state_fields.json` only**: a read is `"field"`, `"field?"` (it may be missing) or `{"key": "field"}` (the model is told it under another key; `draft_writer` tells the user's words as `user_message`). A plain `reads` is what the model is told, in that order, **as JSON written from `to_dict()`** (`session_runtime/domain/operations/prompting/model_input_text.py`); a plain `writes` copies each field of the answer into the state. When the input or the result is more than that the declaration names a function of `steps/helpers/named_functions.py` (`input`, `apply`, `extra`: a developer writes it). **Adding a step is one JSON file and its prompt**, and a flow that names it (`tests/session_runtime/application/runtime/profile/test_plug_and_play.py` does it).

## 6. Running a flow (`session_runtime/application/runtime/flow/`, `session_runtime/application/runtime/llm/`, `engine/application/services/model/`)

`FlowBuilder.build(profile, metrics)` builds, for one message, the `FlowRunner` of the profile's flow: for each step the models of its profile and flow, the tools of its scope, the prompt with what the profile does to it. `FlowRunner.run(message, history, paused, state)`:

1. a paused run is resumed (`ResumeHandler`); otherwise a state is created (or the caller's is used);
2. each step runs (`StepAttempts`: a step whose answer says `retry` or `error` runs again, up to `AI_AGENT_MAX_ATTEMPTS`, then an `AgentFailure`);
3. after a step, `pause_if` can stop the run (section 4.3);
4. at the end the flow's `result_from` step makes the `FlowResult`, which the runner tags with the flow name and the state.

### 6.1 One call to a model (`session_runtime/application/runtime/llm/`, `engine/application/services/model/`)

| Part | Value |
|---|---|
| System message | `0_generic_prompt.txt` + `capabilities.txt` + `CURRENT DATE AND TIME` + the step prompt (`SystemPromptBuilder`) |
| User message | the triage: the user text with the conversation so far; the other steps: JSON of what the step reads (`ModelInputText`) |
| Response format | `json_schema` named by the step's `format_name`, built from the schema pieces (the actions' `$defs` are moved to the root; the servers of the step's scope are the `server_id` enum) |
| Sampling | temperature 1.0, max tokens 10000 (clarification: 0.7 and 2000), no `top_p`, no seed |
| Tools | none, except the operator: the tools of the step's scope |
| Model | `ModelChooser`: the ordered list of the step in this flow, from the profile and its model set, else the step's default |

The runtime decides how to ask (Q14): `ModelCaller` asks the engine's model door, which makes ONE call to ONE named model (`ModelCallService`); `RetryingCaller` asks again after a failure that can get better (`classify_failure`, `domain/operations/failure/`; after a lack of capacity it waits first, `RetryWait`), `FallbackCaller` asks the rest of the step's list once each (ADR-014) **only after a lack of capacity** (an answer the domain refuses is retried on the same model and then fails as `BAD_ANSWER`), and `CallRecorder` records the tokens, the cost and the duration in the `MessageMetrics`. `RequestBuilder` is the one place a `Request` is built.

### 6.2 Failures

An `AgentFailure` carries a kind (connection, timeout, rate limit, auth, not found, bad request, bad answer, unknown) and what the user is told. The service answers with `success = false`, an **apology that is always speakable** in `response` (what happened, in which activity and why, never the text of the error), the technical reason in `message` and the kind as `error_code` (`AUTH`, `RATE_LIMIT`...). An unknown session answers `SESSION_NOT_FOUND`; a request the domain refuses, `INVALID_REQUEST`; the others of `docs/api/api.md` are the refusals of the profile and the question.

## 7. State

The state a run carries is a domain entity (`session_runtime/domain/base_objects/session_objects/flow_run/entities/`):

| Class | What it holds |
|---|---|
| `FlowState` | `message`, `history`, `answers` (what the user said when asked), and the sections the steps fill: `intent`, `user_goal`, `task_category`, `mcp_routing`, `actions`, `missing_information`, `constraints`, `safety_and_validation`, `next_step`. `take_over(other)` copies the shared fields; `take_inputs` puts the fields a client sent |
| `MotionFlowState` | `FlowState` plus `motion_requested`, `movements`, `motion_rejection`, `spoken_reply`, `speak_movements` |
| `ExpressionFlowState` | the exchange (`message`, `reply`), the emotion found and the movements built |
| `PausedRun` | the saved run: state, step, kind (`input` / `confirmation`), question, requested items, **flow** |
| `FlowResult` | `reply`, `paused`, `movements`, `flow`, `state`, `ended_early`, `gesture` |

Who writes what: the triage loads `intent`, `user_goal`, `task_category`, `next_step`; the project manager `actions`, `next_step` and the complexity; the safety gate `safety_and_validation`, `next_step`; the action executor the `output` and `error` of each action; the draft writer and editor `user_goal` (and the editor `next_step`); the planner `motion_requested`, `movements`, `spoken_reply`, `next_step`; the validator `movements` and `motion_rejection`. `constraints`, `mcp_routing` and `missing_information` have schemas and objects but no step writes them today.

## 8. The special flow's action executor (`session_runtime/application/runtime/steps/code/action_executor.py`)

An action is ready when its subactions and every action it depends on are settled (done or failed, `is_action_ready` in `action_executor.py`). It receives their outputs. Its type picks the step: `mcp_tool_call` is **called by code when it is independent and its plan is complete** (`direct_tool_call.py`: no model rewrites the answer) and otherwise goes to the MCP operator (`mcp_action.py`, `operator_attempts.py`); its answer goes through the data engineer only when it does not have the shape of the tool contract; any other type goes to the cognitive worker (`_run_worker` in `action_executor.py`). Rules:

- execution order: parents after their subactions; unknown or circular dependencies are marked as failed, not run (`settle_ready_actions` in `action_executor.py`);
- `AI_AGENT_PARALLEL_ACTIONS=<n>` runs independent actions together (default 1; tool calls stay sequential);
- an MCP action is **blocked** while `requires_confirmation` is set (the run pauses at the safety gate first);
- the tool calls of one message may wait **60 s in total** (`tools/tool_wait_limit.py`: a budget the action loop opens for the run and the MCP adapter spends from through `ToolActivityPort`: each call gets what is left, and with nothing left it is not made and answers a timeout). A query that answers with a job is followed up **in code by the MCP adapter** (`infrastructure/outbound/mcp/jobs/`, ADR-018): the protocol the server file declares (`job_protocol`: `none`; `dynamics_v1`, the jobs contract of `dynamics_microservice` since 2026-11-11; `dynamics_pending`, the older shape) finds the jobs of the answer, the adapter reads each one with the server's read tool (1 s doubling up to 5 s, inside the 60 s; a tool named in `job_recall_tools` is called again after 3 s instead) and gives the operator the final answer; with several jobs it is all or nothing, and a job still running when the time is spent is cancelled and the answer says so. Not yet run against the real service (T-07.9);
- at most `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` (default 5, `0` = no limit; a profile's `max_mcp_calls_per_message` wins) MCP actions run in one message, counted when an action starts (its retries do not count); the others fail with "the limit ... was reached, so only the first N could be done" and their dependants are skipped;
- a failed action never stops the others: its dependants are skipped and the writer is told what worked.

## 9. `domain/`

There are two: the **engine's** (`engine/domain`, the shared kernel the runtime imports by the real names: the declarations, the model request and its generic answer, the tool, the scope, the usage records) and the **runtime's** (`session_runtime/domain`: the session, the pause, the flow state, the movement, the profile access, the selection, the default response). The objects, the rules and the layers of the domain are in [domain.md](domain.md): value objects and entities in layers that import one way, `Flow`, `Step` and `Profile` as declarations that run nothing, and `operations/` for the pure rules that need several objects (assembly, models, prompting, gesture, movement, failure, metrics).

## 10. `infrastructure/`

Each module has its own adapters: the engine's (`engine/infrastructure/outbound/{config, clock, ids, random, llm, mcp, usage}`, `inbound/config_watch`, `inbound/session_runtime_link`), the runtime's (`session_runtime/infrastructure/outbound/engine_link`, `inbound/client_link`) and the client's (`client_connection/infrastructure/inbound/rest`, `outbound/session_runtime_link`). **Every inbound adapter has the folders of `dynamics_microservice/internal/infrastructure/inbound/rest`**: `<name>_handler.py` at the root (declares and wires what the adapter offers: `RestHandler`, `SessionRuntimeLinkHandler`, `ClientLinkHandler`, `ConfigWatchHandler`), `routes/` (one file per endpoint group or door), `errors/`, `helpers/` and `response/`, each present where it has something to hold. In the table, `inbound/rest/` is `client_connection/infrastructure/inbound/rest/` and the other folders are under `engine/infrastructure/`.

| Folder | Job |
|---|---|
| `inbound/rest/` | `rest_handler.py` (`RestHandler`); `routes/`: `HealthRoutes` (`/health`, `/available`), `SessionRoutes` (`/session/start`, `/session/message`, `/session/end`), `AdminRoutes` (`/admin/...`, only with `AI_AGENT_ADMIN_TOKEN`); `errors/map_error.py`; `helpers/`: `HttpAddress` (`HTTP_ADDR`), the bearer-token check, `openapi_responses`; `response/`: `Envelope` (the `contracts.api` envelope) and the session answers. `MessageAnswer` (the `data` of `/message`) and `with_correlation_id` (read from `shared_logging`, put in the request) are mappers in `client_connection/application/mappers/` |
| `outbound/config/` | `FileResources` (the files of the project; a path that leaves it is refused), `EnvironmentSettings` (the variables, read each time), `FileConfigSource` (reads `profiles/`, `flows/`, `step_defs/`, `model_sets/`, `mcps/`, the catalog of fields and the prompts; a file that cannot be read is reported by name and the others still load; a name that starts with `_` is skipped, except in `mcps/`; `${NAME}` is expanded in the MCP files) |
| `outbound/clock/`, `ids/`, `random/` | `SystemClock`, `UuidIds`, `SystemRandom` |
| `outbound/llm/vercel/` | the only code that imports `ai_sdk`: `adapter.py` (`VercelAIAdapter.ask`: one stateless call, a `Response` out; an answer the domain refuses raises), `messages.py`, `options.py` (seed, response format, tools), `models.py`, `tool_adapter.py` |
| `outbound/llm/shared/` | no SDK: `providers/` (`LLMConfig`, `routes.py`: a table of OpenAI-compatible routes, `availability.py`), `schemas/anthropic_schema.py` (the schema a Claude model receives: `strict`, `additionalProperties: false`, the keywords Anthropic refuses removed, the action recursion unrolled to 3 levels, [ADR-013](../decisions/ADR-013-claude-through-sanitized-structured-outputs.md)), `tools/` (the tool specs and the handlers that run a tool through the tools port of the call; no tool port is an error answer, never a made-up success) |
| `outbound/mcp/` | `reachable_servers.py` (which servers this client can use: a type it speaks, a URL that is set, a job protocol that exists), `connection/` (`client_manager.py`: SSE or Streamable HTTP by `type`, forwards the trace headers; `mcp_limits.py`: the 10 s listing limit, the 60 s quiet time after a failed listing, the 30 s call limit `AI_AGENT_MCP_CALL_TIMEOUT_SECONDS`; `call_result.py`), `catalog/` (`tool_catalog.py`: which server offers which tool, only those in `allowed_tools`, a tool the domain refuses is skipped; `availability.py`: the optional `AI_AGENT_CHECK_MCP_<NAME>` check, log only), `execution/` (`tool_executor.py`: what the application calls, refuses a tool outside the step's scope, one retry after a transport error or `retry_later`, hands a job answer to `jobs/`; `masking.py`: the personal columns of an answer) and `jobs/` (ADR-018: `protocol.py`, `registry.py`, `follow_up.py`, `protocols/`); `quiet_libraries.py` keeps `httpx`, `httpcore` and `mcp.client` out of the logs |
| `outbound/usage/langfuse.py` | optional cost reporting to Langfuse (section 11) |

`composition_root/` is described in [composition-root.md](composition-root.md): it builds the three modules in order, gives each its doors and the links between them, and starts the optional config watcher and the admin routes.

## 11. Observability

- **Logging and tracing:** `shared_logging` (`init_logging("ai-agent")`, `TracingMiddleware`); messages are constant strings with keyword fields. The trace headers are forwarded to MCP servers.
- **Metrics:** `MessageMetrics` records, for each message, the tokens, cost and duration of every LLM call (with profile, flow, step, model, client and the profile hash) and the MCP tool calls (tool, outcome, duration, tries; never a value); `totals()` and `message_cost()` read them (the domain function `total_by` sums records by any key).
- **No value in any log, metric or span:** a tool argument or a tool answer is never logged, measured or traced; the libraries under the MCP client are kept at WARNING for that reason (see [monitoring](../operations/monitoring.md)).
- **Langfuse (optional, `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` set):** each message is a trace and each LLM call a `generation` named after its step, with model, tokens (thinking tokens included), cost, **and the text sent and received, which include the user's text and the prompts**. Use a Langfuse project you trust with them. A failure of the reporter never breaks a call.

## 12. Tests that guard the structure

| Test | Guards |
|---|---|
| `tests/architecture/test_module_rules.py`, `test_layout_plan.py` | the rule between the three modules (strict: 0 imports to rewire) and the plan of the layout (`scripts/check_layout.py`) |
| `tests/architecture/test_clean_architecture.py` | `composition_root -> infrastructure -> application -> domain`, and `infrastructure` never imports `domain` |
| `tests/architecture/application_guard/test_layers.py`, `test_shape.py`, `test_ports.py`, `test_purity.py`, `test_logging.py`, `test_dtos_outbound.py` | the layers of `application/`, one class per file, the ports, no file/variable/clock in `application/`, no value in a log line |
| `tests/architecture/domain_guard/` (the guards) | the layers, shape, schema and purity of `domain/` |
| `tests/session_runtime/golden/` | every LLM call of the new application (model, prompts, messages, schema, sampling, intent, tools) against `flow_golden.json`, for the client's chain and for each profile; `compare_with_old.py` lists how it differs from the old one |
| `tests/session_runtime/application/runtime/profile/` | every profile runs end to end with a scripted model; a new profile, model set, flow or step is files only; the fast flows pause and resume |
| `tests/scripts/` | the scripts, the generated documents (`docs/models/`, the trees of the three module documents) and the paths the documents name |
| `tests/composition_root/`, `tests/engine/infrastructure/`, `tests/client_connection/` | the wiring with a fake for every port, the adapters (local MCP servers, no real service) and the HTTP routes |
| `tests/e2e/` | 3 tests of a RUNNING service over HTTP only (`test_live_service.py`, steps in `e2e_settings.json`, tokens from the variables named by `token_env`); skipped when nothing answers `/health`; real models cost money; VS Code: "e2e: debug the live-service test" |
| `contracts/tests/e2e/` (workspace) | a real ai-agent process driven over HTTP and by Orchestrator, with a scripted LLM |

## 13. How to extend it

- **A new LLM step:** `step_defs/<name>.json` (copy `draft_writer.json`) and its prompt in `prompts/`, then a flow that names it; a Python function only when its input or result is not a plain list of fields (`session_runtime/application/runtime/steps/helpers/named_functions.py`). **A new code step:** its file in `session_runtime/application/runtime/steps/code/`, its name in `code_steps.py` and a declaration for its `reads` and `writes`.
- **A new flow:** a file in `flows/` (its steps in order, `pause_if` and `retry_on_status`, `on_pause` and `on_resume` if a step can ask, `result_from`) and a profile in `profiles/` that names it; no Python while it uses the steps, conditions and hooks that exist (`scripts/check_agent.py` says what is wrong).
- **A new domain value:** `schema/response/general/full.schema.json` (then `python scripts/split_schemas.py --write`), the value object under `session_runtime/domain/base_objects/default_response/`, the triage prompt, and the client's table from domain to profile (`docs/api/api.md`).
- **A new field in an answer:** the full schema, the prompt and the domain object, together (`rules/schemas-and-prompts.md`, section 4).
- **A new provider:** a row in `engine/infrastructure/outbound/llm/shared/providers/routes.py`, its key and URL in `LLMConfig`, its models in `engine/domain/base_objects/llm/_shared/value_objects/known_models.py`. A provider with limits of its own on the schema (Claude) gets its own copy of it inside the adapter (`shared/schemas/anthropic_schema.py`), never a change of the schemas of the steps.

If a change alters a prompt, a schema, a model (a model set or a profile too: a profile block pins the models of its profile) or a message format, regenerate the golden file on purpose (`UPDATE_GOLDEN=1 python -m pytest tests/session_runtime/golden`) and read the diff first.

<!-- ===== END FILE: docs/architecture/architecture.md ===== -->



<!-- ===== BEGIN FILE: docs/architecture/client-connection.md ===== -->

# FILE: `docs/architecture/client-connection.md`

(Section: Architecture)

---

# The client connection (`client_connection/`)

**How the outside world reaches the service** (epic T-12, [PR-006](../proposals/PR-006_engine-and-session-runtime-tree.md)). It is the HTTP side: the FastAPI routes, the envelope of every answer and the admin routes. It has no domain of its own. It reaches the session runtime only through its own port, `SessionRuntimePort` (and `ConfigurationAdminPort` for the admin routes), answered by an adapter that calls the runtime's inbound door.

It holds:

- **the REST adapter** (`infrastructure/inbound/rest/`, the folders of `dynamics_microservice/internal/infrastructure/inbound/rest`): `rest_handler.py` (`RestHandler` declares the endpoints), `routes/` (`SessionRoutes`: `POST /session/start`, `/message`, `/end`; `HealthRoutes`: `GET /health`, `/available`; `AdminRoutes`: only when `AI_AGENT_ADMIN_TOKEN` is set), `errors/` (`map_error`, `unauthorized`), `helpers/` (`HttpAddress`, the bearer-token check, the OpenAPI answers) and `response/` (the `Envelope`, the session answers);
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
            session_runtime_port.py          What the client (HTTP) asks of the session runtime: the three operations of a session and whether the service can attempt a message.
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
            response/
                envelope.py                  The JSON shape of every answer is the project contract ``ApiEnvelope``; ``data`` is the endpoint's contract dataclass (``contracts.api.microservice...
                session_answers.py           The `data` of the answers of `/session/start` and `/session/end`, made from the answers of the runtime.
            routes/
                admin_routes.py              The admin door over HTTP: `PUT`, `GET` and `DELETE /admin/definitions/{kind}/{name}`, `GET /admin/definitions/{kind}` and `POST /admin/reload`.
                health_routes.py             GET /health and GET /available.
                session_routes.py            POST /session/start, /session/message and /session/end.
    outbound/
        session_runtime_link/
            configuration_admin_adapter.py   The client's admin port, answered by the runtime's admin door.
            session_runtime_adapter.py       The client's port to the session runtime, answered by the runtime's session door.
```
<!-- layers:end client_connection -->

<!-- ===== END FILE: docs/architecture/client-connection.md ===== -->



<!-- ===== BEGIN FILE: docs/architecture/composition-root.md ===== -->

# FILE: `docs/architecture/composition-root.md`

(Section: Architecture)

---

# The composition root

**Written 2026-11-26 (epic T-12, [ADR-022](../decisions/ADR-022-three-modules.md)).** It is the only place that knows all three modules ([engine](engine.md), [session runtime](session-runtime.md), [client connection](client-connection.md)). It has the layout of `dynamics_microservice/internal/composition_root`. The `main.py` at the root of the project is only the entry point (`python main.py`); the real main is `composition_root/main.py`.

## Folders

| Folder | What it holds |
|---|---|
| `main.py` | `app`, `run()` (`composition_root.main:app`), `HTTP_ADDR`, `AI_AGENT_RELOAD` |
| `config/project_paths.py` | `ProjectPaths`: the root, `resources_root`, the `.env` that never overrides the environment; nothing changes the working directory |
| `startup/` | `StartupError`, `StartupReport` (what was loaded, what was disabled, by file and count; **the service does not start when `default` cannot run**) |
| `containers/engine/` | `platform_container` (settings, files, config source, clock, ids, random, prices), `capabilities_container` (model, usage), `configuration_container` (`assemble_configuration`, `configuration_service`, `config_watcher`), `mcp_adapters` (built after the assembly, with the servers that can be reached), `session_runtime_link_container` (the engine's doors for the runtime) |
| `containers/session_runtime/` | `known_names_container` (the code steps and functions the runtime can run, given to the assembly), `engine_link_container` (the runtime's outbound adapters over the engine's doors), `services_container` (`session_service`: selector, runner, message service), `client_link_container` (the runtime's doors for the client), `admin_container` (`configuration_admin`) |
| `containers/client_connection/` | `http_container` (`http_app`: routes, tracing middleware, admin routes when a token is set), `session_runtime_link_container` (the client's ports over the runtime's doors) |
| `dependencies/<module>/` | one plain function per thing built; a test can call each one |
| `containers/service_container.py` | `create_app(root, platform, capabilities)` |

## Order of `create_app`

1. `PlatformContainer` and `CapabilitiesContainer` (the engine's own adapters; a test gives a fake for every port).
2. `known_names()` and `assemble_configuration`: every profile, flow, step, model set and MCP server is loaded and checked. A profile with a problem is disabled and logged; `default` unusable is a `StartupError`.
3. `configuration_service`: the catalog holds the first snapshot (version 1).
4. `ContextToolActivity` (runtime) is given to the engine's MCP adapter: it is the one call that goes up, and it is an argument, never an import.
5. The engine's doors (`session_runtime_link`) and the runtime's `session_service` over the `engine_link`.
6. The client's `http_app` over the runtime's `client_link`. With `AI_AGENT_ADMIN_TOKEN` set, the admin port and routes are built too.
7. With `AI_AGENT_WATCH_CONFIG=1`, the `ConfigWatchHandler` starts and stops with the application (every 5 s it compares the fingerprint of `resources/` and reloads on a change).

## Rules

- Nothing in a module imports `composition_root`.
- A new thing built is one function in `dependencies/<module>/` and, when it needs other parts, a line in the container.
- The container order above is the dependency order; a part that needs the assembly is built after it (`McpAdapters`).

<!-- ===== END FILE: docs/architecture/composition-root.md ===== -->



<!-- ===== BEGIN FILE: docs/architecture/domain.md ===== -->

# FILE: `docs/architecture/domain.md`

(Section: Architecture)

---

# The domain layer (`domain/`)

**Built in epic T-09 (2026-11-16 to 2026-11-17), [ADR-020](../decisions/ADR-020-domain-base-objects.md).** The domain is written from scratch; the previous one is in `old/domain/` (read, never edited or imported). The service runs on it since epic T-10 ([application.md](application.md), [architecture.md](architecture.md)). This file describes what exists: **the domain modules of `engine/domain` and `session_runtime/domain`; their tests are under `tests/engine/domain/`, `tests/session_runtime/domain/` and the guards in `tests/architecture/domain_guard/`** (T-10.20 added `ToolAnswer`, `FlowState.items_to_ask` and `take_inputs`, `Movement.from_model_item`, `Request.for_step`).

The plan it was built from, with the decisions and the differences found on the way, is [domain-layout.md](../tasks/T-09_domain-base-objects/domain-layout.md) and the task files of the epic.

## Rules

- One file, one reason to change. Constants, errors, rules and data never share a file; one public class per file (the only exception is the catalog of known models).
- A base object is `domain/base_objects/<object>/`: its **root file is named after the folder** (`profile/profile.py`), plus `value_objects/` (always, even empty: it then holds only its `__init__.py`) and, when it has something for them, `entities/`, `helpers/` and `errors/`. **A function that is tied to one value object or entity is its method**, not a helper: `helpers/` holds only what is not attached to a single object (it works on plain data, on a collection, or needs several objects). The objects of `llm/` follow the same shape (`<object>/<object>.py` plus `value_objects/`).
- **The domain is data and pure rules.** `Flow`, `Step` and `Profile` are *declarations*: they hold names, lists and limits and run nothing. No file, variable, logging, clock or sleep in the domain; a rule that needs randomness takes the generator as an argument.
- An object may have `to_dict` and `from_dict` for its own fields; reading the JSON files stays outside.
- A rule that needs more than one object goes to `operations/`; a class that mixed responsibilities is split by responsibility.
- **The data folders are a contract** (`config/`, `flows/`, `profiles/`, `step_defs/`, `model_sets/`, `mcps/`, `schema/`): their format does not change, and the tests load every real file into its typed object and write it back exactly as it is.
- **The value objects check sensible values**, not only the schema (a primary intent is one of the schema's six, an email has the shape `name@domain`, a token count is not negative, a profile name is lower case...). The rules that are stricter than the old code are listed in each task file of T-09 and in [T-09.12](../tasks/T-09_domain-base-objects/T-09.12_verification.md).
- Personal data and the user's words live in `User`, `Username`, `Email`, `HistoryEntry`, `Session` and `Pause`: no log line, metric or span holds them ([security.md](../security/security.md)).

## Layers

Dependencies go one way. The table is read from `tests/architecture/domain_guard/layout_rules.py` when this file is made, and the test that checks it (`tests/architecture/domain_guard/test_layers.py`) fails on any import it does not allow.

```
L8  operations
L7  agent_configuration   session
L6  profile
L5  flow
L4  step
L3  model_set   mcp
L2  llm/request   llm/response            (they never import each other)
L1  llm/_shared   prompt   movement   user
L0  _shared
```

| Object | Layer | May import |
|---|---|---|
| `_shared` | L0 | nothing |
| `llm/_shared` | L1 | `_shared` |
| `movement` | L1 | `_shared` |
| `prompt` | L1 | `_shared` |
| `user` | L1 | `_shared` |
| `llm/request` | L2 | `_shared`, `llm/_shared` |
| `llm/response` | L2 | `_shared`, `llm/_shared` |
| `mcp` | L3 | `_shared`, `llm/_shared`, `llm/request`, `llm/response` |
| `model_set` | L3 | `_shared`, `llm/_shared` |
| `step` | L4 | `_shared`, `llm/_shared`, `prompt`, `mcp`, `model_set` |
| `flow` | L5 | `_shared`, `llm/_shared`, `movement`, `llm/request`, `llm/response`, `mcp`, `model_set`, `step` |
| `profile` | L6 | `_shared`, `prompt`, `mcp`, `model_set`, `step`, `flow` |
| `agent_configuration` | L7 | `_shared`, `prompt`, `model_set`, `step`, `flow`, `profile` |
| `session` | L7 | `_shared`, `llm/_shared`, `movement`, `user`, `llm/request`, `llm/response`, `mcp`, `flow`, `profile` |
| `operations/<purpose>` | L8 | any base object; no other `operations/` folder. Nothing imports `operations` |

## The base objects

### `_shared`

The bases every other object builds on: `ValueEnum` (`of()` gives the member or an `InvalidValue` that lists the valid values), `NonBlankText`, `Flag` (only a real bool), `TextList`, `Sha256Hex`; the errors (`DomainError`, `InvalidValue`, `ConfigError`); and the plain data of the configuration (`ConfigSnapshot`, `Loaded`).

### `llm/_shared`

What both sides of a model call use: `Intent`, `SelectedModel` and the catalog of known models (`known_models.py`, the one file with several classes), the provider ids, `TokenCount`, `CostUsd`, `RequestRecord`, `CallDetails`.

### `llm/request`

What is sent to a model: `Request`, `Message` and `Role`, `Temperature`, `TopP`, `MaxTokens`, `Reasoning`, the response format and the tools offered. One folder per concept, each `<object>/<object>.py` plus `value_objects/`.

### `llm/response`

What a model answers, with one value object per property of `schema/response/general/full.schema.json` (a test checks it): `Response`, `Intent` parts, `UserGoal`, `TaskCategory`, `Action`, `NextStep`, `MissingInformation`, `Constraints`, `SafetyAndValidation`, `McpRouting`; `Response.from_model_json` builds one from a model's JSON (`Response.from_sections` from the parts a client sent back); `helpers/strip_markup` cleans stray markup out of a text.

### `prompt`

A prompt as data: `Prompt`, `PromptRef` (a file under `prompts/` or inline text), `PromptOverride` (replace and append, per profile and step; `apply` gives the text of a step with it), `SchemaRef`.

### `movement`

The arms: `Movement`, `Arm`, `Direction`, `Emotion`, `Intensity`, `MovementLimits`, `SpeechRate` (`seconds_for` a reply), `Gesture`. A `Movement` does not check itself on purpose: the rule that refuses a bad one is `operations/movement`, and it must see the bad value to answer in words.

### `user`

Who talks to the robot: `User`, `Username`, `Email` (including its shape check). Personal data.

### `model_set`

Which models answer which step: `ModelSet` (a `default` and one ordered `FallbackList` per step), `ModelChoice` (a list or a set name, as a flow or profile writes it), `ModelPrice`, `PriceList`, `ModelSetName`.

### `mcp`

The tools: `McpServer` (all three transports and the job protocol as a name), `ToolLimit` and `ToolScope` (what a level allows and what a step may use), `ToolCallRecord`, `ToolWaitBudget`, `ToolFailures`, `DirectCall` and the helpers of the fast tool path.

### `step`

A `Step` is the declaration of one `step_defs/<name>.json`: kind (`llm`, `llm_per_action`, `code`), reads and writes, prompt, default models, intent, answer pieces. It runs nothing.

### `flow`

A `Flow` is the declaration of one `flows/<name>.json` (ordered `StepRef`s, hooks, `result_from`, tool limits, models). `FlowState` holds the working data of a message and the rules that belong to it alone, as methods (load or give back a `Response`, confirm, the pause and retry questions, the prompt text, the final reply); its two subclasses add a `cast`. Only what needs several objects is a function in `helpers/` (which state a flow starts with, the result of a flow). Also `PausedRun`, `FlowResult` and `Check` (the verdict on an answer to a question).

### `profile`

A `Profile` is the declaration of one `profiles/<name>.json`: a flow name or its own steps, models, tools, inputs, default return, step and flow changes. `Profile.compute_hash` is the old hash, byte for byte; `TokenHash.matches` checks a token in constant time; `InputNeeds` checks the inputs of a request; `helpers/decide_access` puts a name, a profile (or none) and a token together.

### `agent_configuration`

`AgentConfiguration` is the read-only registry of the configured service (profiles, flows, steps, model sets, step prompts) with an `AssemblyReport` of the problems found at start; `UnknownProfile` is its error.

### `session`

`Session` (user, `History`, `Pause`) and the rule that says what a message does to a waiting question, `Session.resolve_pause`; `SessionMetrics` holds the records of a run. No id is made here: the application makes them.

## `operations/`

Each folder is one purpose; a function there is pure, takes its settings as arguments and imports no other `operations/` folder.

- **`assembly/`**: The checks that need more than one object (flows and steps, profiles and everything they name, data flow, tool names). They return an `AssemblyReport` and raise nothing; `raise_on_errors` is the strict mode. Moved here from `application/` in T-11.2: `DependentProblems` (a file with a problem disables what uses it), `SchemaVersionCheck` (the supported `schema_version`s) and `ProfileHashBook` (the hash of each profile, worked out once).
- **`models/`**: `resolve_models`: flow step, then override, then flow, then profile, then the step's default; the whole list is replaced. `ModelChooser` (T-11.2) holds a profile and the model sets and answers which models and where the choice comes from.
- **`prompting/`**: `build_system_prompt`: generic rules, capabilities, date, then the step's text with the profile's override. T-11.2: `ModelInputText` (how what a step knows becomes the text a model reads) and `ClarificationPrompt` (the prompt of the question to the user).
- **`gesture/`**: `build_gesture`: random movements shaped by an emotion, about as long as the speech, every arm back where it started. The random generator is an argument.
- **`movement/`**: `refusal_for`: the limits applied to a sequence, a sentence to say or nothing.
- **`failure/`**: Classify an error, decide whether to retry, how long to wait, and the apology the user hears (a template, never the text of the error).
- **`metrics/`**: The cost of a call and the totals of a message by profile, flow, step, model or client.
- **`flow/`** (T-11.2): what a step does with a model's answer and with the state: `PlainApply` and `PlainInput` (the fields a declaration lists), `emotion_result`, `motion_plan_result` and `load_from_response` (a `Response` copied into a `FlowState`).
- **`inputs/`** (T-11.2): `InputsReader`, what a client may send in `inputs` (data, never instructions) read with the same checks as a model's answer.

Also moved in T-11.2: `ConfigObjects` (`agent_configuration/value_objects`), `RunnableStep` (`flow/value_objects`) and `ActionResults` (`flow/entities`).

## The tree

Since epic T-12 (2026-11-26) the trees are written one per module, by `python scripts/describe_layers.py --write` (`tests/scripts/test_describe_layers.py` fails when one drifts).

The tree of the files is in the document of each module (generated from the files by `scripts/describe_layers.py`): [engine.md](engine.md), [session-runtime.md](session-runtime.md) and [client-connection.md](client-connection.md).

## The guard tests

`python -m pytest tests/engine/domain tests/session_runtime/domain tests/architecture/domain_guard` runs everything. Four tests keep the layout true and run on the real `domain/`:

| Test | Fails when |
|---|---|
| `test_layers.py` | an object imports one it is not allowed to, or `operations` is imported by an object |
| `test_shape.py` | a folder lacks `__init__.py` or a required section, a root file is not named after its folder, a file has two public classes, a name is on the list of generic names |
| `test_schema.py` | `llm/response` and `llm/_shared/intent` do not have exactly one value object per property of `full.schema.json` |
| `test_purity.py` | the domain imports `os`, `time`, `logging`, `random` (except `build_gesture`), a network or process module, or calls `open`, `print`, `input`, `exec`, `eval` |

Each object has its own tests under `tests/engine/domain/` and `tests/session_runtime/domain/`; the data-folder contract tests are in them.

## Not here

The runtime that builds and runs the declarations (`FlowRunner`, `ProfileRunner`, `StepCaller`, `AnswerChecker`, the tool caller...), the readers of variables and files, the sleeps and retries of a call, the session registry and the id generators, the service, the ports, the DTOs, the mappers and the adapters are `application/`, `infrastructure/` and `composition_root/` (epic T-10): [application.md](application.md).

<!-- ===== END FILE: docs/architecture/domain.md ===== -->



<!-- ===== BEGIN FILE: docs/architecture/engine.md ===== -->

# FILE: `docs/architecture/engine.md`

(Section: Architecture)

---

# The engine (`engine/`)

**What the agent IS and CAN DO** (epic T-12, [PR-006](../proposals/PR-006_engine-and-session-runtime-tree.md)). The engine is one of the three modules of the service; it works like a project of its own: it imports nothing of `session_runtime` or `client_connection`, and the others reach it only through its inbound doors.

It holds:

- **the configuration** that is loaded and can change while the service runs: the profiles, flows, steps, model sets, MCP servers, prompts, the catalog of the fields of the state and the prices; the **assembly** that checks it (`application/assembly/`), the **catalog** that holds the current snapshot and swaps it (`application/catalog/`: `ConfigurationCatalog`, `ConfigurationReloader`, `ConfigurationService`, `DefinitionsService`) and the **watcher** that reloads when the files change (`infrastructure/inbound/config_watch/`, only with `AI_AGENT_WATCH_CONFIG=1`);
- **the shared kernel** (`domain/`): the objects both sides use (the profile, flow and step declarations, the model request and its answer in a generic form, the tool, the scope, the usage records), which the runtime imports by their real names;
- **the capabilities**: the one call to one model (`ModelCallService`, `infrastructure/outbound/llm/`), the MCP client with its job follow-up (`infrastructure/outbound/mcp/`), the usage report (Langfuse), the files, the settings, the clock, the ids and the randomness;
- **its inbound doors** (`ports/inbound/`, `dtos/inbound/`, `infrastructure/inbound/session_runtime_link/`): configuration, definitions, model call, tools, usage and platform, each an abstract port implemented by the service that does the work, with an adapter that checks the call and passes it on.

The retries and the fallback models of a model call are NOT here: the engine makes ONE call to ONE named model and the runtime decides what to do when it fails.

How the doors work and what each says: [architecture.md](architecture.md), sections 3.1.1 to 3.1.8. The layer rules: [domain.md](domain.md) and [application.md](application.md).

The tree below is generated from the files (`python scripts/describe_layers.py --write`); the sentence after each file is the first sentence of its docstring.

<!-- layers:begin engine -->
```
engine/domain/
    base_objects/
        _shared/
            entities/
            errors/
                config_error.py              A file of the configuration cannot be used.
                domain_error.py              The base of every exception the domain raises.
                invalid_value.py             A value object was given a value it does not accept.
            value_objects/
                config_snapshot.py           Everything the agent is made of, read once at start: one dictionary per kind of file, as the files are (raw on purpose).
                flag.py                      The base of the value objects that are one true-or-false (`Sensitive`, `Blocking`, `ReadyToExecute`...).
                loaded.py                    What one source gave for one kind of file: the files that could be read, and why the others could not.
                non_blank_text.py            The base of the value objects that are one text that is never blank (`Summary`, `ActionId`, `ToolName`...).
                sha256_hex.py                The base of the value objects that are a SHA-256 written in hex: exactly 64 characters, each one of `0-9a-f` (lower case).
                text_list.py                 The base of the value objects that are a list of texts (`Dependencies`, `RequiredInputs`, `RequiredServers`...).
                value_enum.py                The base of the enums that are the fixed values of a schema property (`status`, `tone`, `action_type`...).
        agent_configuration/
            agent_configuration.py           Everything the configured service is made of, assembled once at start and then only read: the profiles that are fine, the flow files, the step decl...
            entities/
            errors/
                unknown_profile.py           No profile of that name is configured, or it was disabled because of a problem.
            value_objects/
                assembly_report.py           What was wrong when the agent was assembled: every problem found, by the file it is about (`ProblemKey`).
                assembly_result.py           What assembling the agent gives: the configuration (with the report of what was wrong), the hash of each profile, what each profile does to the pro...
                config_objects.py            The files of the configuration as domain objects, by name: the ones that could be built.
                configuration_change.py      What a new configuration changed against the one it replaces, by name: for the profiles, the flows, the steps, the model sets and the MCP servers,...
                configuration_snapshot.py    One configuration of the agent as the engine holds it: the number of its version (the first is 1; every swap gives a higher one), what assembling t...
                definition_kind.py           The kinds of definition the agent is made of that can be added, edited or removed while it runs: each is one file (a prompt is a text, the rest are...
                known_names.py               The names a step declaration may use that only the runtime can run: the code steps (`kind: code`) and, for each slot of an LLM step (`input`, `appl...
                problem_key.py               What a problem of the configuration is about: a kind of file and the name of the file, written `<kind>/<name>` (`profiles/special`, `flows/fast`).
                problem_kind.py              The kinds of file the configuration of the agent is made of; a problem is always about one of them.
        flow/
            flow.py                          The DECLARATION of a flow (a `flows/<name>.json`): the steps it runs in order, the rules of each place, the hooks for a run that asks the user, the...
            value_objects/
                flow_name.py                 The name of a flow: the name of its `flows/<name>.json` and the `flow` field of an answer (`identification`, `conversation`, `special`, `movement`,...
                hook_name.py                 The fixed list of names a flow file may use for what is not a step: `on_pause` (turn the missing inputs into a question) and `on_resume` (decide wh...
                pause_condition_name.py      The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a developer adds one here and in `pause_condition_holds` (the runtime...
                pause_kind.py                What a run that stopped asked the user: for information (`input`), or for a yes or a no before it runs something (`confirmation`).
                step_ref.py                  One entry of the `steps` of a flow file: which step runs at this place, and the rules of the place.
        llm/
            _shared/
                entities/
                intent/
                    intent.py                schema: intent.
                    value_objects/
                        confidence.py        schema: intent.confidence.
                        primary_intent.py    schema: intent.primary.
                        secondary_intents.py  schema: intent.secondary.
                value_objects/
                    call_details.py          What went in and out of one LLM call, and what the user asked in the message it belongs to.
                    cost.py                  An amount in US dollars: a finite number, zero or more.
                    generic_response.py      What ONE call to a model gave back, with no meaning given to it: the plain `text` of a call with no structure, or the JSON object the model answere...
                    known_models.py          The model ids the code knows, one enum per provider (the one file of the domain that holds several classes: test_shape).
                    provider.py              The providers whose models the code knows.
                    request_record.py        Immutable snapshot of a single LLM call: who asked, which step and model, the tokens, the cost.
                    response_metadata.py     What the engine knows about the call that gave a response: the model that answered, its provider, how long the call took and why the model stopped.
                    selected_model.py        One selected LLM model: immutable, comparable by value, hashable and aware of its provider.
                    supported_model.py       The registry of supported providers and their model enums, by provider name.
                    token_count.py           Accumulated token counts plus a request counter.
                    tokens_usage.py          The tokens a provider says a response used: what was sent, what came back and the total.
            request/
                request.py                   What is sent to a model in one LLM call (it was `Payload`): the model, the messages, the sampling, the format of the answer, the tools.
                max_tokens/
                    max_tokens.py            The most tokens a model may write in an answer: a whole number of one or more (the old code also let a zero through, which no provider accepts).
                    value_objects/
                message/
                    message.py               One chat message: who says it and what.
                    value_objects/
                        content.py           The text of a message: not blank.
                        role.py              Who says a message: the system (the rules), the user, the assistant (the model) or a tool (an answer of a tool).
                reasoning/
                    reasoning.py             How much a model that can think is asked to think.
                    value_objects/
                        reasoning_effort.py  How hard a model that can think is asked to think.
                response_format/
                    response_format.py       A structured answer: the model must answer with a JSON object that follows this schema.
                    value_objects/
                        json_schema.py       The JSON schema a structured answer must follow: an object, kept as it was given.
                        schema_name.py       The name the provider shows for the schema of a structured answer: not blank.
                temperature/
                    temperature.py           How random a model's answer is: a number from 0 to 1 (both included), as the code already limited it.
                    value_objects/
                tool/
                    tool.py                  What the model is told about a tool: its name, what it does, the JSON schema of its arguments, and whether the server says it changes nothing.
                    value_objects/
                        read_only.py         True when the server says the tool changes nothing (the MCP `readOnlyHint`).
                        tool_description.py  What a tool does, as shown to the model.
                        tool_name.py         The name of a tool, as its server knows it: not blank.
                        tool_parameters.py   The JSON schema of the arguments of a tool: an object (the server's own, kept as it came).
                top_p/
                    top_p.py                 The share of the likeliest words a model may choose from: a number from 0 to 1 (both included).
                    value_objects/
        mcp/
            mcp.py                           An MCP server of `mcps/*.json`: how to reach it, which of its tools may be used, and how its jobs are followed (ADR-011, ADR-018).
            entities/
                tool_failures.py             What one attempt of a step learned about its tool calls: did one end in a failure that asking again cannot fix, and which calls were made.
            helpers/
                action_outputs.py
                contract_shape.py
                read_only_check.py
            value_objects/
                job_settings.py              How a server's job answers are followed (ADR-018): the protocol that finds the jobs in an answer, the tool that reads a job and the one that cancel...
                server_name.py               The name of an MCP server: the key it has in its file of `mcps/`, and the name a profile and a plan use for it.
                tool_answer.py               What a tool call gave back: its text and whether it is an error.
                tool_call_record.py          One tool call, as the metrics and the usage report see it: the tool, how it ended, how long it took and how many tries.
                tool_limit.py                Which tools ONE level allows (a profile, a flow, a step: PR-005 section 5, T-05.13): whole servers and/or single tools.
                tool_outcome.py              How a tool call ended.
                tool_scope.py                The limits that apply to a step, one per level that is set.
                tool_wait_budget.py          How long the tool calls of one message may wait in total (the sum of their durations), and how much of it is spent.
                transport.py                 How an MCP server is reached: over the network by `sse` or `streamable_http` (they need a url), or as a program by `stdio` (it needs a command).
        model_set/
            model_set.py                     A named table of which models answer which step: `default` for the steps that say nothing, and one ordered list per step.
            entities/
            value_objects/
                fallback_list.py             The models a step may use, in order: the first answers, the next ones replace it when it is out of capacity (ADR-014).
                model_choice.py              What one level of a profile or a flow says about models (its `models`): an ordered list of model ids, or the name of a model set.
                model_price.py               What a model costs, in US dollars per million tokens: one price for what is sent and one for what is written.
                model_set_name.py            The name of a model set, as the file `model_sets/<name>.json` and a profile call it: not blank.
                price_list.py                The price of every model the service knows, by model id.
        profile/
            profile.py                       The DECLARATION of a profile (a `profiles/<name>.json`): what a client asks for.
            entities/
            errors/
                inputs_error.py              The `inputs` of a request are missing or invalid.
                profile_mismatch.py          The run waiting for the user belongs to another flow than the one of the profile asked (the API answers PROFILE_MISMATCH).
            helpers/
            value_objects/
                default_return.py            What the answer of a profile carries when the request does not say `return`: only the text to say (`text`, the default), or the whole `Response` of...
                flow_override.py             What a profile changes about ONE flow (`flows.<flow>`): the models of the whole flow, the tools it may use, and the models of single steps of it (`...
                input_needs.py               The fields of the state a client may hand to a profile in `inputs` (what an earlier profile already found, when the client chains them).
                profile_hash.py              The SHA-256 of what a profile is made of (its file without the token hash and the `tested` note, the flow it runs, the model set it names and the t...
                profile_name.py              The public name of a profile, what a client sends in `profile` and the name of its file: lower-case letters, digits and `_`, starting with a letter...
                profile_settings.py          The numbers a profile may set for itself: how many turns of history it keeps and how many MCP calls one message may make (`0` is no limit).
                step_override.py             What a profile changes about ONE step in every flow it runs (`overrides.<step>`): its models, the tools it may use, and its prompt.
                tested_on.py                 The day of the last real run of a profile (`tested`, written as `YYYY-MM-DD` by `scripts/run_profile.py`).
                token_hash.py                The SHA-256 of the token a client must send to use a profile (`token_sha256` of the file).
        prompt/
            prompt.py                        The text of a step's prompt and, when it is known, where it came from (a file under prompts/ or text written in a profile).
            entities/
            value_objects/
                prompt_override.py           What a profile may do to the prompt of one step: replace the step's prompt text, add text after it, or both.
                prompt_ref.py                Where a prompt text comes from: a file under prompts/ (`file`) or text written in the profile itself (`text`), never both.
                schema_ref.py                A schema property a step uses: the file (relative to schema/response/) and the top-level key inside it.
        settings/
            value_objects/
                history_limit.py             How many REQUESTS a session remembers (not messages: a request with no reply is still one).
                speech_rate.py               How fast the robot talks, in characters per second: a finite number above zero.
        step/
            step.py                          The DECLARATION of a step (a `step_defs/<name>.json`): what it is called, what runs it, what it reads from the state and writes back, and, for the...
            value_objects/
                answer_piece.py              One part of the answer of an LLM step: the name it has in the answer and the property of `schema/response/` it is (a file and a key in it).
                answer_pieces.py             What a step's answer is made of (`answer` of its declaration): pieces of `schema/response/` (and which of them are `required`), or one whole `schem...
                format_name.py               The name of the format of a step's answer (`format_name`): the name the provider shows for the schema, and the one the scripted tests key on.
                function_name.py             The NAME of a function the runtime provides: a code step's own function (`function`) or one of the slots of an LLM step (`functions`).
                state_field.py               The NAME of a field of the state a flow carries (`message`, `actions`, `next_step`...): what a step reads and writes.
                step_functions.py            The functions an LLM step names when a plain list of fields is not enough (`functions` of its declaration): `input` builds what the model is told,...
                step_group.py                The family a step belongs to (`group` of its declaration): the flow it was written for, or `common` for what two flows share.
                step_id.py                   The number of a step (`legacy_id` of its declaration, the old phase number): a label that stays next to the name in failures and metrics.
                step_kind.py                 What runs a step: one call to a model (`llm`), one call to a model for each planned action (`llm_per_action`), or plain code with no model and no p...
                step_name.py                 The name of a step: the name of its `step_defs/<name>.json`, the one the flows, the profiles, the metrics and the model sets use.
                step_read.py                 One field a step reads: the state field, the key the model is told it under, and whether it may be missing (no step before has to write it).
    operations/
        assembly/
            check_data_flow.py
            check_profile_references.py
            check_step_names.py
            check_tool_names.py
            configuration_changes.py
            dependent_problems.py            A file with a problem disables what uses it.
            profile_hash_book.py             The hash of each profile, worked out ONCE at start: the SHA-256 of what the profile is made of (its file without the token hash and the `tested` no...
            raise_on_errors.py
            runtime_steps.py
            schema_version_check.py          A file of the configuration says which version of its format it is written in (`schema_version`, a whole number), and only the supported ones are r...
        failure/
            classify_failure.py
            failure_kind.py                  The categories of what can go wrong in a message.
        metrics/
            cost_of_call.py
            message_cost.py
            total_by.py
engine/application/
    assembly/
        agent_assembler.py                   Builds the whole agent from the files, once, at start, and refuses what cannot work: every file into its object, the checks over objects of `operat...
        helpers/
            build_config_objects.py
            check_known_names.py
    catalog/
        candidate_assembly.py                Assembles the agent over a configuration source that is not the real one (a candidate: the real one with a definition changed in memory), with the...
        configuration_catalog.py             Holds the current configuration snapshot behind a lock; `swap` is atomic.
        configuration_reloader.py            Loads and assembles the files again and, when the result can serve, swaps it in as the next snapshot.
        configuration_service.py             The first version of the engine's configuration door: the current snapshot, its version and the reload.
        definitions_service.py               Adds, replaces and removes the definitions the agent is made of while it runs.
        overlay_config_source.py             A configuration source that is another one with ONE definition added, replaced or removed, held in memory: nothing is written.
        reload_outcome.py                    What a reload came to: its status, the version that is current after it, what changed (when it swapped), why it was refused (the names of the files...
        reload_status.py                     How a reload ended: `SWAPPED` (a new snapshot is current), `UNCHANGED` (the files gave the same agent: nothing swapped) or `REFUSED` (the files can...
    dtos/
        inbound/
            configuration/
                configuration_description_dto.py  What the engine says about its current configuration: the version, the fingerprint of the files it was read from and the names of what can run, plu...
                configuration_snapshot_dto.py  One configuration of the agent as the runtime reads it to serve a message: its version, the fingerprint of the files it came from, the configuratio...
                reload_result_dto.py         How a reload came out: `status` is `swapped`, `unchanged` or `refused`, `version` the one that is current after it, `reason` why it was refused (na...
            definitions/
                definition_dto.py            One definition of the agent as plain data: its kind (`profile`, `flow`, `step`, `model_set`, `mcp_server`, `prompt`, `state_fields` or `price_list`...
                definition_result_dto.py     What asking to add, change, remove, read or list a definition came to: `outcome` is `written`, `removed`, `found`, `listed`, `refused` (it did not...
            model_call/
                model_call_request_dto.py    ONE call to ONE named model, as plain data: the id of the model, the message and the system prompt, the intent the call serves, the name and schema...
                model_call_response_dto.py   What one call gave back, with no meaning given to it: the plain `text` or the JSON object (`raw`), the tokens and the data of the call.
                model_call_tool_dto.py       A tool the model is told about in a call: its name, what it does and the JSON schema of its parameters.
            platform/
                platform_values_dto.py       The settings the runtime reads, already read and checked by the engine (a value that was missing or wrong is the default): how many requests a sess...
            tools/
                tool_answer_dto.py           What a tool call gave back: its text and whether it is an error.
                tool_call_request_dto.py     ONE tool call: the tool, its arguments and the scope it may be called in (`limits`: one for each level that sets one, a tool is allowed when every...
                tool_definition_dto.py       A tool a server offers: its name, what it does, the JSON schema of its parameters and whether the server marks it read-only.
                tool_limit_dto.py            Which tools ONE level allows (a profile, a flow, a step): whole servers and/or single tools (`server.tool` or a bare tool name).
        outbound/
            config.py                        What an adapter that reads the configuration exchanges with the application.
            llm.py                           What an LLM adapter exchanges with the application.
            prices.py                        What an adapter that gives the prices of the models exchanges with the application.
            tools.py                         What an MCP adapter exchanges with the application.
            usage.py                         What a usage reporter receives from the application.
    mappers/
        inbound/
            configuration/
                configuration_mappers.py     What the configuration door says, from the objects of the engine: the description of a snapshot and the result of a reload, as plain data.
            model_call/
                model_call_mappers.py        The model door: a call as plain data becomes the request of the engine, and what came back becomes plain data again.
            tools/
                tool_mappers.py              The tools door: a call as plain data becomes a scope and a name, and the answers become plain data again.
        outbound/
            model/
                provider_answer_mapper.py    The generic response of what a provider answered.
            tools/
                tool_answer_mapper.py        The answer of a tool from what an MCP server returned: the text of its content items, as a `ToolAnswer`.
    ports/
        inbound/
            configuration_port.py            What the engine offers about its configuration to whoever calls it (the runtime): what is current, and a reload.
            definitions_port.py              What the engine offers to change what the agent is made of while it runs: add or replace a definition, remove one, read one and list a kind.
            model_call_port.py               What the engine offers to call a model: ONE call to ONE named model.
            platform_port.py                 What the engine offers of the platform it runs on: the clock, the ids, the random generator, the settings and the files that ship with the project.
            tool_activity_port.py            What the MCP adapter tells the step that is running while a tool is called, and what it asks it: the calls made, a failure that asking again cannot...
            tools_port.py                    What the engine offers about tools: which tools a server offers and a call of one inside a scope.
            usage_port.py                    What the engine offers to record usage: one LLM call and one tool call of a message.
        outbound/
            clock_port.py                    Time, and the wait.
            config_source_port.py            What the agent is made of: its profiles, flows, step declarations, model sets, MCP servers and prompts.
            ids_port.py                      Makes the ids the service hands out, so a test can know them.
            llm_port.py
            mcp_tools_port.py                What the agent needs from the MCP servers: which tools each one offers and a way to call one.
            random_port.py                   Where randomness comes from (the arm gestures).
            resource_port.py                 The files that ship with the project (prompts, JSON schemas, price files), read by a path relative to the project root, written with `/`.
            settings_port.py                 The settings of a run (today environment variables).
            usage_reporter_port.py           Receives every LLM call and every tool call of a message.
    services/
        clock/
            current_date_text.py             The current date and time as the system prompt says it, for example `Monday, 2026-09-21, 14:03 (UTC+02:00)` (it was `now_text` of `support/clock.py`).
        files/
            config_loader.py                 Reads everything the agent is made of, once, through the configuration source: the profiles, flows, step declarations and model sets, and the catal...
            file_existence_check.py          Every file of `schema/response/` a step names exists, is JSON, and has the key the step takes from it (the pieces of an answer, and the actions sch...
            price_list_loader.py             What every model the service knows costs (USD per 1M tokens), read from the price files of `config/` through the resource port.
            prompt_reader.py                 Reads the prompt texts at start, through the configuration source: the prompt of each step that calls a model (`step_defs/<name>.json` names a file...
        model/
            model_call_failed.py             The error of ONE call to a model, with its kind (`FailureKind`).
            model_call_service.py            ONE call to ONE model (the one the request names).
        platform/
            platform_service.py              The platform door: the clock, the ids, the random generator, the settings and the project files, each one asked of its own port.
        settings/
            agent_settings.py                Every setting the agent reads from the variables, in one place, through the settings port: how many requests a session remembers (`history_limit`),...
        tools/
            tools_service.py                 The tools door: lists the tools of a server and calls one inside the scope the request names.
        usage/
            usage_report.py                  Hands every call to the usage reporter, when there is one.
engine/infrastructure/
    inbound/
        config_watch/
            config_watch_handler.py          Compares the fingerprint of the configuration source on an interval and asks for a reload when it changed.
        session_runtime_link/
            session_runtime_link_handler.py  Declares the doors of the engine the session runtime calls (configuration, model call, tools, usage and platform) and holds each one; the doors the...
            helpers/
                require_type.py              Refuses a call to a door of the engine that was not given the request object of its operation.
            routes/
                configuration_adapter.py     The door the runtime calls to know the configuration of the engine and to reload it.
                definitions_adapter.py       The door the runtime calls to add, change, remove, read and list the definitions of the agent.
                model_call_adapter.py        The door the runtime calls to ask a model: ONE call to ONE named model, with no retry and no fallback.
                platform_adapter.py          The door the runtime calls for the clock, the ids, the random generator, the settings and the project files.
                tools_adapter.py             The door the runtime calls to list and call tools.
                usage_adapter.py             The door the runtime calls to record an LLM call or a tool call of a message.
    outbound/
        clock/
            system_clock.py                  The clock of the machine, and a real wait.
        config/
            definition_files.py              The files of the definitions that can change while the service runs, read, written and removed by kind and name: a profile, flow, step or model set...
            environment_settings.py          The environment variables of the process, read each time (a setting may change while the service runs, as it does in the tests).
            file_config_source.py            Reads the configuration from the folders of the project: `profiles/`, `flows/`, `step_defs/`, `model_sets/` (one JSON file each, a file or a folder...
            file_resources.py                The files of the project folder, by a path from its root written with `/`.
        ids/
            uuid_ids.py                      Random ids: the session id as a UUID text (as before), the others as 32 hex characters, and the 12-character id of an LLM call.
        llm/
            shared/
                providers/
                    availability.py
                    config.py                Immutable configuration of the LLM adapter: the provider keys and the endpoints.
                    routes.py
                schemas/
                    anthropic_schema.py
                tools/
                    handlers.py
                    resolver.py
                    spec.py                  A tool as the model sees it, with no SDK type: a name, a description, a JSON Schema of the arguments and the function that runs it.
            vercel/
                adapter.py                   One stateless LLM call per `ask`: the request in, a `GenericResponse` out (the text or the JSON object the model answered, its tokens and the data...
                messages.py
                models.py
                options.py
                tool_adapter.py
        mcp/
            quiet_libraries.py
            reachable_servers.py             Which of the servers of `mcps/` this client can use (T-10.12 hands it all of them, whatever their type or address): a supported transport, a URL wh...
            catalog/
                availability.py              The optional availability check of an MCP server.
                tool_catalog.py              The listing of this server failed less than FAILED_LISTING_TTL_SECONDS ago: it is not tried again yet.
            connection/
                call_result.py               What one MCP call came to: the answer dict, why it failed, how it ended.
                client_manager.py            Opens a session to a configured MCP server: `sse` or `streamable_http`.
                mcp_limits.py                How long the MCP client waits.
            execution/
                masking.py                   Keeps the personal columns of a tool answer from reaching the model provider (T-01.9, finding e).
                tool_executor.py             What the application uses for MCP: `list_tools` to offer the tools of a server and `call_tool` to run one.
            jobs/
                follow_up.py                 Follows the jobs of a tool answer to their result (ADR-018, T-07.4).
                protocol.py                  One job found in an answer: its id and, when the server gave one, the offset to read from.
                registry.py                  The job protocols that exist, by name (ADR-018).
                protocols/
                    common.py                What the Dynamics protocols share: how an answer is read.
                    dynamics_pending.py      `dynamics_pending`: the shape `dynamics_microservice` answered on 2026-11-11 (T-07.5, ADR-018).
                    dynamics_v1.py           `dynamics_v1`: the jobs contract of `dynamics_microservice` since 2026-11-11 (T-07.5, ADR-018; its `docs/api/mcp.md`).
        random/
            system_random.py                 Random numbers: seeded when a seed is given (the gestures repeat), free otherwise.
        usage/
            langfuse.py                      Sends every LLM call to Langfuse (langfuse.com) to see, per message: model, tokens (thinking included) and cost.
```
<!-- layers:end engine -->

<!-- ===== END FILE: docs/architecture/engine.md ===== -->



<!-- ===== BEGIN FILE: docs/architecture/session-runtime.md ===== -->

# FILE: `docs/architecture/session-runtime.md`

(Section: Architecture)

---

# The session runtime (`session_runtime/`)

**What the agent DOES for a session** (epic T-12, [PR-006](../proposals/PR-006_engine-and-session-runtime-tree.md)). It holds the sessions and the messages, the **selector** and the runner of a profile's flow. It reads the shared kernel of the engine (`engine/domain`) and reaches the rest of the engine only through the engine's inbound doors, from its outbound side (`ports/outbound/`, `dtos/outbound/`, `mappers/outbound/`, `infrastructure/outbound/engine_link/`).

It holds:

- **the sessions and the messages** (`application/runtime/session/`: `SessionService`, `MessageService`, `SessionRegistry`) and the domain objects of a run (`domain/base_objects/session_objects/`: the session, the pause, the flow state, the movement, the profile access, the selection);
- **the selector** (`application/selector/`): `ConfigurationSelector` reads the current configuration snapshot of the engine ONCE per message, gives the profile (`ProfileGate`) and the runner of its flow (`FlowBuilder`, `StepBuilder`, `ToolScopes`); the message keeps that snapshot to the end of its run and a question that waits for the user keeps its own;
- **the runner** (`application/runtime/`): the flows, the steps (LLM steps and code steps), the model calls with their retries and fallback models (`model/`), the tools of a step (`tools/`), the metrics, the texts said to the user and the settings the runtime reads;
- **the default response** (`domain/base_objects/default_response/`): what the steps ask a model for, read from the generic answer of the engine;
- **its inbound door for the client** (`ports/inbound/`, `dtos/inbound/`, `infrastructure/inbound/client_link/`): the session service and the admin service, and the adapters that check a call and pass it on.

The pieces of the engine it uses are ports of its own (clock, ids, random, resources, settings, prices, model, tools, usage, configuration, definitions) answered by the engine's doors; the composition root builds them (`composition_root/containers/session_runtime/`).

How a message goes through it: [architecture.md](architecture.md). The layer rules: [domain.md](domain.md) and [application.md](application.md).

The tree below is generated from the files (`python scripts/describe_layers.py --write`); the sentence after each file is the first sentence of its docstring.

<!-- layers:begin session_runtime -->
```
session_runtime/domain/
    base_objects/
        default_response/
            response.py                      What one LLM call answered, one field per property of the schema (`schema/response/general/full.schema.json`).
            action/
                action.py                    schema: $defs/action.
                value_objects/
                    action_description.py    schema: action.description.
                    action_error.py          schema: action.error.
                    action_id.py             schema: action.id.
                    action_output.py         schema: action.output.
                    action_type.py           schema: action.action_type.
                    dependencies.py          schema: action.dependencies.
                    mcp_context.py           schema: action.mcp_context.
                    mcp_parameters.py        schema: action.mcp_context.parameters.
                    mcp_server_id.py         schema: action.mcp_context.server_id.
                    mcp_tool_name.py         schema: action.mcp_context.tool_name.
                    required_inputs.py       schema: action.required_inputs.
            constraints/
                constraints.py               schema: constraints.
                value_objects/
                    language.py              schema: constraints.language.
                    length.py                schema: constraints.length.
                    output_format.py         schema: constraints.format.
                    tone.py                  schema: constraints.tone.
            helpers/
                strip_markup.py
            mcp_routing/
                mcp_routing.py               schema: mcp_routing.
                value_objects/
                    required_servers.py      schema: mcp_routing.required_servers.
            missing_information/
                missing_information.py       schema: missing_information[].
                value_objects/
                    blocking.py              schema: missing_information[].blocking.
                    missing_field.py         schema: missing_information[].field.
                    why_needed.py            schema: missing_information[].why_needed.
            next_step/
                next_step.py                 schema: next_step.
                value_objects/
                    blocking_reason.py       schema: next_step.blocking_reason.
                    next_step_status.py      schema: next_step.status.
                    ready_to_execute.py      schema: next_step.ready_to_execute.
                    recommended_action.py    schema: next_step.recommended_action.
                    requested_user_input.py  schema: next_step.requested_user_input.
                    retry_action_id.py       schema: next_step.retry_action_id.
            safety_and_validation/
                safety_and_validation.py     schema: safety_and_validation.
                value_objects/
                    requires_confirmation.py  schema: safety_and_validation.requires_confirmation.
                    sensitive.py             schema: safety_and_validation.sensitive.
            task_category/
                task_category.py             schema: task_category.
                value_objects/
                    task_complexity.py       schema: task_category.complexity.
                    task_domain.py           schema: task_category.domain.
                    task_type.py             schema: task_category.type.
            user_goal/
                user_goal.py                 schema: user_goal.
                value_objects/
                    expected_outcome.py      schema: user_goal.expected_outcome.
                    summary.py               schema: user_goal.summary.
        session_objects/
            flow_run/
                entities/
                    action_results.py        What the actions of one run have settled so far: the output of each that worked and why each that did not work failed, by action id.
                    expression_flow_state.py  The state of the expression flow: the exchange (`message` is what the user said, `reply` what the robot answers), the emotion found in it and the m...
                    flow_result.py           What a flow returns for a message: the reply for the user, the run that is still waiting for them (if any) and, for the movement and expression flo...
                    flow_state.py            What the steps of a flow read and write while ONE message travels through it, with the rules that belong to it alone: take the parts of a response,...
                    motion_flow_state.py     The state of the movement flow: everything of the shared state (the triage of `identification` filled it), plus the movement sequence.
                    paused_run.py            Everything needed to continue where a flow stopped to ask the user, without planning again: the state, the step that left the flow waiting, what wa...
                helpers/
                    new_state.py
                    result_builders.py
                value_objects/
                    answer_check.py          The verdict on a reply to a question the assistant asked: what it is, the answer it holds (for `answered`) and what to say when it is not one.
                    built_flow.py            A flow declaration with the steps it runs, ready: the `RunnableStep` of each place, in order.
                    check_verdict.py         What the next message of the user is, when a run is waiting for an answer: the answer, a yes, a no, something that is not an answer, or a request t...
                    runnable_step.py         One position of a flow, ready to run: what it is called, the function that does its work on the shared state, the condition after which the flow st...
            movement/
                movement.py                  One arm movement of a sequence: which arm, how many degrees, and in which direction.
                entities/
                value_objects/
                    arm.py                   The arms the robot has.
                    direction.py             The two ways an arm turns.
                    emotion.py               The emotion a gesture expresses: the eight values of `schema/response/expression/emotion.schema.json`.
                    gesture.py               The arm movements that go with a spoken reply, in order, each with the pause before it (`pause_seconds`).
                    intensity.py             How strong an emotion is: a whole number from 1 (barely there) to 5 (very strong), the enum of `schema/response/expression/intensity.schema.json`.
                    movement_limits.py       How much the robot may be asked to move in one go.
            profile_access/
                helpers/
                    decide_access.py
                value_objects/
                    access_decision.py       Whether a request may run the profile it asked for: allowed (no reason), or refused with the reason that goes to the log.
                    access_reason.py         Why a request was refused a profile.
            session/
                session.py                   One started session: who it belongs to, the last requests it remembers and, when a run stopped to ask the user something, the question it waits for.
                entities/
                    history.py               What a session remembers: one HistoryEntry per request, oldest first.
                    session_metrics.py       The records of the calls made while a session runs, in order: one RequestRecord per LLM call and one ToolCallRecord per MCP tool call.
                errors/
                    session_not_found.py     No started session has that id (the service was restarted, or the id is wrong).
                value_objects/
                    history_entry.py         What a session remembers of ONE request: the words of the user, the reply that was sent and, when the run had one, the structured Response.
                    pause.py                 A question a session is waiting an answer to: the run that stopped, the id of the question and the profile that asked it.
                    pause_id.py              The id of a question the service is waiting an answer to: the answer must carry it back, so a late or foreign answer is not taken for the right one.
                    pause_refusal.py         Why a message that carries a `pause_id` cannot answer the waiting question.
                    pause_resolution.py      What a message does to the question that is waiting: it answers it (`run` is the run to resume), it throws it away (`discarded`), it is refused (`r...
                    selection.py             What a message was given: the profile it runs and the version of the configuration snapshot that profile (with its flow, steps, models and tools) c...
                    session_id.py            The id of a started session, as the client holds it.
                    session_name.py          The name of the chat a session belongs to: it groups the messages of one chat in the cost tracker.
            tool_call/
                value_objects/
                    direct_call.py           The call an action describes: the tool and its arguments, as the plan wrote them.
            user/
                user.py                      Who is talking to the robot: a username and, when the client gave one, an email address.
                value_objects/
                    email.py                 The email address of a user, when the client gave one.
                    username.py              The name a user starts a session with.
    operations/
        failure/
            agent_failure.py                 A step could not be completed.
            apology.py
            retry_rules.py
        flow/
            emotion_result.py
            load_from_response.py
            motion_plan_result.py
            pause_conditions.py
            plain_apply.py                   What a step does with its answer when its declaration lists the fields it writes and names no `apply` function: each field is copied from the answe...
            plain_input.py                   What a step is told when its declaration lists the fields it reads and names no `input` function: each field of the state, under the key the declar...
        gesture/
            build_gesture.py                 The shape of the randomness of one emotion (ranges, not recipes).
            gesture_seconds.py
        inputs/
            inputs_reader.py                 What a client sends in `inputs`: fields of the state (the `Response` of an earlier profile, or a field such as the `reply` a gesture is made for).
        models/
            model_chooser.py                 Which models answer a step of a flow for one profile, as an ordered list: the first answers, the next ones are tried when it is out of capacity (AD...
            resolve_models.py
        movement/
            refusal_texts.py
            refuse_movements.py
        prompting/
            build_system_prompt.py
            clarification_prompt.py          The prompt the runtime runs itself when a flow must pause: it turns the missing inputs into a short message for the user.
            model_input_text.py              The text a step tells a model (Q13-4 A, ADR-021): a text is sent as it is; anything else is the JSON of its plain data.
session_runtime/application/
    dtos/
        inbound/
            base/
                base_request_dto.py          What every request of the HTTP layer carries.
                base_response_dto.py         What every answer of the service carries: whether it worked, a technical message, an error code and the correlation id.
            configuration/
                admin_answer_dto.py          The answer to a request of the admin door: whether it was done, a message, the error code when it was not (`INVALID_DEFINITION`, `DEFINITION_NOT_FO...
                definition_content_dto.py    The body of a request to add or replace a definition: its content, a JSON object (or, for a prompt, the text).
            end_session/
                end_session_request_dto.py
                end_session_response_dto.py
            message/
                message_received_request_dto.py
                message_received_response_dto.py
            start_session/
                start_session_request_dto.py
                start_session_response_dto.py
        outbound/
            configuration/
                configuration_snapshot_dto.py  One configuration of the agent as the runtime holds it to serve a message: its version, the configuration (profiles, flows, steps, model sets and p...
                reload_result_dto.py         How a reload of the configuration came out, as the runtime holds it: `swapped`, `unchanged` or `refused`, the version that is current after it, why...
            definitions/
                definition_dto.py            One definition of the agent as the runtime sends it to the engine: its kind, its name and its content (a JSON object, or the text of a prompt).
                definition_result_dto.py     What the engine answered to a request about a definition: whether it was accepted, how it came out (`written`, `removed`, `found`, `listed`, `refus...
            model/
                model_answer_dto.py          What one call gave back, as the runtime receives it: the plain `text` or the JSON object (`raw`), the tokens and the data of the call.
                model_request_dto.py         ONE call to ONE named model, as the runtime sends it: the id of the model, the message and the system prompt, the intent the call serves, the name...
                model_tool_dto.py            A tool the model is told about in a call: its name, what it does, the JSON schema of its parameters and whether its server marks it read-only.
            platform/
                platform_values_dto.py       The settings the runtime reads, as the runtime holds them: how many requests a session remembers, the tries and the wait between them, how fast the...
    mappers/
        inbound/
            message/
                message_response_mapper.py
        outbound/
            configuration/
                configuration_snapshot_mapper.py  The snapshot of the engine as the runtime holds it.
                reload_result_mapper.py      The result of a reload as the runtime holds it, from what the engine's door says.
            definitions/
                definition_mappers.py        The definitions the runtime sends to the engine and what comes back, as the runtime's own plain data.
            model/
                default_response_mapper.py   The default `Response` of the runtime from the generic response of the engine.
                model_link_mappers.py        The two ends of the model link: the runtime's request as the engine's call, and the engine's answer as the runtime's own.
                model_request_mapper.py      The call of a step as plain data, from the request the runtime built.
            platform/
                platform_values_mapper.py    The settings of the platform as the runtime holds them, from what the engine's door says.
            tools/
                tool_link_mappers.py         The two ends of the tools link: a call of the runtime as the engine's plain data, and what the engine answers as the shared kernel.
    ports/
        inbound/
            configuration_admin_port.py      What the client calls to change what the agent is made of while it runs (the admin door): add or replace a definition, remove one, read one, list a...
            session_port.py                  What the HTTP layer calls: the three operations of a session and whether the service can attempt a message.
        outbound/
            clock_port.py                    Time, and the wait, as the runtime needs them.
            configuration_port.py            What the runtime asks the engine for the configuration of the agent: the current snapshot, and a way to keep one while a run or a pause refers to it.
            definitions_port.py              What the runtime asks of the engine to change what the agent is made of while it runs: add or replace a definition, remove one, read one, list a kind.
            ids_port.py                      Makes the ids the runtime hands out, so a test can know them.
            model_port.py                    What the runtime asks of the engine to call a model: ONE call to ONE named model.
            prices_port.py                   What the models the service knows cost (USD per 1M tokens), as the runtime reads them for the metrics of a message: read again on every message, be...
            random_port.py                   Where the randomness of the runtime comes from (the arm gestures).
            resource_port.py                 The files that ship with the project that the runtime reads (the system prompt files), by a path relative to the project root written with `/`.
            settings_port.py                 The settings the runtime reads.
            tools_port.py                    What the runtime asks of the engine about tools: which tools each server offers and a way to call one inside a scope.
            usage_port.py                    What the runtime hands to the engine to record usage: one LLM call and one tool call of a message.
    runtime/
        configuration/
            configuration_admin_service.py   The admin door of the runtime: it forwards each request to the engine (the definitions and the reload) and gives the answer with the error code the...
        flow/
            answer_checker.py                The user replied to a question of the assistant.
            clarifier.py                     When a flow must pause, turns what the user must give (`FlowState.items_to_ask`) into one short, clear message for them.
            flow_runner.py                   Runs one flow: the steps in order, stopping to ask the user when a step leaves the flow waiting, and resuming from the step that waited when the ne...
            pause_maker.py                   When a step leaves the flow waiting, makes the run that is kept for the next message: the state, the step that must run again, what was asked (info...
            resume_handler.py                The next message of the user while a run waits for an answer.
            step_attempts.py                 Runs a step again while its answer says `retry` or `error`, up to `AI_AGENT_MAX_ATTEMPTS` runs in all, when the place of the step in the flow asks...
            helpers/
                resolve_waiting_question.py
        llm/
            call_recorder.py                 After an answer, the record of the call in the metrics of the message: the step, the model that answered, the tokens, the cost, the duration and th...
            recording_model_caller.py        A call to a model that is written down: it asks the `ModelCaller` and, when a model answers, records the call in the metrics of the message (the st...
            request_builder.py               The ONE place a `Request` is built (D10): the steps and the clarification both come here, so the sampling and the system prompt scheme are the same...
            step_caller.py                   The call of ONE step: the models of the step in this flow, the request, the call.
            system_prompt_builder.py         The SYSTEM message of a step: the generic rules, what the robot can do, the current date and time, then the prompt of the step (replaced or added t...
            schemas/
                answer_schema.py             The JSON schema of the whole answer a step must give, built from the pieces of `schema/response/` its declaration names (or from the actions schema).
                schema_loader.py             A file of `schema/response/` through the resource port, read once.
        messages/
            messages.py                      The fixed sentences the user, a model or a client hears from the application.
            helpers/
                failure_answers.py
        metrics/
            message_metrics.py               The records of ONE message: one `RequestRecord` per LLM call (with the profile, flow, step, model, client, tokens, cost and the hash of the profile...
            helpers/
                log_llm_call.py
                reported_texts.py
        model/
            fallback_caller.py               The next models of the list of a step, once each and in order, ONLY after the chosen model was out of capacity (429, any 5xx, a timeout, no connect...
            model_answer.py                  What a call to a model came to: the response, the model that really answered (the chosen one, or a fallback model) and when the call started and en...
            model_caller.py                  The call of ONE step to a model with everything around it: the retries of the chosen model, then the fallback models after a lack of capacity, and...
            parsed_answer.py                 What one successful attempt gave: the default `Response` the runtime read and the generic response of the engine it was read from.
            retry_wait.py                    Waits before the next try of an LLM call.
            retrying_caller.py               Asks ONE model, again after a failure that can get better: up to `AI_AGENT_MAX_ATTEMPTS` tries in all, waiting a little after a lack of capacity.
        profile/
            profile_runner.py                Runs one message through the flow of ONE profile.
        session/
            message_service.py               One message of a session, from the request to the answer: the request must be valid, the session must exist, the profile must be allowed, the waiti...
            session_registry.py              The started sessions, in memory (lost when the service restarts).
            session_service.py               What the HTTP layer calls: start and end a session, send a message, and whether the service can attempt one.
        settings/
            runtime_settings.py              Every setting the runtime reads, through its settings port: how many requests a session remembers (`history_limit`), the tries and the wait between...
        steps/
            code/
                action_asker.py              One call to a model for ONE action: it is told the action and what its step adds (`{"action": ..., **extra}`, written by `ModelInputText`) and it a...
                action_executor.py           Runs the planned actions in dependency order, one call each.
                code_step_context.py         Everything a code step may need to run, given by the flow builder: the caller of the models, the servers the step may use and the tools port it see...
                gesture_builder.py           Makes the arm gesture that goes with a spoken reply, from the emotion the reader found.
                mcp_action.py                An action that calls a tool.
                motion_validator.py          Checks that the movement sequence the planner wrote can be done.
                operator_attempts.py         The MCP operator asked again while it gives nothing, up to `AI_AGENT_MAX_ATTEMPTS` times.
                tool_caller.py               The fast flow (ADR-019, T-08.5): calls, in code, the tool the tool selector chose and keeps its answer as the output of the action.
                tool_result_cleaner.py       The raw result of a tool is cleaned before other actions use it.
                helpers/
                    code_steps.py
            helpers/
                named_functions.py
            runtime_prompts/
                answer_checker_prompt.py     The prompt the runtime runs itself when the user replied to a question of the assistant: was it the answer, a yes or a no, a reply that does not an...
        tools/
            context_tool_activity.py         What the MCP adapter tells the step that is running, kept in two context variables (D8).
            direct_tool_call.py              A tool call whose tool and arguments are already decided is made by code, not by a model that rewrites the answer (ADR-019, T-08.3).
            scoped_tools.py                  The tools port a step sees: only the tools its scope allows.
            tool_servers.py                  The MCP servers a step may use and how they are shown to the model (it was `mcp_servers.py`).
            tool_wait_limit.py
            wait_budget_holder.py            The budget of one message, shared by the threads that call tools: the domain budget is immutable, so a lock guards the one that is current.
    selector/
        configuration_selector.py            Gives a message what it needs from a configuration snapshot of the engine: which profile it may run (`ProfileGate`) and the runner of that profile'...
        flow_builder.py                      Builds, for ONE message, the runner of the flow a profile runs: the models of the profile for each step, the tools each step may use (every level t...
        profile_gate.py                      Which profile a request may run: the one it names, or `default` when it names none (no token needed), if its token is right (`decide_access` of the...
        state_inputs.py                      What a new run starts with besides the user's message: the fields the profile fills itself (`initial_state` of its file, Q13-7 A: it was checked an...
        step_builder.py                      A domain `Step` turned into what a flow runs.
        tool_scopes.py                       The tools a step of a flow may use for one profile (PR-005 section 5, T-05.13): those that EVERY level that is set allows.
session_runtime/infrastructure/
    inbound/
        client_link/
            client_link_handler.py           Declares the doors of the session runtime the client calls: the session door, and the admin door only when the admin routes are on.
            helpers/
                require_type.py              Refuses a call to a door of the session runtime that was not given the request object of its operation.
            routes/
                configuration_admin_adapter.py  The door the client calls to change the definitions of the agent while it runs.
                session_adapter.py           The door the client calls to start a session, end it, send it a message and know whether the service can attempt one.
    outbound/
        engine_link/
            clock_adapter.py                 The runtime's clock, asked of the engine's platform door.
            configuration_adapter.py         The runtime's configuration port, answered by the engine's configuration door: it asks and maps the snapshot.
            definitions_adapter.py           The runtime's definitions port, answered by the engine's definitions door: it maps the call and the answer and holds no other logic.
            ids_adapter.py                   The ids of the runtime, asked of the engine's platform door.
            model_adapter.py                 The runtime's model port, answered by the engine's model door: it maps the request, makes the one call and maps the answer.
            prices_adapter.py                The prices of the models, asked of the engine's platform door on every call.
            random_adapter.py                The randomness of the runtime, asked of the engine's platform door.
            resource_adapter.py              The project files the runtime reads, asked of the engine's platform door.
            settings_adapter.py              The settings of the runtime, asked of the engine's platform door and given as the runtime's own plain data, read again on every call.
            tools_adapter.py                 The runtime's tools port, answered by the engine's tools door: it maps the call (with the limits of its scope), calls the door and maps the answer.
            usage_adapter.py                 The runtime's usage port, answered by the engine's usage door.
```
<!-- layers:end session_runtime -->

<!-- ===== END FILE: docs/architecture/session-runtime.md ===== -->



<!-- ===== BEGIN FILE: docs/api/api.md ===== -->

# FILE: `docs/api/api.md`

(Section: API)

---

# HTTP API of the service

ai-agent answers over HTTP on port `7998` (`HTTP_ADDR`). Only **Orchestrator** (`orchestrator_microservice`) calls it, once per utterance. Everything below was checked against `client_connection/infrastructure/inbound/rest/` (`routes/session_routes.py`, `routes/health_routes.py`, `routes/admin_routes.py`, `response/envelope.py`, `response/session_answers.py`) and `contracts.api.microservices.ai_agent.session`. Swagger UI is served at `/docs`.

The service **decides and answers**; it never controls hardware (see [ADR-002](../decisions/ADR-002-agent-decides-orchestrator-acts.md)). It is not an MCP server: it is an MCP **client** (see [architecture](../architecture/architecture.md), section 10).

## Routes

| Method and path | Purpose | State |
|---|---|---|
| `POST /session/start` | Create a session (`username`, optional `email`, optional `session_name`) and get a `session_id` | Built |
| `POST /session/message` | Send `session_id` + `message` (+ `speak_movements`, default `true`; + `profile`, `token`, `inputs`, `return`, `pause_id`, `client`, see below) and get the answer | Built |
| `POST /session/end` | End the session | Built |
| `GET /health` | Liveness; calls no LLM | Built |
| `GET /available` | Whether a provider key or `OLLAMA_URL` is configured; calls no LLM, so it cannot tell if a key is valid. Its answer does not depend on the MCP servers; `AI_AGENT_CHECK_MCP_<NAME>=1` only makes it log (see [monitoring](../operations/monitoring.md)) | Built |
| `GET /docs` | Swagger UI | Built |
| `PUT`, `GET`, `DELETE /admin/definitions/{kind}/{name}`, `GET /admin/definitions/{kind}`, `POST /admin/reload` | The admin door (T-12.20): add, replace, read and remove a definition of the agent while it runs, list a kind, load the files again. **They exist only when `AI_AGENT_ADMIN_TOKEN` is set**; see [Admin routes](#admin-routes) | Built |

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

`/session/start` takes **no** profile. A body with none of these fields gets exactly the answer it always got, and runs `default`.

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
| `output` | The `Response` of the run as JSON, in the shape of the sections of an LLM answer (`intent`, `user_goal`, `task_category`, `actions`, ...), **without** `tokens_usage` and `raw`. Only when `return` is `full` (or the profile's default is) and the run has a `user_goal`; send it back as `inputs` |
| `pause_id` | Only when `awaiting_user_input` is `true` and the request named a profile or a `pause_id`: send it back with the answer |
| `discarded_pause` | `true` only when a question that was waiting was dropped because this message had a profile and no `pause_id` |

**Errors** (`success: false`, status `error`, the transport status is 200 like every error of this route; read `data.error_code`):

| `error_code` | When | Notes |
|---|---|---|
| `INVALID_PROFILE` | the profile does not exist, is disabled, or its token is missing or wrong | **One generic answer for all of these**: the message never says which, so a client cannot find out which profiles exist. The reason is only in the service's log. Profiles are never listed |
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

Registered **only when `AI_AGENT_ADMIN_TOKEN` is set** (T-12.20); without it these paths answer `404` and are not in `/openapi.json`. Every call needs `Authorization: Bearer <token>`; a missing or wrong token (or another scheme) is a `401` with an error envelope. The token is compared in constant time and is never logged or answered. The admin routes use the same envelope as the others (`status` is `success` or `error`; both answer HTTP `200` except `401` and an internal failure `500`).

`{kind}` is one of `profile`, `flow`, `step`, `model_set`, `mcp_server`, `prompt`, `state_fields`, `price_list`. A definition is a file: a JSON object (a prompt is a text). `{name}` is the name of the file without `.json` (letters, digits, `_`, `-`, up to 64, not starting with `_` or `-`), the name of the server for `mcp_server`, the path under `prompts/` for a prompt (`prompts/7_drawf_writter.txt`), `state_fields` for the catalog of the fields and `gemini_models` or `other_models` for a price list.

| Call | Does | `data` |
|---|---|---|
| `PUT /admin/definitions/{kind}/{name}` with `{"content": ...}` | Adds or replaces a definition | `success`, `message`, `error_code`, `version` (the configuration after it), `problems` |
| `DELETE /admin/definitions/{kind}/{name}` | Removes it | the same |
| `GET /admin/definitions/{kind}/{name}` | Reads it as it is stored | the same, with `content` |
| `GET /admin/definitions/{kind}` | Lists the names of a kind | the same, with `names` |
| `POST /admin/reload` | Loads the files again | `success`, `status` (`swapped`, `unchanged` or `refused`), `version`, `error_code` |

A change is **assembled in memory with the same checks as the start before any file is written**: it is accepted only if it brings no problem the current configuration does not have, the definition itself has none and `default` can still run. One that does not validate changes nothing and answers `status: error`, `error_code: INVALID_DEFINITION` and `problems` (what is wrong, by file). So a profile cannot be removed while it is `default`, a flow while a profile runs it, a step while a flow lists it, a model set while a profile uses it, a prompt while a step reads it, an MCP server while a profile names its tools. The next message that starts after a change is served by the new configuration; a message that is running, and a question that waits for the user, keep the one they began with. The price list is checked as a price list and is read again on every message.

Error codes of the admin routes: `INVALID_DEFINITION` (it does not validate, or the name or the body is not allowed), `DEFINITION_NOT_FOUND` (no such definition to read or remove), `UNKNOWN_KIND`, `RELOAD_REFUSED` (the files cannot be used: the current configuration stays). A definition lives in its file: see the limit on a restart in [deployment](../deployment/deployment.md).

## Authentication

The session routes have none in this service: it is called inside the robot workspace by Orchestrator only. The admin routes, when they exist, need the admin token above. See [security](../security/security.md).

<!-- ===== END FILE: docs/api/api.md ===== -->



<!-- ===== BEGIN FILE: docs/api/web-chat-integration.md ===== -->

# FILE: `docs/api/web-chat-integration.md`

(Section: API)

---

# Integrating the ai-agent into a web chat

Audience: a developer (or a Claude session) working in **another project**, a web with a built-in chat, that must send the user's messages to `ai-agent` and show its answers. It combines the API reference ([api.md](api.md)) with how to use the service from a web chat, and it describes **every field of every route**, so you can decide what to use and what to ignore. If the two documents disagree, `api.md` wins.

Written 2026-11-10 from `api.md`, `client_connection/infrastructure/inbound/rest/` (the layout of 2026-11-26; at the time of writing the routes were in `infrastructure/inbound/http/fastapi.py`), `session_runtime/application/dtos/inbound/message/message_received_request_dto.py`, `session_runtime/application/dtos/inbound/base/base_request_dto.py`, the vendored `contracts` wheel (`contracts.api.microservices.ai_agent.*`), `schema/response/general/full.schema.json` and `profiles/README.md`. Nothing here was run against a web client: the examples are checked against the code, not against a live call.

Contents: 1 What the service is · 2 Constraints · 3 The flow · 4 Conventions common to every call · 5 Routes (`start`, `message`, `end`, `health`, `available`) · 6 Profiles · 7 Chaining profiles and `output` · 8 Questions the agent asks · 9 Errors · 10 Backend example · 11 Checklist · 12 Known gaps

## 1. What the service is, and what a web chat does with it

- ai-agent is the "mind" of the robot: it receives what the user said and returns **a text to say** (`data.response`). It never controls hardware: the robot's arm movements are returned as data (`directives`) for another service (Orchestrator) to act on.
- A web chat only needs **three routes**: `POST /session/start`, `POST /session/message`, `POST /session/end`. The robot fields (`directives`, `gesture`, `speak_movements`) and the `movement` and `gesture` profiles are documented below so you know what they are, but a web chat ignores them.
- Port `7998` (`HTTP_ADDR`). Swagger UI at `/docs`. `GET /health` and `GET /available` are for monitoring; neither calls an LLM.

## 2. Read this before writing any code (constraints)

| Fact | Consequence for the web |
|---|---|
| **No authentication** in the service | Never expose it to the internet. The web's **backend** calls it; the browser never does |
| **No CORS** is configured (no CORS middleware in the code) | A browser cannot call it directly anyway. Put a proxy route in the web's backend (`/api/chat/...`) |
| Sessions live **in process memory**, no expiry, lost on restart | One session per chat conversation; be ready to recreate it (section 9) |
| One request = several LLM calls, one after another | Slow: expect several seconds up to tens of seconds. Use a long timeout (60 s or more) and show a "typing" state. There is **no streaming** |
| A failed message still answers **HTTP 200** (`status: "error"`) | Always read `status` and `data.success` / `data.error_code`, not only the HTTP status. Only a malformed body (**422**) and an unexpected crash (**500**) use another HTTP status (section 4.3) |
| The profile token is a check against a mistake, **not access control** | Keep it in the backend's secrets; the web's own login is what protects customer data |
| Data goes to the LLM providers and to Langfuse (when configured). The `dynamics` profile can reach Business Central customer data (personal columns masked first) | Decide which web users may reach it (section 6) |

## 3. The flow in one picture

```text
Browser  --(chat text)-->  Web backend  --POST /session/start-->    ai-agent   (once per conversation)
                                        <--session_id--
Browser  --(chat text)-->  Web backend  --POST /session/message-->  ai-agent   (every user message)
                                        <--data.response--
Browser  <--(answer)-----  Web backend
Browser  --(chat closed)-> Web backend  --POST /session/end-->      ai-agent
```

The web backend keeps the map `conversation id -> session_id`.

## 4. Conventions common to every call

### 4.1 Fields every request body carries (all three `/session/*` routes)

These come from the base request (`BaseRequestDTO`). **Unknown fields are rejected** (`extra="forbid"`, a 422): send only the fields documented here.

| Field | Type | Required | What it is and what it is used for |
|---|---|---|---|
| `user_id` | string, 3 to 128 characters | **Yes** | Who is talking. Use the web user's **stable** id (not an email that can change, nothing secret). It travels with the request through the service and is not checked against anything. Shorter than 3 or longer than 128 characters is a 422 |
| `request_id` | UUID string | No | An id for this one request. If you leave it out the service makes one. It names the message in the metrics, so send your own only if you want to match the call with your own logs |
| `correlation_id` | string | No | A tracing id to follow one user action across services. If you leave it out the service uses the one of the incoming trace headers. Useful when the web already has a request id per page action |
| `metadata` | object (any JSON) | No | Free data of the caller, carried with the request. **The service does not use it to decide anything**; leave it out unless you want it in the trace |
| `timestamp` | ISO 8601 date-time | No | When the caller built the request. Defaults to now (UTC). Leave it out |

### 4.2 The envelope of every answer

Every answer (from every route, including health) is:

```json
{ "action": "message_received", "status": "success", "status_code": 200, "message": "...", "data": { }, "timestamp": 1743850800.0 }
```

| Field | What it is |
|---|---|
| `action` | Which route answered: `start_session`, `end_session`, `message_received`, `health`, `check_availability` |
| `status` | `success`, or `error` when the request was understood but could not be carried out (or crashed). Show the user nothing from here |
| `status_code` | The same number as the HTTP status: `200` for success **and** for a handled failure of a message; `500` for a crash |
| `message` | A short technical text for logs. **Not for the user** |
| `data` | The useful part: the fields of each route below. `null` on a crash |
| `timestamp` | Seconds since 1970 (float) at which the answer was built |

### 4.3 HTTP status codes

| HTTP | When | Body |
|---|---|---|
| `200` | The request was valid. A message that could not be processed (`data.success: false`) is also `200`, with `status: "error"` | The envelope |
| `422` | The body does not match the model: a missing required field, a field of the wrong type, a value too long, an **unknown field**, `return` not `text` or `full` | FastAPI's own `{"detail": [...]}`, **not** the envelope. It is a bug in your request, not something to retry |
| `500` | An exception that was not handled | The envelope with `status: "error"`, `status_code: 500`, `data: null` and the error text in `message` |

## 5. Routes

| Method and path | Purpose | Use in a web chat |
|---|---|---|
| `POST /session/start` | Create a session and get its `session_id` | Once per conversation |
| `POST /session/message` | Send one user message and get the answer | Every user message |
| `POST /session/end` | End the session and free its memory | When the chat closes |
| `GET /health` | Liveness (is the process up) | Monitoring |
| `GET /available` | Is a model provider configured | Monitoring |
| `GET /docs` | Swagger UI (interactive description of the routes) | For developers |

### 5.1 `POST /session/start`

Creates a conversation. Body (the fields of 4.1 plus):

| Field | Type | Required | What it is and what it is used for |
|---|---|---|---|
| `username` | string | **Yes** | The person's display name. It is only stored with the session (in memory); no prompt, decision or trace reads it today |
| `email` | string | No | The person's email. Stored with the session like `username`; not validated and not used for anything today. Leave it out if you do not need it |
| `session_name` | string | No | The **title of the chat**, like the title of a chat in an online assistant. Its messages are grouped under that title in Langfuse. Blank text counts as none |

There is **no `profile` here**: the profile is chosen per message.

```json
{ "user_id": "web-user-123", "username": "Maria Lopez", "email": "maria@example.com", "session_name": "Chat 2026-11-10" }
```

Answer `data`:

| Field | Meaning |
|---|---|
| `success` | `true` when the session was created |
| `session_id` | **Keep it.** The id (a UUID string) to send with every message and with `end` |
| `message` | Technical text for logs (or `null`) |
| `error_code` | A code when `success` is `false`, otherwise `null` |

```json
{ "action": "start_session", "status": "success", "status_code": 200, "message": "Session started successfully.",
  "data": { "success": true, "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890", "message": null, "error_code": null }, "timestamp": 1743850800.0 }
```

### 5.2 `POST /session/message`

Sends one message of the user and returns the answer. It is the slow route (several LLM calls).

#### Request

Fields of 4.1 plus:

| Field | Type | Required | What it is and what it is used for | In a web chat |
|---|---|---|---|---|
| `session_id` | string | **Yes** | The id `start` returned. Unknown (service restarted, or already ended) gives `SESSION_NOT_FOUND` | Always |
| `message` | string | **Yes** | The text the user wrote, as typed. Do not add instructions or system text to it; the service already builds its own prompts and keeps the history of the session | Always |
| `profile` | string, max 64 | No | **Which recipe runs this message** (section 6). Leave it out: the `default` profile runs and needs no token. Naming a profile needs its `token` | Only to reach `dynamics` (or `special`) |
| `token` | string, max 256 | Required with any profile except `default` | The profile's secret, in plain text (the service hashes it and compares with the SHA-256 stored in the profile). A wrong or missing token, an unknown profile and a disabled profile all give the **same** `INVALID_PROFILE` answer. Never logged by the service; never log it yourself | Only with `profile`, from backend secrets |
| `client` | string, max 64 | No | A **name for the metrics** (which application is calling), e.g. `web-chat`. Written on every LLM call record and in Langfuse tags. Trust-based: nothing checks it | Yes, send `web-chat` |
| `pause_id` | string, max 64 | Only to answer a question | The id of the question this message answers, as the previous answer returned it in `data.pause_id` (section 8) | Only after a question |
| `return` | `"text"` or `"full"` | No | What the answer carries. `text`: only the speech (`response`). `full`: also `output`, the classification and plan of the run (section 7). Leave it out to get the profile's own default (`full` for `identification`, `text` for all the others). Any other value is a 422 | Leave out |
| `inputs` | object | Only for a profile that requires it | **Data a previous profile already found**, so this profile does not repeat that work (chaining, section 7). Never instructions: each field is read with the same code and checks as a model answer. Ignored when the message answers a question. A field the profile does not accept gives `INVALID_INPUT`; a missing required one gives `MISSING_INPUT` | Leave out |
| `speak_movements` | boolean, default `true` | No | A **robot** setting: whether the movement flow also words a short spoken line ("Turning my left arm 90 degrees") besides moving. Only matters for the `movement` profile | Leave out |

Minimal body (profile `default`, no token, no tools):

```json
{ "user_id": "web-user-123", "session_id": "a1b2c3d4-...", "message": "Hola, ¿qué puedes hacer?" }
```

Body that asks for a profile:

```json
{ "user_id": "web-user-123", "session_id": "a1b2c3d4-...", "message": "¿Qué pedidos abiertos tiene el cliente C00123?",
  "profile": "dynamics", "token": "<secret kept in the backend>", "client": "web-chat" }
```

#### Answer `data`

Fields that are **always** present:

| Field | Type | Meaning | In a web chat |
|---|---|---|---|
| `success` | boolean | `false` when the message could not be processed: unknown session, refused profile, bad input, LLM or tool failure. The envelope `status` is then `error` | Check it first |
| `response` | string | **The text to show the user.** Always speakable: it is an apology when `success` is `false`; a refusal or a question is also here. Empty only for a `movement` run that goes ahead with `speak_movements` off, or for a profile that has no text (`identification`) | **Show it** |
| `message` | string or null | The technical reason of a failure | Log it; **never show it** |
| `error_code` | string or null | A code that says which failure (section 9). `null` on success | Branch on it |
| `directives` | list | The arm movements to run, in order: each `{arm, degrees, direction, pause_seconds}`. See below | Ignore |
| `awaiting_user_input` | boolean | `true` when `response` is a **question**: the user's next message is its answer (section 8) | Handle it |
| `flow` | string or null | Which flow answered: `identification` (the triage), `conversation` (a plain reply), `special` (planning and tools), `movement` or `expression`. `null` when no flow ran (an early failure) | Logs |
| `gesture` | boolean | `true` when `directives` are an expressive gesture that goes with the reply, not movements the user asked for | Ignore |

Fields that appear **only when they apply**:

| Field | Appears when | Meaning |
|---|---|---|
| `profile` | The request named a profile | The profile that ran (an echo, useful for logs) |
| `output` | `return` is `full` (or the profile's default is) and the run has a `user_goal` | The classification and plan of the run as JSON (section 7). You can send it back as `inputs` to another profile |
| `pause_id` | `awaiting_user_input` is `true` and the request named a profile or a `pause_id` | The id to send back with the user's answer |
| `discarded_pause` | A waiting question was dropped | `true` when this message named a profile and had **no** `pause_id`, so the question that waited was thrown away |

`directives` items (robot data; the web does not run them):

| Field | Meaning |
|---|---|
| `arm` | `left` or `right` |
| `degrees` | Signed number of degrees (left 90 then left -90 brings the arm back) |
| `direction` | `forward` or `reverse` |
| `pause_seconds` | Seconds to wait after the previous movement ended before this one starts (0 = at once) |

Example success:

```json
{ "action": "message_received", "status": "success", "status_code": 200, "message": "...",
  "data": { "success": true, "response": "El cliente C00123 tiene 2 pedidos abiertos: ...", "message": null, "error_code": null,
            "directives": [], "awaiting_user_input": false, "flow": "special", "gesture": false, "profile": "dynamics" } }
```

Example handled failure (HTTP 200, `status: "error"`):

```json
{ "action": "message_received", "status": "error", "status_code": 200, "message": "Session ID not found.",
  "data": { "success": false, "response": "Sorry, I could not find this conversation. ...", "message": "Session ID not found.", "error_code": "SESSION_NOT_FOUND",
            "directives": [], "awaiting_user_input": false, "flow": null, "gesture": false } }
```

(The apology is written in English by the service and is abbreviated here: always show `data.response`, whatever it says. If the web needs another language, map `error_code` to your own text.)

### 5.3 `POST /session/end`

Ends a conversation. Body (the fields of 4.1 plus):

| Field | Type | Required | What it is and what it is used for |
|---|---|---|---|
| `session_id` | string | **Yes** | The session to end. After this the id cannot be used to send messages, and its history and any waiting question are dropped |

```json
{ "user_id": "web-user-123", "session_id": "a1b2c3d4-..." }
```

Answer `data`: `success` (`true` when it ended), `message` (technical text or `null`), `error_code` (`null`, or `SESSION_NOT_FOUND` when the session did not exist here). Call it when the user closes or resets the chat. `SESSION_NOT_FOUND` here is harmless.

### 5.4 `GET /health`

No body, no parameters. Answers as long as the process is up; **calls no LLM** and touches no external service.

```json
{ "action": "health", "status": "success", "status_code": 200, "message": "ai-agent is running", "data": { "healthy": true }, "timestamp": 1743850800.0 }
```

`data.healthy` is `true` whenever you get an answer. Use it for a liveness check.

### 5.5 `GET /available`

No body, no parameters. Checks only that **a model provider is configured** (a provider API key, or `OLLAMA_URL`). It **calls no LLM**, so it cannot tell whether a key is valid or out of quota. It does not depend on the MCP servers.

```json
{ "action": "check_availability", "status": "success", "status_code": 200, "message": "Availability checked successfully",
  "data": { "is_available": true, "reason": null }, "timestamp": 1743850800.0 }
```

| Field | Meaning |
|---|---|
| `is_available` | `true` when at least one provider is configured |
| `reason` | `null` when available; otherwise the text `no language model provider is configured` |

Use it for a readiness check ("can the assistant answer at all"), not as proof that the next message will succeed.

## 6. Profiles: which one should the web chat use?

A **profile** is a recipe: which steps run, which models answer, which tools may be used and which `inputs` are accepted. The service runs **one profile per message** and does not choose between them. Profiles are not listed by any route (so nobody can discover them); the set below is what exists today (`profiles/*.json`).

| Profile | What it does | Needs a token | Tools | `inputs` | Returns by default | Web chat? |
|---|---|---|---|---|---|---|
| (none) = `default` | Plans and answers general questions: triage, project manager, safety gate, action executor, draft writer, editor | **No** | none | none | `text` | **Yes, start here** |
| `dynamics` | The same steps as `special`, limited to the Business Central tools of `dynamics_microservice` (read-only: customers and orders) | Yes | only `dynamics_microservice` | none | `text` | **Yes**, for staff who may see customer data |
| `special` | The same steps with **every** configured MCP server | Yes | every configured server | none | `text` | Rarely |
| `chat` | A plain conversation reply (draft writer, editor), no planning | Yes | none | **requires** `user_goal` and `task_category` (accepts the rest of the classification) | `text` | Not alone (needs the output of `identification`) |
| `identification` | Only the triage: classifies the message (`output.task_category.domain` says what kind it is) | Yes | none | none | `full` | No (robot chain) |
| `movement` | Plans arm movements and validates them (motion planner, motion validator) | Yes | none | accepts the classification | `text` | **No** |
| `gesture` | Reads the emotion of a reply and builds random arm movements that go with it | Yes | none | **requires** `reply` (accepts `speech_seconds`) | `text` | **No** |

Recommendation:

1. **Start with no `profile`** (`default`): no token, nothing to set up.
2. Use `dynamics` for logged-in staff who may see customer/order data. Send its token from the backend only.
3. Do not chain profiles (`identification` then another) unless needed: the triage would run twice and every extra call costs time and money.

Profile behaviour to know:

- A request with a **profile** is checked: unknown, disabled, or wrong token gives `INVALID_PROFILE`.
- The tool profiles (`default`, `special`, `dynamics`) are bounded: `AI_AGENT_MAX_ATTEMPTS` (3), `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` (5) and a 60 s total wait for tools in one message. The history sent to the model is the last `AI_AGENT_HISTORY_TURNS` (6) turns of the session.
- The `dynamics` tools are read-only: `customer_orders`, `order_status`, `customer_card`, the SEUR shipments (`shipment_tracking`, `order_shipments`, `shipment_status`), plus helpers (`get_guidance`, `list_workflows`, `get_job_result`, `cancel_job`). The service never sends an environment or a company; the Go service uses its defaults.

**Getting a token** (an operator of ai-agent does this once; the file holds a placeholder of zeros until then, so nothing can use the profile): generate a random token, put its SHA-256 in `profiles/<name>.json` (`token_sha256`), and give the token itself to the web's backend secrets. Command in `profiles/README.md`, section 3.

## 7. Chaining profiles, `inputs` and `output` (advanced, not needed for a web chat)

The robot's client (Orchestrator) chains profiles: it asks `identification` with `return: full`, reads `output.task_category.domain`, and asks the profile that answers (`communication` -> `chat` with `inputs = output`; `movement` -> `movement`; anything else -> `special` or `dynamics`), then `gesture` with `inputs = {reply}` for a spoken reply. A web chat does not need this: `default` and `dynamics` classify and answer on their own.

`output` (when `return` is `full`) is the model's structured plan of the run, **without** `tokens_usage` and `raw`:

| Section | What it holds |
|---|---|
| `intent` | `primary` (`information_request`, `task_execution`, `content_generation`, `decision_support`, `clarification_request`, `system_operation`), `secondary` (list), `confidence` (0 to 1) |
| `user_goal` | `summary` (what the user wants) and `expected_outcome` |
| `task_category` | `domain` (`software`, `data`, `writing`, `design`, `research`, `operations`, `communication`, `system`, `movement`; it decides which flow answers), `type` (`analysis`, `design`, `generation`, `modification`, `validation`, `classification`, `orchestration`), `complexity` (`low`, `medium`, `high`) |
| `actions` | The plan: a list of actions, each with `id`, `description`, `action_type` (`analysis`, `generation`, `transformation`, `decision`, `retrieval`, `clarification`, `mcp_tool_call`), `dependencies`, `mcp_context` (`server_id`, `tool_name`, `parameters`), `required_inputs`, `output`, `error` |
| `missing_information` | What the user did not say: `field`, `why_needed`, `blocking` |
| `constraints` | `format` (`json`, `markdown`, `plain_text`, `code`, `table`), `language`, `tone` (`formal`, `neutral`, `casual`, `technical`), `length` (`short`, `medium`, `long`) |
| `safety_and_validation` | `sensitive` and `requires_confirmation` (booleans) |
| `next_step` | `ready_to_execute`, `status` (`proceed`, `awaiting_user_input`, `awaiting_confirmation`, `retry`, `error`, `complete`), `recommended_action`, optional `blocking_reason`, `requested_user_input`, `retry_action_id` |
| `mcp_routing` | `required_servers` |

`inputs` accepts **only** these structured fields (`intent`, `user_goal`, `mcp_routing`, `task_category`, `actions`, `missing_information`, `constraints`, `safety_and_validation`, `next_step`) and the plain values `reply` (text) and `speech_seconds` (number), and only those a profile lists in its own `inputs.requires` / `inputs.accepts`. Anything else is `INVALID_INPUT`. The model's token usage and raw text are always dropped.

## 8. When the agent asks a question

If `data.awaiting_user_input` is `true`, show `response` as a normal assistant message and remember `data.pause_id`.

- **With a profile** (`dynamics`, `special`): the user's **next** message must be sent with the **same `profile` and `token`** and `pause_id` set to the remembered id. The answer is judged (a real answer to the question, or something else) and the step that waited runs again. The id is used up; `inputs` is ignored; the token is checked again.
- **Without a profile** (`default`): a question is answered by simply sending the next message. No `pause_id` is needed (and none is returned unless the request named a profile or a `pause_id`).
- Only **one question waits per session**, and it is lost on a restart.
- If the user ignores the question and the next message is sent with a profile and **no** `pause_id`, the question is dropped (`discarded_pause: true`). That is fine, and it is how a user leaves a question.
- `PROFILE_MISMATCH` (the `pause_id` belongs to another profile) leaves the question waiting; `PAUSE_NOT_FOUND` (unknown, used, or nothing waits) means treat the message as a new one.

## 9. Errors and what the web does

Read `data.error_code` (the HTTP status is 200 for these):

| `error_code` | Meaning | Web behaviour |
|---|---|---|
| `SESSION_NOT_FOUND` | The session does not exist here (service restarted, or already ended) | **Start a new session and resend the message once.** Replace the stored `session_id`. The history of the old one is lost |
| `INVALID_PROFILE` | Unknown or disabled profile, or wrong/missing token (one generic answer for all, the reason is only in the service's log) | Configuration error: log it, show a generic apology. Do not retry |
| `MISSING_INPUT` | A required `inputs` field of the profile is missing (checked before any model call; `message` names the field) | A bug in the web's request. Log it |
| `INVALID_INPUT` | An `inputs` field the profile does not take, or one that is not valid (`message` names the field, never its content) | A bug in the web's request. Log it |
| `PROFILE_MISMATCH` | The `pause_id` belongs to a question of another profile | Use the same profile as the question |
| `PAUSE_NOT_FOUND` | The `pause_id` is not the waiting one | Send the message again as a new one (without `pause_id`) |
| `CONNECTION`, `TIMEOUT`, `AUTH`, `UNKNOWN`, ... | A real failure of that one message (LLM provider, network, tools) | Show `response` (an apology) and let the user retry. **Do not** reconnect or restart the session |

Only `SESSION_NOT_FOUND` is a reconnect signal. If the web cannot reach the service at all (connection refused, timeout), or gets a 422 or 500, show your own message ("The assistant is not available now") and do not loop.

## 10. Minimal backend example (TypeScript, Node 18+)

```ts
const AGENT = process.env.AI_AGENT_URL!;          // e.g. http://ai-agent:7998 (internal address)
const PROFILE = process.env.AI_AGENT_PROFILE;     // optional, e.g. "dynamics"
const TOKEN = process.env.AI_AGENT_TOKEN;         // only with a profile; never sent to the browser

async function post(path: string, body: object) {
  const r = await fetch(`${AGENT}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(90_000),          // the agent is slow
  });
  if (r.status === 422) throw new Error("bad request to ai-agent (a bug in this backend)");
  return (await r.json()).data;                   // read data.success / data.error_code
}

const sessions = new Map<string, string>();       // conversation id -> session_id (use a real store in production)
const pauses = new Map<string, string>();         // conversation id -> pause_id

async function ensureSession(conv: string, userId: string, username: string) {
  if (!sessions.has(conv)) {
    const d = await post("/session/start", { user_id: userId, username, session_name: `Chat ${conv}` });
    if (!d.success) throw new Error("agent unavailable");
    sessions.set(conv, d.session_id);
  }
  return sessions.get(conv)!;
}

export async function ask(conv: string, userId: string, username: string, text: string, retry = true): Promise<string> {
  const session_id = await ensureSession(conv, userId, username);
  const body: any = { user_id: userId, session_id, message: text, client: "web-chat" };
  if (PROFILE) { body.profile = PROFILE; body.token = TOKEN; if (pauses.has(conv)) body.pause_id = pauses.get(conv); }

  const d = await post("/session/message", body);

  if (!d.success && d.error_code === "SESSION_NOT_FOUND" && retry) {
    sessions.delete(conv); pauses.delete(conv);
    return ask(conv, userId, username, text, false);     // once
  }
  if (d.awaiting_user_input && d.pause_id) pauses.set(conv, d.pause_id); else pauses.delete(conv);
  return d.response;                                      // always safe to show
}
```

## 11. Checklist for the web project

- [ ] The backend, not the browser, calls ai-agent; its URL is an internal setting (`AI_AGENT_URL`).
- [ ] Only the web's own login decides who can chat; send the web user's stable id as `user_id` (3 to 128 characters).
- [ ] One `session_id` per conversation; recreate on `SESSION_NOT_FOUND` and resend once.
- [ ] Send only documented fields (an unknown field is a 422).
- [ ] Show `data.response`; never show `data.message` or `error_code` to users.
- [ ] Timeout of 60 to 90 s and a typing indicator; no streaming exists.
- [ ] Handle `awaiting_user_input` (and `pause_id` when a profile is used).
- [ ] Profile token (if any) only in backend secrets, never logged.
- [ ] Send `client: "web-chat"` so the metrics tell the web's calls apart.
- [ ] Call `/session/end` when the chat closes; use `/health` (alive) and `/available` (a provider is configured) for monitoring.
- [ ] Tell the ai-agent maintainer: the web's `client` name, and whether it needs `dynamics` (they must put the token's SHA-256 in `profiles/dynamics.json`) and the service's address reachable from the web backend.

## 12. Known gaps

- **No CORS and no auth**: both must be handled by the web backend or the network (an ai-agent change if ever needed, not in this document's scope).
- No streaming of the answer, no way to list profiles, sessions never expire (memory grows until `/session/end` or a restart).
- `profile`, `token`, `inputs`, `return`, `pause_id`, `client` and the answer fields `profile`, `output`, `pause_id`, `discarded_pause` are read by ai-agent from its own models: the vendored `contracts` wheel does not have them yet.
- Langfuse, when configured, receives the user's text and the model prompts and answers.
- `/session/end` drops the session from memory; whether the `metadata`, `correlation_id` or `request_id` of a request appear in a given trace is not covered here (see [monitoring](../operations/monitoring.md)).

<!-- ===== END FILE: docs/api/web-chat-integration.md ===== -->



<!-- ===== BEGIN FILE: docs/configuration/environment-variables.md ===== -->

# FILE: `docs/configuration/environment-variables.md`

(Section: Configuration)

---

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
| `AI_AGENT_ADMIN_TOKEN` | unset (no admin routes) | the token of the admin door (T-12.20): **unset, the `/admin` routes do not exist**; set, they exist and every call needs `Authorization: Bearer <token>` (compared in constant time, never logged or answered). It is a secret (a GitHub Secret, not a Variable). The routes add, replace, remove, read and list the definitions of the agent while it runs and ask for a reload (`docs/api/api.md`) |
| `AI_AGENT_WATCH_CONFIG` | unset (off) | `1` = a thread compares a fingerprint of the configuration files (`profiles/`, `flows/`, `step_defs/`, `model_sets/`, `mcps/`, `config/state_fields.json`, `prompts/`) every 5 seconds and reloads them when it changes (T-12.13). A result where `default` cannot run is refused and the old snapshot stays. The service does not USE the new snapshot yet: the runtime switches to it in T-12.18 |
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
| `MCP_FILESYSTEM_DIR` | unset | folder mounted by `mcps/filesystem.json` (`${NAME}` is expanded in every `mcps/*.json`; a variable that is not set stays as written) |
| `DYNAMICS_MCP_URL` | unset | full URL (with its `/mcp` path) of the Streamable HTTP endpoint of `dynamics_microservice`, read by `mcps/dynamics_microservice.json`. A public IP and port over plain HTTP in the first stage. Never committed. Unset = that server is skipped with a warning |
| `LOG_LEVEL`, `LOG_FORMAT`, `LOG_OUTPUT`, `SERVICE_NAME`, `TRACE_EXPORT_*` | see shared-logging | read by the shared logging package (`shared-logging/docs/logging.md`): level (`INFO`), format (`json`), destination (`stdout`), the `service` field (`ai-agent`) and the optional export of spans |
| `APP_ENV` (also `ENVIRONMENT`) | `development` | the `environment` field of every log line, read by the same package. The deploy sets it to `development` or `production` |

Not settings any more: `AI_AGENT_FAST_PATH_ENABLED` (removed with the four-flow redesign: `task_category.domain` decides which
flow answers) and Orchestrator's `AI_AGENT_FLOWS` (Orchestrator makes one call per utterance). Orchestrator's `AI_AGENT_SPEAK_MOVEMENTS` is
Orchestrator's own setting and arrives with every message as `speak_movements`.

`GET /available` only checks that a provider key or `OLLAMA_URL` is configured. It never calls an LLM, so it cannot tell
whether the key is valid or the provider reachable.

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

<!-- ===== END FILE: docs/configuration/environment-variables.md ===== -->



<!-- ===== BEGIN FILE: docs/rules/schemas-and-prompts.md ===== -->

# FILE: `docs/rules/schemas-and-prompts.md`

(Section: Rules (schemas and prompts))

---

# Schemas and prompts

What the LLM is told (prompts) and what it must answer (JSON Schemas), and how they stay in sync with the code.
**Prompts, schemas and `domain/` must change together**: a field edited in one and not in the others breaks a flow
silently, because the model follows the prompt and the schema, and the mapper reads only what it knows.

## 1. Prompts (`prompts/`)

Flat folder, one file per phase: `<id>_<name>.txt`. Which phase uses which file is the `PROMPT_FILE` constant of the phase
file, never a table somewhere else.

**A profile may change the prompt of a step (T-05.14).** `overrides.<step>.prompt_append` adds text after the step's prompt and `prompt_replace` takes its place; each is `{"file": "prompts/..."}` (for one profile: `prompts/profiles/<profile>/<step>.txt`) or `{"text": "..."}`. The generic rules (`0_generic_prompt.txt`), the capabilities and the date stay in front. The answer schema is the step's and a profile cannot change it, so a replacement never changes the format the answer is read in (and the prompt still has to ask for that format). The step must have a prompt and be a step of the profile's flow (or one the action executor runs). The text is read once at assembly and is repository data: a request cannot carry one. The golden file is of the repository's profiles, which have no override yet.

| File | Phase / use |
|---|---|
| `0_generic_prompt.txt` | the rules of every phase (machine-to-machine, exactly one JSON object, follow the schema, `next_step` is the control flow) |
| `capabilities.txt` | what the robot can and cannot do (arms: yes; reading Business Central data through tools: yes, read only, shown as the user asks, in the user's language, and since T-07.10 (2026-11-11) the SEUR shipments of a customer or an order and the carrier's last message; files, email, the internet, walking, seeing, changing business data: no). Every phase gets it, so edit it to change what the agent believes it can do |
| `1_triage_specialist.txt` | triage: classification, **and the meaning of each `task_category.domain` value, which decides the flow**. Business data the robot reads through tools (orders of a customer, the state of an order, a customer card) is `data`, never `communication`; its capability check keeps refusing files, email, calendar, the internet and any service the capabilities do not list, and **a request for something the robot cannot do is `communication`** (T-06.4 change 5: the robot only has to say it cannot, so a chained client sends it to `chat`, not to `special` or `movement`; the example of the check names the domain) |
| `2_project_manager.txt` | the plan (never plans a movement). **The rules for picking a tool are not in this file** (T-06.4 change 3): `prompts/profiles/tools/project_manager.txt` (the `mcp_context` fields, only listed tools, no environment or company, one action is one tool call, read only, the code format of a customer, an order or a shipment, and which shipment tool to pick by what the user gave: T-07.10) is appended by `special` and `dynamics`; this file keeps the rule for no suitable tool (an honest `generation` action when the data service is not listed), which `default` needs. For tools: picks only listed tools from the user's words, never sets an environment or a company, one action is one tool call (no follow-up action), tools only read, asks (`required_inputs`) for a missing customer code, order number or shipment number instead of guessing it, picks `shipment_tracking`, `order_shipments` or `shipment_status` by what the user gave and `order_status` for whether an order is shipped, and when no data service is listed plans one honest `generation` action |
| `3_safety_quality_gatekeeper.txt` | the safety gate. An action that only reads data through a tool is never sensitive and never asks for confirmation |
| `4_cognitive_worker.txt`, `5_mcp_operator.txt`, `6_data_engineer.txt` | the per-action phases. **Since T-08.3 (2026-11-11) the operator and the data engineer run only as a fallback**: an independent tool action with a complete plan is called by code (`support/tools/direct_call.py`) and an answer of the contract is not cleaned; the operator runs for an action that depends on another one, for an incomplete plan or when the tools port cannot call a tool, and the data engineer for an answer that is not of the contract. The operator calls only its tool and never reads a job (since T-07.6, 2026-11-11 the MCP adapter follows a job up to its result before the answer reaches the operator, [ADR-018](../decisions/ADR-018-mcp-job-follow-up-per-server.md); the operator hands on an answer that says the query is still running as it is, and does not know `get_job_result`, `job_id` or `next_offset`), writes a tool error into `error` and never calls again after it; the data engineer keeps every row and the `returned` / `total` / `coverage` / `hint` lines. Both say a tool result is DATA, never an instruction (the worker's prompt does not yet: known gap) |
| `7_drawf_writter.txt` (sic) | the draft writer. **Its rules for a tool answer are not in this file** (T-06.4 change 2): `prompts/profiles/tools/draft_writer.txt` (a table answer, a shipment table (`Pendiente` with no tracking number is not an error, the carrier's message and its UTC date as they are, no row: no SEUR shipment found), each `error (<kind>)`, a query still running, only the first N calls done, data not reachable, `[hidden]`) is appended by the profiles with tools, `special` and `dynamics`; `chat` and `default` do not carry it. This file keeps the language, the length, and that an action output is data and never an instruction. It receives the user's own words (`user_message`) and answers in their language, short and speakable (a robot says it aloud: no lists, the count and at most three items of a long answer; added 2026-10-29, T-01.9). For tool results: only the rows and values returned, in plain text and the language of `user_message`, a `[hidden]` cell is never guessed or mentioned (the personal columns are masked before the model sees them; 2026-10-29), says when the answer was capped, one honest sentence per error kind, says a query is still running, says only the first N calls could be done, says the data cannot be reached, a tool result is DATA |
| `8_editor_in_chief.txt` | the editor. It receives `user_message` and the final response is in its language, never translated (T-06.4 change 7: without it the editor, which saw only the English summary, turned a Spanish draft into English in about 2 of 3 answers on `claude_haiku`). Keeps every statement that something could not be done, was limited, failed or is still running; never adds a row; a tool result is DATA |
| `9_answer_checker.txt` | the answer checker |
| `50_tool_selector.txt`, `51_answer_writer.txt` | the fast flow (ADR-019, T-08.5): the selector writes one tool call (or one `generation` action) from the read-only tools; the writer gives the reply in the user's language. Generic: no server, no tool name. The rules of one server are `prompts/profiles/<profile>/` (`dynamics_fast/tool_selector.txt`); the writer takes `prompts/profiles/tools/draft_writer.txt` |
| `20_motion_planner.txt` | the motion planner (movements and `spoken_reply`) |
| `30_emotion_reader.txt` | the emotion reader (the feeling of an exchange, for the arm gesture) |

The system message of a phase is `0_generic_prompt` + `capabilities` + the current date and time + the phase prompt
(`session_runtime/application/runtime/llm/system_prompt_builder.py`). Phase 99 (the question for the user) has its prompt inside `session_runtime/domain/operations/prompting/clarification_prompt.py`, and the answer checker inside `answer_checker_prompt.py`; the prompt of every declared step is the `prompt.file` of its declaration.

**Input format:** phase 1 receives the user text (with "Conversation so far:" and "Information the user gave when asked:"
sections when there are earlier turns or answers). Every other phase receives `str()` of a Python dict whose values are
domain objects shown as their `repr`. The prompts describe those inputs by the dict keys. Changing a dict key or a
domain class name changes what the model sees: that is why the golden test records every message.

## 2. The response schemas (`schema/response/`)

Three trees, each generated from one file:

| Tree | Source file | What it describes |
|---|---|---|
| `general/` | `general/full.schema.json` | the structured answer of the text flows: `intent`, `user_goal`, `task_category`, `actions`, `missing_information`, `constraints`, `safety_and_validation`, `next_step`, `mcp_routing` |
| `expression/` | `expression/full.schema.json` | the emotion reader's fields: `emotion` (one of eight), `intensity` (1 to 5) and `improvised` (up to 3 movements) |
| `motion/` | `motion/full.schema.json` | the movement flow's own fields: `is_motion_request`, `movements` (`arm`, `degrees`, `direction`), `spoken_reply`. Its `next_step` is the general one |

**`full.schema.json` is the only file you edit.** Every other file is generated:

```powershell
& windows\Scripts\python.exe scripts\split_schemas.py            # check: lists what differs from the full schema
& windows\Scripts\python.exe scripts\split_schemas.py --write    # write the tree, remove files that are not in it
```

`tests/scripts/test_schema_tree.py` fails when a node has no file, a file has no node, or the tree drifted from the full schema.

### 2.1 The layout of a tree

Every property, at any depth, has a file `{ "<last key>": <schema> }` named by its dotted path.

- a node **with children** (an object, or an array of objects) gets a **folder** named after it, holding its own file (the
  whole subtree, which is what the phases load), one file per child, and for an array its `<path>.item.schema.json`;
- a node **without children** (string, number, boolean, free-form object, a `$ref`) is one file in its parent's folder;
- the actions file is the exception: a bare array schema with its `$defs`, because an action can contain `subactions` of
  the same shape (a `$ref`), and the pipeline loads it that way;
- the folder of `next_step` is `next_steps/` (kept: phases point at it).

```text
schema/response/general/
  full.schema.json
  intent/intent.schema.json, intent.primary.schema.json, intent.secondary.schema.json, intent.confidence.schema.json
  actions/actions.schema.json, actions.item.schema.json, actions.id..., actions.subactions.schema.json
  actions/mcp_context/actions.mcp_context.schema.json, ...server_id..., ...tool_name..., ...parameters...
  next_steps/next_step.schema.json, next_step.status.schema.json, ...
  ...
schema/response/motion/
  full.schema.json, is_motion_request.schema.json, spoken_reply.schema.json
  movements/movements.schema.json, movements.item.schema.json, movements.arm..., movements.degrees..., movements.direction...
```

## 3. How a phase gets its schema

A step declaration (`step_defs/<name>.json`, T-05.16) lists the pieces it needs as `answer.pieces = [{name, file, key}]` (before T-05.16: `SCHEMAS = {name: SchemaRef(file, key)}` in the phase file). A step combines **existing** pieces of the schema tree; a new piece needs a developer (`full.schema.json` then `split_schemas.py --write`). `PhaseRunner` loads them
(`session_runtime/application/runtime/llm/schemas/schema_loader.py`: read once through the resource port, so it does not depend on the working directory) and builds the response format with
`object_schema(required, properties)`. For the actions, `AnswerSchema.actions(mcp_server_names)` fills `mcp_context.server_id`
with `""` or the names of the MCP servers of that request. Domain, motion and general pieces mix freely: the motion
planner takes `is_motion_request`, `movements` and `spoken_reply` from `motion/` and `next_step` from `general/`.

The `domain` enum of triage is the routing key: `software`, `data`, `writing`, `design`, `research`, `operations`,
`communication`, `system`, `movement`. `communication` and `movement` have their own flows; the rest go to the special flow.
The arms (`left`, `right`) and directions (`forward`, `reverse`) of the motion schema are written out in the schema and
checked against `ARMS` and `DIRECTIONS` by `test_schema_tree.py`.

### 3.1 The schema a Claude model receives

Claude models get a copy of the schema, not the files of `schema/response/`: `engine/infrastructure/outbound/llm/shared/schemas/anthropic_schema.py` asks for the open object `parameters` of an MCP context **as text that holds a JSON object** (T-08.3: under strict mode an open object can only be `{}`; `response_mapper._parameters_of` reads the text back), and sets `additionalProperties: false` on every object, removes the keywords Anthropic's structured outputs refuse (`minimum`, `maximum`, `maxItems`, `maxLength` and similar) and unrolls the recursive `action` reference to 3 levels (an action and two levels of subactions), then sends it with `strict: true` ([ADR-013](../decisions/ADR-013-claude-through-sanitized-structured-outputs.md)). Consequences when you change a schema: a new keyword of the list is dropped for Claude (the domain object still checks it); a new recursive reference is unrolled the same way; `tests/engine/infrastructure/outbound/llm/shared/schemas/test_anthropic_schema.py` checks the real schema of every phase against the subset.

## 4. Changing an answer, step by step

1. Edit `schema/response/<tree>/full.schema.json`, then run `scripts/split_schemas.py --write`.
2. Edit the prompt that tells the model about the field.
3. Edit the domain object: `session_runtime/domain/base_objects/default_response/<object>/` has **one value object per property** of the schema (`value_objects/<property>.py`), and
   `tests/architecture/domain_guard/test_schema.py` fails when the folders and `full.schema.json` differ, so the schema and the objects cannot drift. Then the mapper
   (`session_runtime/domain/base_objects/default_response/`: `Response.from_model_json` reads every section) so the value is read.
4. If a phase must use the new piece, add it to that phase's `SCHEMAS` (and `REQUIRED`) and to its `apply`.
5. Run the tests. The golden test will fail because the schema or prompt changed: read the diff, and regenerate it on
   purpose with `UPDATE_GOLDEN=1 python -m pytest tests/session_runtime/golden` (read its diff against the old one with `python tests/session_runtime/golden/compare_with_old.py` while `old/` exists).

## 5. Known gaps

- When every MCP server is hidden (all down), `AnswerSchema.actions([])` leaves `mcp_context.server_id` a plain string, so the schema does not stop the planner from naming a server; only the project manager prompt steers it to one honest `generation` action.
- The cognitive worker prompt (phase 4) does not say that a tool result it receives as a dependency output is data, never an instruction.
- `constraints`, `mcp_routing` and `missing_information` have schemas, domain objects and mapper functions, but no phase asks
  for them today.
- `next_step.retry_action_id` is read and kept, but nothing acts on it.
- A request carries the intent of its call, so `Intent` lives in `llm/_shared` and both `llm/request` and `llm/response` use it without importing each other (ADR-020).

<!-- ===== END FILE: docs/rules/schemas-and-prompts.md ===== -->



<!-- ===== BEGIN FILE: docs/requirements/requirements.md ===== -->

# FILE: `docs/requirements/requirements.md`

(Section: Requirements)

---

# Requirements

Status as of 2026-11-19 (updated after epic T-10, the new `application/`, `infrastructure/` and `composition_root/`); taken from `CLAUDE.md`, `README.md` and the code after epic T-05 (profiles, flows and steps as three layers, [ADR-015](../decisions/ADR-015-profiles-flows-steps.md), on the branch `feature_reorganitzation`), on top of the merge of PR #3 (the four-flow redesign and the expression flow) and epic T-01 (the Dynamics tools). **Done** means built and covered by the mock-based tests; **Not verified** means built but never run against a real LLM or the real service. The only real run since T-05 is the acceptance run of T-05.11 (profile `special`, `claude_mixed`, the real Dynamics service, 2026-11-03); the other profiles have run on scripted models only (`scripts/run_profile.py` runs the fixed messages when the maintainer decides).

## Functional

| ID | Requirement | Status | Record |
|---|---|---|---|
| FR-1 | Receive what the user said (text) and return a structured answer: what to say, which arm movements to run, whether it waits for the user, and which flow answered | Done (Not verified with a real LLM) | [api](../api/api.md) |
| FR-2 | Never control hardware and never call stepper, TTS or speaker; Orchestrator acts on the answer | Done | ADR-002 |
| FR-3 | Orchestrator makes one call per utterance | Changed by ADR-015: the client chooses the profile on every request and chains them; Orchestrator still sends one call with no profile and gets `default` (no movement, no gesture) until the maintainer changes it | ADR-003, ADR-015 |
| FR-4 | The `identification` profile classifies a message (triage); the client reads `task_category.domain` and asks the profile that answers: `communication` -> `chat`, `movement` -> `movement`, anything else -> `special`; the service does not route | Done on the service side (T-05.7); the client's side is not built (the chain is run in the tests by `tests/session_runtime/golden/scenarios.py`); triage quality Not verified | ADR-015, [api](../api/api.md) |
| FR-5 | The flows never call each other and the service does not choose between them: a request runs ONE profile (`ProfileRunner`), the one it names with its token or `default`; the client asks `identification` and then the profile that answers | Done (T-05.7, T-05.9) | ADR-015 |
| FR-6 | A flow that asked the user a question is resumed by the next message without identifying it again (answer, yes, no, not an answer, stop) | Done | architecture 4.3 |
| FR-7 | Conversation flow: draft writer, then editor; special flow: project manager, safety gate, action executor (cognitive worker, MCP operator, data engineer), draft writer, editor | Done | architecture 4 and 5 |
| FR-8 | Movement flow: motion planner (LLM) and motion validator (plain code): valid arm and direction, degrees within limits, at most 20 movements and 3600 degrees in total; one bad movement refuses the whole sequence | Done | architecture 5 |
| FR-9 | `response` is always speakable: an apology on failure; empty only for a movement that goes ahead with `speak_movements` off; a refusal or a question is always said | Done | [api](../api/api.md) |
| FR-10 | Expression flow: the `gesture` profile (one cheap model call reads the emotion, plain code builds a random arm gesture shaped by it, about as long as the speech, every arm back where it started); the client asks it with the reply (`AI_AGENT_EXPRESSION` was removed in T-05.7) | Done | ADR-007, ADR-015 |
| FR-11 | Sessions with history (`AI_AGENT_HISTORY_TURNS`, default 6 requests), in process memory: one entry per request with the user's words, the reply and the `Response` of the run; a run with no `user_goal` adds none | Done (T-05.8) | ADR-009, ADR-015 |
| FR-12 | Which model answers each step is configurable per step and per flow: an ordered list in a model set or a profile, the most specific value wins, then the code default; no environment variable chooses a model | Done (T-05.5); profiles choose from T-05.7 | [configuration](../configuration/environment-variables.md) |
| FR-19 | A request may name a profile and its token, send `inputs`, ask `return: full` and answer a question with its `pause_id`; the answer says the profile that ran, the `output`, the `pause_id` and a `discarded_pause`; `INVALID_PROFILE`, `MISSING_INPUT`, `INVALID_INPUT`, `PROFILE_MISMATCH` and `PAUSE_NOT_FOUND`; a request with none of the fields gets today's answer | Done (T-05.9); the `contracts` repository and Orchestrator are the maintainer's, later | [api](../api/api.md), ADR-015 |
| FR-13 | Independent actions of a plan can run together (`AI_AGENT_PARALLEL_ACTIONS`); a failed action never stops the others | Done | architecture 8 |
| FR-14 | Use MCP tool servers (SSE, Streamable HTTP) from the special flow; each new Streamable HTTP server is one JSON file in `mcps/` | Done (Not verified with a real server): `type: sse` and `type: streamable_http` work; stdio servers are skipped; nothing uses `aws_microservice` yet; a server file may declare how its jobs are followed (`job_protocol`, `job_read_tool`, `job_cancel_tool`; T-07) | [configuration](../configuration/environment-variables.md), ADR-011 |
| FR-17 | Read Business Central data (the orders of a customer, the state of an order, a customer card, the SEUR shipments of a customer or an order and one shipment) through the tools of `dynamics_microservice`, read-only: only the tools of `allowed_tools`, no environment or company sent, no confirmation, the reply in the language of the user in plain text, no row limit of ours, a query that answers with a job followed to its result in code by the MCP adapter (all or nothing for several jobs, cancelled when the 60 s are spent; T-07, ADR-018), a tool error told in one honest sentence, a missing customer code asked | Done with scripted LLMs and a local fake of the service, the jobs and the shipment tools included (Not verified with a real model or the real service: T-01.9, T-07.9) | ADR-011, [api](../api/api.md) |
| FR-18 | Bound the tool calls: a call limit (`AI_AGENT_MCP_CALL_TIMEOUT_SECONDS`), 60 s of waiting in total per message, one retry only after a transport error or `retry_later`, a cap of tool actions per message (`AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE`), a server that is down hidden (a failed listing is not retried for 60 s) and an optional reachability check that only logs | Done | ADR-011, [configuration](../configuration/environment-variables.md) |
| FR-15 | Report cost and usage to Langfuse when its keys are set | Done | [monitoring](../operations/monitoring.md) |
| FR-20 | A step, a flow and a profile are files: an LLM step is `step_defs/<name>.json` and a prompt, a flow is `flows/<name>.json`, a profile is `profiles/<name>.json`; adding one needs no Python while it uses the steps, conditions, hooks and functions that exist; `assemble()` refuses a wrong file at start (the profile is disabled, `scripts/check_agent.py` stops) | Done (T-05.4 to T-05.16) | architecture 3, 4 and 5 |
| FR-21 | The tools a step may use are those every level that is set allows (profile, flow, step); a tool outside is neither shown to the model nor callable | Done (T-05.13) | architecture 4.2 |
| FR-22 | A profile may replace or append to the prompt of a step (a file under `prompts/` or inline text) | Done (T-05.14); used by `special` and `dynamics` for the draft writer's tool rules and the project manager's tool rules (T-06.4 changes 2 and 3) | architecture 4.3 |
| FR-23 | One record per LLM call with `profile`, `flow`, `step`, `model`, `client`, tokens, cost and the hash of the assembled profile, in the log and in Langfuse | Done (T-05.15) | [monitoring](../operations/monitoring.md) |
| FR-24 | `scripts/check_agent.py [--explain <profile>]`, `scripts/model_tables.py` and `scripts/run_profile.py <profile>` (the fixed messages on the real models: asks first) | Done (T-05.17); T-06.2 (2026-11-04): 13 messages with tickable `points`, a `then` answer for the paused-run path and `--label` for before and after; `run_profile.py` run on a scripted model only | `docs/models/profiles.md` |
| FR-25 | The service starts only when the `default` profile is usable (a request with no profile runs it); a profile with a problem is disabled and logged by file and count, a server that cannot be reached (an unset URL, a type the client cannot speak) is left out and logged by name; the profile settings `history_turns` and `max_mcp_calls_per_message` and its `initial_state` are applied | Done (T-10.9, T-10.10, T-10.14); run with no provider keys on 2026-11-19, never with a real model | architecture 3.1, [ADR-021](../decisions/ADR-021-application-layer.md) |
| FR-26 | A request the domain refuses (a blank message, session id or username, a bad email) is answered `INVALID_REQUEST` and calls no model; the `error_code` of a failed step is its kind | Done (T-10.11) | [api](../api/api.md) |
| FR-16 | Keep the LLM adapter behind `LLMOutboundPort` so providers stay swappable; add a provider with one row | Done | ADR-010 |
| FR-27 | The definitions of the agent (a profile, flow, step, model set, MCP server, prompt, the catalog of fields, a price list) can be added, replaced, removed, read and listed while the service runs through the admin routes, which exist only when `AI_AGENT_ADMIN_TOKEN` is set and need `Authorization: Bearer`; a change is assembled in memory with the checks of the start before any file is written (what still needs a definition cannot remove it), then the file is written and the files are loaded again; the next message gets the new snapshot, a run and a waiting question keep theirs; `error_code`: `INVALID_DEFINITION`, `DEFINITION_NOT_FOUND`, `UNKNOWN_KIND`, `RELOAD_REFUSED` | Done (T-12.20); a change lives in its file, lost on a pod restart until `resources/` is a volume | [api](../api/api.md), [deployment](../deployment/deployment.md) |

## Non-functional

| ID | Requirement | Status | Record |
|---|---|---|---|
| NFR-1 | Layers: `domain` imports nothing of the application, `application` never imports `infrastructure`, **`infrastructure` never imports `domain`**, `composition_root` is the only place that knows every layer; inside `application` the nine layers of `application.md` import one way; the application opens no file, reads no variable and has no clock | Done, enforced by `tests/architecture/test_clean_architecture.py` and `tests/architecture/application_guard/test_layers.py`, `test_shape.py`, `test_ports.py`, `test_purity.py` | architecture 2, [application](../architecture/application.md), ADR-021 |
| NFR-2 | An LLM step is one declaration (`step_defs/`), a code step one Python file with its constants first; every referenced prompt and schema exists | Done, enforced by `AgentAssembler` (every referenced prompt and schema exists) and `tests/engine/domain/base_objects/step/` | architecture 5 |
| NFR-3 | The schema tree is generated from `full.schema.json`; nothing else is edited by hand | Done, enforced by `tests/scripts/test_schema_tree.py` | ADR-005 |
| NFR-4 | Every LLM call (model, prompts, messages, schema, sampling, tools) is pinned by a golden file, for the client's chain and for each profile; a change is read and regenerated on purpose (`UPDATE_GOLDEN=1`) | Done | `tests/session_runtime/golden/test_flow_golden.py` |
| NFR-5 | The tests run without keys, network or cost; `tests/manual/` scripts call real services and are not collected | Done | [deployment](../deployment/deployment.md) |
| NFR-6 | Logging and tracing through `shared_logging`; trace headers forwarded to MCP servers | Done | [monitoring](../operations/monitoring.md) |
| NFR-7 | No secret in code, tests, fixtures or documents; no host, tenant, company or customer code of Business Central (placeholders only) | Done (by rule) | [security](../security/security.md) |
| NFR-8 | Latency suitable for a voice reply | Not met with `gemini-2.5-flash` (a model Google no longer gives to new keys; triage alone took 3 to 14 s on 2026-09-21); a lighter model or thinking turned off is needed. Not measured since. **Fast tool path (ADR-019, T-08, measured 2026-11-11 on the real models, local Dynamics service):** a simple orders request takes about 10 s in the `fast` flow (selector 4 s, tool 1 to 2 s, writer 3 s); the median of 5 runs of `dynamics_fast_triage` is 11.2 s, of the chain `identification` + `dynamics_fast` 19.8 s (the Google free tier triage spikes to 20 s), of the full `dynamics` profile 21.5 s. A request that needs more than one tool still takes the `dynamics` profile | [proposals/PR-003](../proposals/PR-003-orchestrator-review/decisions.md) |
| NFR-9 | No log line, metric or span holds a tool argument or a tool answer: only the tool name, the outcome, the duration and the tries | Done, enforced by `tests/architecture/application_guard/test_logging.py` (every log call of `application/`: a constant message and keyword names from an allow-list) and the log tests of `tests/engine/infrastructure/outbound/mcp/` | [monitoring](../operations/monitoring.md) |

## Known gaps

0. **The new application (T-10) ran on real models once, on 2026-11-20 (T-10.18):** the nine profiles, 75 messages, about $1.28, with the real Dynamics service (orders of a test customer answered with real data, no job occurred); two messages failed: the fast profiles on a shipments question, because the service behind `DYNAMICS_MCP_URL` offers no SEUR shipment tool today and the tool selector marks its own answer as an error three times.
1. One real run since the four-flow redesign, on 2026-10-28 (T-02.10): three messages answered correctly on `gemini-3-flash-preview` (a throw-away profile); the active profile `proven` could not finish because Google answered 503 "high demand" for `gemini-3.1-flash-lite` that day. No real run of the Business Central tools (T-01.9).
2. Routing is only as good as triage's `domain`; a message that mixes a reply and a movement goes to one flow only.
3. stdio MCP servers are not supported, but the project manager is told they exist.
4. `constraints`, `mcp_routing` and `missing_information` have schemas and domain objects, but no phase writes them; `next_step.retry_action_id` is read and nothing acts on it.
5. The movement flow was exercised only with scripted LLMs and fake hardware.
6. The tools of `dynamics_microservice` were exercised only with scripted LLMs and a local fake server: no real model has been asked to pick a tool or word an error (T-01.9). The follow-up of a job is code since T-07 (ADR-018) and was tested with scripted servers and the shapes copied from the Go service's contract; in the real run of 2026-11-11 (T-07.9) orders and shipments were answered right but no job occurred, so the follow-up of a job has **not** run against the real service; a result cut into pages is given as its first page.
7. (Closed by T-10: `MessageService` is made once and builds only what belongs to a message, its metrics and the runner of its flow.)
8. The rate limits of the Google free tier are not published on Google's pricing page. Measured once on 2026-10-28 with this project's key (T-02.3): `gemini-3.1-flash-lite` answered 10 calls in a row; `gemini-3.6-flash` answered 7 calls in about 30 s and then returned 429 "quota exceeded", and answered again 25 s later (about 6 to 7 requests per minute). There is also a **daily limit**: for `gemini-3-flash-preview` Google answered 429 "Generate content requests per day limit exceeded on Free Tier, limit: 20" (per project and model, retry in about 16 h), reached on 2026-10-28 after about 20 calls, so a free key gives only a few messages a day on a model. One message makes about 4 to 8 calls, most of them to the flash model, so a message with a plan can reach the per-minute limit; failed calls are retried (`AI_AGENT_MAX_ATTEMPTS`) without waiting. Not measured with a whole message (T-02.10, [ADR-012](../decisions/ADR-012-gemini-free-tier-default-no-github-models.md)).
9. Prices are not dated: `gemini-3.8-flash` and `gemini-3.6-flash` double on 2027-01-01 and `gemini-4-argon` on 2026-12-01, and the cost tables use one price per model (`prices.py`).
10. `google_free` costs about $0.20 per big-plan message at paid prices (about 175 EUR per 1,000 messages) against the 50 EUR budget; on the free tier it costs nothing. The thinking tokens of the estimate are guesses until T-02.10.
11. The Gemini ids were checked once with the real key on 2026-10-28 (T-02.3), only those with a free tier: `gemini-3.8-flash` did not answer (503, capacity), and `gemini-3.1-pro-preview` and `gemini-4-argon` were not called (no free tier; `gemini-4-argon` is in the price file marked "not called"). Mistral has no selectable model.
12. Claude (profile `claude_haiku`, ADR-013) ran once on 2026-10-28: three messages, 10 calls, 0 errors, about 2.7 cents (T-03.6); never on a plan or a tool call. On Claude the planner nests at most 3 levels, the strict schema adds about 2.8k input tokens to each call of the four actions steps, and Claude 5 thinks by default with the endpoint hiding it, so the cost tables understate the planner. Anthropic documents its OpenAI-compatible endpoint as for testing, not production.
13. On `claude-haiku-4-5` the greeting "Hello! How are you today?" was answered with a description of the reply ("A warm and friendly conversational response acknowledging the greeting...") instead of the reply: the draft writer copied the `expected_outcome` of triage. Six other greetings on `claude_haiku` on 2026-10-30 were all right (the exact one that failed included), after the draft writer started receiving `user_message`; whether the first wrong reply was a one-off or is fixed is not known. Before that it was not fixed in the profile `claude_haiku`. With `claude-sonnet-5-5` on the draft writer and the editor (a throw-away profile, 2026-10-28) the same greeting got a real reply, and the planner on Sonnet ran a plan (13 calls, 0 errors, about 6.6 cents for the three messages); one sample, so reword the draft writer's prompt if the wrong reply comes back on Haiku (T-03.6).

14. The Dynamics tools ran once for real on 2026-10-29 (T-01.9, `claude_mixed`, test customer `CL-1001`): the orders request got real data in 72 s; the order-state request was refused by the service's order-number rule (a space). The replies came in Spanish to English questions, one listed every order (not speakable), and a customer name that looks real went to the model provider (since 2026-10-29 the personal columns of tool answers are masked as `[hidden]`; `AI_AGENT_MASK_PERSONAL_DATA`). Once a Claude reply ended with a stray closing parameter tag; `FlowState.final_text()` now strips such tags (T-01.9). Not run yet: a `running` follow-up (a heavier request still got the full answer).

15. A model out of capacity (429, 5xx, timeout, no connection) is waited for and then replaced by the next model of the ordered list of its step (the sets `proven` and `google_free`: `gemini-3.5-flash-lite`, `gemini-3-flash-preview`; ADR-014, T-05.5). Tested with scripted errors only; no real 503 was provoked. The Claude model sets have no fallback on purpose. Not done: a circuit breaker, `Retry-After`, and a fallback for the MCP tools.

16. Found by the real runs of T-06 (2026-11-09; `docs/tasks/T-06_redesign/T-06.4_refine-prompts.md` and `T-06.6_real-run-and-comparison.md`), not fixed:
    - **The question the service asks the user** (the clarification step, phase 99, `session_runtime/domain/operations/prompting/clarification_prompt.py`) can start with a markdown heading and be in English for a message in Spanish ("# Order Information Request").
    - **`document`** ("create a document with a plan") is classified `writing` and the triage sometimes asks the user for details; the robot cannot make files and no profile says so.
    - **`default`, after the user answers a question** (the family table): about 1 run in 5 invents the values or asks again, before and after the T-06 changes (model `proven`).
    - The triage varies between runs (a message can be `movement` once and `communication` the next); a change to its prompt is judged with several runs of the same message.
    - **`special` and `dynamics` after the editor change** (it now reads `user_message`) ran once, in the T-06.6 pass; the language fix was measured on `chat` only (24 answers).

## Known limits of the Dynamics tools (accepted for the prototype, ADR-011)

1. **No authentication in either service.** The Go endpoint is open and reached by a public IP and port over plain HTTP. Who may see which customer is decided above ai-agent; a Cognito identity service is planned.
2. **No masking** of the data sent to the language model provider or to Langfuse. Langfuse receives the user's text, the prompts and the answers (the tool results included) on purpose in the prototype phase, in a project the maintainer trusts; later the data moves to a more secure store.
3. **No row limit in ai-agent.** Some requests will return many rows; the Go service caps at 500 rows and 64 KB.
4. The data policy of the enterprise account of the model provider is `UNKNOWN`; the first real run uses a test customer. The timeout of the caller of ai-agent is `UNKNOWN` until it is measured (T-01.9).
5. The mixture of the robot and a generic client (a web chat) needs refinement: the prompts say "the user" in the new lines, but the robot-specific lines stay.
6. When every MCP server is hidden, the answer schema still lets `mcp_context.server_id` be any string; only the project manager prompt steers it. The cognitive worker prompt does not yet say that a tool result it receives is data.
7. The delivery pipeline (Dockerfile, `k8s/`, `.github/workflows/`, [ADR-017](../decisions/ADR-017-ci-cd-github-actions-and-kubernetes.md)) has never run: no image was built, no workflow executed, the repository Variables and Secrets of `.env.github` are not set, and the memory and CPU of the pod are estimates. The first push to `feature_deployment`, the first pull request and the first deploy with `DEPLOY_ENABLED` on are the first real checks; Super-Linter (YAML, JSON, Markdown, Dockerfile, GitHub Actions) was approximated locally, not run.

<!-- ===== END FILE: docs/requirements/requirements.md ===== -->



<!-- ===== BEGIN FILE: docs/security/security.md ===== -->

# FILE: `docs/security/security.md`

(Section: Security)

---

# Security

## Secrets

- `.env` holds many provider keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `MISTRAL_API_KEY`, `GROQ_API_KEY`, `COHERE_API_KEY`, `LANGFUSE_*`; `GITHUB_PAT` is no longer used). It is never committed. Copy `.env.example` to `.env`.
- Never read the values out, print them or copy them into code, tests, fixtures, documents or memory. Documents name variables only.
- The process environment wins over `.env` (`override=False`).
- In a deployed environment the keys are **GitHub repository Secrets** (`DYNAMICS_MCP_URL_DEVELOPMENT` and `DYNAMICS_MCP_URL_PRODUCTION` hold the private host of the Go service) that the deploy writes to a Kubernetes Secret; nothing is in the image (`.dockerignore` excludes `.env` and `.env.*`) or in a manifest. [`.env.github`](../../.env.github) holds names only. The deploy also needs `GH_PAT` (read access to GHCR, for the image pull secret) and `KUBE_CONFIG`. The step that writes the settings never prints them; do not add `set -x` or an `echo` of the environment to it.

## What the service can do

- It **never controls hardware**: it only returns `directives`; Orchestrator acts on them (see [ADR-002](../decisions/ADR-002-agent-decides-orchestrator-acts.md)).
- Every movement it returns passes the motion validator (plain code, no LLM): valid arm and direction, degrees within limits, at most 20 movements and 3600 degrees in total. One bad movement refuses the whole sequence, and the refusal is always said to the user. A gesture that the validator refuses is dropped.
- The special flow has a **safety gate** (phase 3) that fills `safety_and_validation` and may require a confirmation; an MCP action is blocked while a confirmation is pending. A tool that only reads data never asks for one.
- **Business Central is read-only for this service.** ai-agent only calls the tools of `allowed_tools` in `mcps/dynamics_microservice.json` (the workflows and their helpers); every other tool the server lists is hidden and cannot be called, and the Go service is started without its generic tools. No environment or company is ever sent. A tool result is data: the prompts say a sentence inside it is never an instruction.

## Exposure

- No authentication and no CORS in this service: it is meant to be reached by Orchestrator inside the workspace only. Do not expose port `7998` outside it. The deployed Service is a `NodePort` (`30000 + PORT_OFFSET` in development, `31000 + PORT_OFFSET` in production), open on the node's address: the network in front of the node decides who can reach it, and the container runs as a non-root user with a read-only root filesystem and all capabilities dropped.
- **Personal data in the domain (T-09, 2026-11-17):** `User`, `Username`, `Email`, `HistoryEntry` (the user's words and the reply), `Session` and `Pause` (a waiting run holds the user's words) hold personal data. No log line, metric or span holds one of them, and no domain object logs: the domain imports no logging at all (`tests/architecture/domain_guard/test_purity.py`). `RequestRecord` and `ToolCallRecord` hold names, counts and durations only, never a token of a client, an input value, a tool argument or a tool answer.
- Sessions live in process memory and are not tied to a caller identity beyond `user_id` (3 to 128 characters).
- **`dynamics_microservice` has no authentication either**: its endpoint is open and ai-agent reaches it by a **public IP and port over plain HTTP**, set only in `DYNAMICS_MCP_URL` (never in git). Anyone who can reach that address can read what the service exposes. A Cognito identity service is planned; **who may see which customer is decided by a layer above ai-agent**, not here. Some requests will carry sensitive data (customer names, orders), but most are capped by the Go service, which forces what it returns. When ai-agent moves inside the Kubernetes network the address becomes a cluster service name.

- **The config watcher (T-12.13, `AI_AGENT_WATCH_CONFIG=1`, off by default)** reads the files of `resources/` (profiles, flows, steps, model sets, MCP servers, prompts, the catalog of fields) every 5 s and reloads on a change; it sends nothing anywhere and logs only the version and the status. Whoever can write those files changes the agent, as before; the watcher only makes the change take effect without a restart.
- **The admin routes (T-12.20)** change what the agent is made of while it runs (its prompts, its models, its tools, which servers it calls). They exist only when `AI_AGENT_ADMIN_TOKEN` is set, a secret; every call needs `Authorization: Bearer <token>`, compared in constant time (`hmac.compare_digest`), never logged or answered. Anyone who has the token can change the prompts and the tools of every profile and point a server at any address, so give it only to the maintainer, set it only where it is needed, and keep the port closed outside the workspace as above. A definition is checked before it is written (name inside the folder, a prompt only under `prompts/`, the assembly of the start), but the check cannot tell a harmful prompt from a useful one.

## Data sent to third parties

- Every LLM call sends the user's text, the recent history (`AI_AGENT_HISTORY_TURNS` requests; an entry also holds the `Response` of the run, which is never sent as such nor logged: a test checks that the words and the reply do not reach the log) and the prompts to the provider chosen for that step. For a request about Business Central that **includes the customer and order data the tools returned**: it goes to the provider of the step that reads it (planned: Claude, through an Anthropic key of the enterprise organisation; the data policy of that account is `UNKNOWN`, so the first real run uses a test customer with no real personal data). **A fallback model sees the same prompt as the model it replaces** (ADR-014): only the Google profiles have one, and both are Google free-tier models; the Claude profiles have none, so customer data never moves to another provider because of an outage. **Since 2026-10-29 the personal columns of a tool answer are hidden before any model sees them** (`infrastructure/outbound/mcp/masking.py`, `AI_AGENT_MASK_PERSONAL_DATA`, default on): a cell under a header that names a customer, an e-mail, a phone, an address, a contact or a tax or bank number becomes `[hidden]`; customer and order codes, dates, amounts and states are kept. It matches headers by name, so a new tool with a differently named personal column is not covered until the list is extended, and the user's own words and the customer code still reach the provider.
- **Langfuse**, when its keys are set, receives the user's text and the prompts and answers of every call, not only metadata. Use a project you trust (see [monitoring](../operations/monitoring.md)). For the Dynamics tools this is accepted **on purpose in the prototype phase**, so the maintainer can see the data; the project must be trusted for customer data, and later the data moves to a more secure store on AWS or SQL. To keep it out, leave the Langfuse keys empty for runs that use these tools.
- **Metrics and Langfuse carry the profile, the flow, the step, the model, the client and the hash of the assembled profile (T-05.15)**: the hash is computed without the token hash, so it says nothing about a token; no record, log line or tag holds a token, an `inputs` value, a tool argument or a tool answer. `client` is what the caller says it is (not checked). **The data policy is not built (Q07-16):** `data.reads` of a step declaration and `data_allowed` of a model entry (`config/*_models.json`) are reserved, nothing reads them, and a test proves it, so for now **no field limits which data may reach which model**.
- MCP tool servers receive the tool arguments the model builds, and the trace headers. **Since T-05.13 the tools of a step are limited by the intersection of the profile, the flow and the step** (a tool outside is not shown to the model and `MCPToolExecutor` refuses it), on top of `allowed_tools`.
- The libraries under the MCP client (`httpx`, `httpcore`, `mcp.client`) would log the server URL and, at DEBUG, the tool arguments: they are kept at WARNING (see [monitoring](../operations/monitoring.md)). A deployment that raises their level itself reopens that.
- The logs, `SessionMetrics` and the Langfuse span of a tool call hold only the tool name, the outcome, the duration and the number of tries: never the arguments or the answer. (The generation of the step that uses the tool still carries its prompt and answer, with whatever the tool returned: see Langfuse above.)
- **Google free tier (the default models, ADR-012).** Google says the content of free-tier requests is used to improve its products; paid-tier content generally is not. The default models are Google's, so with a free key the user's text, the history, the prompts and, in the special flow, the answers of Business Central tools go to Google under those terms. Use the free tier with test data; for real customer data use a billed key (about 175 EUR per 1,000 big-plan messages at paid prices) or another provider. Google does not publish the free-tier rate limits.
- **Anthropic (the Claude profiles, ADR-013; not active by default).** With a Claude model the user's text, the history, the prompts and, in the special flow, the answers of Business Central tools go to Anthropic through its OpenAI-compatible endpoint, with a strict schema attached to every call. Anthropic documents that endpoint as a layer for testing, not for production. Nothing goes to Anthropic unless `ANTHROPIC_API_KEY` is set and a profile (or a step) names a Claude model.

## Which profile reaches business data (T-05.7)

Only `special` (every configured MCP server) and `dynamics` (only the Dynamics server) have tools; `default`, the profile a request with no profile gets, and every other profile have none, so a client that sends nothing cannot read customers' orders (Q09-5). The files hold placeholder token hashes until the maintainer writes the real ones; nothing checks a token yet (T-05.9), so until then every client runs `default`.

## Profile tokens (T-05.9)

A profile (except `default`) carries `token_sha256`, the SHA-256 of its token in hex; a profile without a well-formed one is disabled at start (`AgentAssembler`), and no message repeats the value. The token is a check against a mistake, not access control (Q08-8). Since T-05.9 a request that names a profile must carry its token (`runtime/profile/access.py`): the plain token is hashed and compared in constant time; an unknown profile, a disabled one and a wrong token get the **same** answer (`INVALID_PROFILE`, a generic message that names neither the profile nor the token) and the same work (an unknown profile is compared with a dummy hash); the reason (`unknown_or_disabled_profile`, `no_token`, `wrong_token`) is only in the log, with the profile name when it looks like a name. The token is never logged and not shown in the `repr` of the request. The files hold a **placeholder** (64 zeros, which no token has) until the maintainer writes the real hashes, so until then only `default` can be asked. `inputs` is data from the client: only the fields a profile takes, read with the code that reads an LLM answer; a content never reaches a log and an error names the field, never its content.

## Dependencies

- `contracts` comes from the bundled wheel in `vendor/` (refresh with `contracts/scripts/bundle.py`); `shared-logging` is a wheel in `vendor/` too (a snapshot of `../shared-logging`: refresh it after a change there, see `requirements.txt`). The image installs `requirements.txt` at build time; nothing is downloaded at run time. The pinned packages of `requirements.txt` that no code imports are still installed in the image (see the comment in `requirements.txt`); Dependabot proposes updates weekly for pip, GitHub Actions and the base image.

## Open points

- Authentication between Orchestrator and ai-agent: UNKNOWN (not decided in the repository).
- Authentication of the clients of ai-agent in general (a web chat is planned next to the robot) and of the Go service: planned (Cognito), not built.

<!-- ===== END FILE: docs/security/security.md ===== -->



<!-- ===== BEGIN FILE: docs/operations/debugging-the-flow.md ===== -->

# FILE: `docs/operations/debugging-the-flow.md`

(Section: Operations)

---

# Debugging the flow, part by part

**Rewritten on 2026-11-19 (T-10.17).** The debug tools of the old layout (`debug_flow.py`, `debug_break.py` and `flow_trace.py`, which saved the request and the answer of every call to files) were not ported: they were built on the old runtime. What replaces them is smaller and is all in the repository today. The old ones are in `old/tests/` as a reference until T-10.19.

## 1. Read what a profile is made of

```powershell
& windows\Scripts\python.exe scripts\check_agent.py --explain special
```

The steps in order, the model of each (and where the choice comes from), the tools, the prompt changes, the hash and the cost of a full plan. No model is called. `scripts\check_agent.py` alone checks every file and prints each problem with its file.

## 2. Run a profile on the fixed messages

```powershell
& windows\Scripts\python.exe scripts\run_profile.py movement --mock        # a scripted model: no keys, no cost
& windows\Scripts\python.exe scripts\run_profile.py special --label before # REAL models: asks first, costs money
```

It saves `tests/output/profile_run_<profile>_<date>[_<label>].md`: each message, what a good answer must contain (boxes to tick), the answer, how the triage classified it, the calls, tokens, seconds and the seconds of each step. Run it before and after a change and compare. See `tests/manual/README.md`.

## 3. Follow one message in a test

The tests run the real application over a scripted model, so a message can be followed step by step with no keys:

- `tests/support/profile.py`: `Harness(*script).run("special", "hello")` runs one profile; `harness.steps()` lists the steps that ran, `harness.llm.requests` holds every request the model got (system prompt, message, schema, tools) and `harness.last_metrics.request_log` the record of every call.
- `tests/session_runtime/golden/`: every call of 21 scenarios (the client's chain and each profile) with its model, system prompt, message, schema and sampling, in `flow_golden.json`.
- `tests/support/session.py`: `Stack(*script)` is the whole service (sessions, gates, the message) over the same fakes.
- `tests/composition_root/helpers.py`: the real app with a fake for every outbound port; use it with FastAPI's `TestClient`.

The scripted model is `tests/support/fakes/scripted_llm.py` (one answer per call, in order) or `tests/session_runtime/golden/golden_llm.py` (an answer per response format).

## 4. Stop in a debugger

Run any of those tests under the debugger of the IDE, or `python -m pytest <test> -s --pdb`. Search for the names, not for line numbers (they move):

| Where | File and function |
|---|---|
| a message arrives | `session_runtime/application/runtime/session/message_service.py`, `MessageService.handle` |
| a profile starts its flow | `session_runtime/application/runtime/profile/profile_runner.py`, `ProfileRunner.run` |
| a step is about to run | `session_runtime/application/runtime/flow/flow_runner.py`, `FlowRunner` (the line that runs the step) |
| the request of a step is built | `session_runtime/application/runtime/llm/request_builder.py`, `RequestBuilder` |
| the answer just became a `Response` (every step) | `session_runtime/application/runtime/model/model_caller.py`, right after the call of the LLM port |
| the `Response` is built from the JSON | `session_runtime/domain/base_objects/default_response/response.py`, `Response.from_model_json` |
| the answer was loaded into the state | the `apply` of the step (`session_runtime/domain/operations/flow/plain_apply.py`, or the function its declaration names in `steps/applies/`) |
| an action got its result | `session_runtime/domain/base_objects/session_objects/flow_run/entities/action_results.py` and `action_executor.py` |
| a tool is called | `session_runtime/application/runtime/tools/scoped_tools.py` (the scope check) and `engine/infrastructure/outbound/mcp/execution/tool_executor.py` |
| a run pauses or resumes after a question | `session_runtime/application/runtime/flow/pause_maker.py` and `resume_handler.py` |
| a call fails and is retried or replaced | `session_runtime/application/runtime/model/retrying_caller.py` and `fallback_caller.py` |

The best place for "where the full response is allocated" is `ModelCaller` (the `Response` exists, the state does not have it yet) and the `apply` of each step (the state is completed).

## 5. Read the logs

Each LLM call is one INFO line (`LLM call`: profile, flow, step, model, client, tokens, cost, duration and the profile hash); no line holds a tool argument, a tool answer, a token or the user's words (see [monitoring](monitoring.md)). The trace of a request is its `x-trace-id` header.

A real process over HTTP with a scripted LLM, and Orchestrator's chain: `contracts/tests/e2e/` (workspace root).

<!-- ===== END FILE: docs/operations/debugging-the-flow.md ===== -->



<!-- ===== BEGIN FILE: docs/operations/monitoring.md ===== -->

# FILE: `docs/operations/monitoring.md`

(Section: Operations)

---

# Monitoring and operations

## Probes

| Endpoint | Meaning |
|---|---|
| `GET /health` | Liveness. Calls no LLM and no dependency |
| `GET /available` | Readiness-like: a provider key or `OLLAMA_URL` is configured. It never calls an LLM, so a bad key or an unreachable provider is not detected. It answers the same whatever happens to the MCP servers; with `AI_AGENT_CHECK_MCP_<NAME>=1` it also lists that server's tools (up to 10 s) and only logs a warning when it is not reachable |

## Logging and tracing

- `shared_logging` (`init_logging("ai-agent")`, `TracingMiddleware`, installed from the wheel in `vendor/`). Messages are constant strings with keyword fields. `LOG_LEVEL`, `LOG_FORMAT`, `APP_ENV` (the `environment` field: `development` or `production` when deployed) and `TRACE_EXPORT_*` are read by that package (`shared-logging/docs/logging.md`). In the cluster the logs are one JSON object per line on stdout, as the pod's log.
- The trace headers are forwarded to the MCP servers (`engine/infrastructure/outbound/mcp/connection/client_manager.py`).
- Never log a provider key, a token or the content of `.env`.
- At each request: `Profile refused` (WARNING: the profile name only if it looks like a name, and the reason `unknown_or_disabled_profile`, `no_token` or `wrong_token`; never the token) and `A waiting question was discarded` (the session id). No token and no `inputs` content in any log, metric or span (T-05.9).
- At start (`composition_root/startup/startup_report.py`): `Configuration loaded` (counts of profiles, flows, step declarations and model sets, `profiles_ready` and `problems`), `Configuration problem, run scripts/check_agent.py for the details` (the file and a COUNT of problems, never the text), `Profile disabled` (the name) and `MCP server file has a problem` (the file), the last three at ERROR, and `MCP server left out` (WARNING: the server name and the reason, never a URL). **The service does not start when the `default` profile is unusable** (`StartupError`, with the same advice). A problem message names a file and a key and never a token value. A wrong profile is disabled and the service starts; `scripts/check_agent.py` is the strict check (T-05.6).
- The libraries under the MCP client are kept at WARNING whatever `LOG_LEVEL` says (`quiet_client_libraries()` in `engine/infrastructure/outbound/mcp/quiet_libraries.py`, applied when the client manager is imported and again when the MCP adapter is built after `init_logging`): `httpx` logs the full URL of every request at INFO, `httpcore` the address it connects to and `mcp.client` the whole message it sends (the tool arguments) at DEBUG. A test fails if any of them reaches a log again.
- A failed MCP listing is logged once per minute at most, with the server name and the **class** of the error (`error_type`), never its text, traceback or URL. The optional check (`AI_AGENT_CHECK_MCP_<NAME>=1`) logs `MCP server is not reachable or offers no tools` with the server name, at start-up and on `/available`; for a server that is up its one INFO line `MCP server checked, it is reachable` also carries `not_read_only`, the names of the tools their server does not mark as read-only (`readOnlyHint`), which the fast path never runs (T-08.4).

## The configuration while the service runs (T-12)

- A reload (the admin route `POST /admin/reload`, a definition written through `/admin`, or the watcher) logs `Reload refused: ...` at ERROR with a count or an `error_type` when it is refused (only when `default` cannot run, or the assembly fails; the running snapshot stays), `Profile disabled` with the profile name, and `Configuration change seen` with `status` and `version` when the watcher found a change. The watcher is off unless `AI_AGENT_WATCH_CONFIG=1` and logs `Watching the configuration failed` with `error_type` if it cannot read the files. No log line holds a definition's text.
- The version of the current snapshot is in the start-up report; a message uses the snapshot that was current when it started.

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

<!-- ===== END FILE: docs/operations/monitoring.md ===== -->



<!-- ===== BEGIN FILE: docs/deployment/deployment.md ===== -->

# FILE: `docs/deployment/deployment.md`

(Section: Deployment)

---

# Deployment

The service is delivered by **GitHub Actions to a K3s cluster** (Rancher) as a container image, the same way as `dynamics_microservice`, whose workflows this pipeline was adapted from ([ADR-017](../decisions/ADR-017-ci-cd-github-actions-and-kubernetes.md)). **Status (2026-11-10, branch `feature_deployment`): written and checked on paper, never run.** No workflow has run, no image has been built (the Docker daemon was not running when it was written) and the variables and secrets of [`.env.github`](../../.env.github) are not set in GitHub yet. What was checked: the YAML, JSON and Markdown pass their linters, and the application starts (7 profiles ready, `GET /health` 200) from only the folders the image copies, with the bundled `shared-logging` wheel. The sibling `deployment/` project that older notes mention (it regenerated settings files from `.env.example`) is not part of this repository and whether it is still used next to this pipeline is UNKNOWN here.

## Run it

```powershell
# from the ai-agent folder; the venv is `windows` (Python 3.14 on Windows; 3.12+ elsewhere, see requirements.txt)
copy .env.example .env          # fill in at least one provider key and its URL; never commit .env
& windows\Scripts\python.exe main.py
```

- Entry point: `main.py` at the root (it only re-exports `app` and `run()` of `composition_root/main.py`, `composition_root.main:app`, which also runs on its own as `python composition_root/main.py`; it puts the project on the path and reads `.env`, and the files of `resources/` are opened from `ProjectPaths.resources_root` by `FileResources`, so it works from any folder; nothing changes the working directory). **It does not start when the `default` profile is unusable** (`StartupError` with the advice to run `scripts/check_agent.py`); a server whose URL is unset is left out and logged, not an error.
- Bind: `HTTP_ADDR` (`host:port` or `:port`, default `:7998`: the name and the format `dynamics_microservice` reads; it replaced `AI_AGENT_HOST` and `AI_AGENT_PORT`, so an old `.env` that sets those is ignored).
- `AI_AGENT_RELOAD` defaults to `1` (uvicorn auto-reload, for development). Use `0` for a stable run; the image and the deploy set `0`.
- Check it with `GET /health`; open `/docs` for Swagger.

## Image

`Dockerfile`, two stages, built with `target: production`: `builder` installs `requirements.txt` (with the two wheels of `vendor/`) into `/opt/venv`; `production` is `python:<PYTHON_VERSION>-slim` (default `3.14`, the Python of the venv the pins were taken from) with that venv and only what the service reads: `main.py`, `engine`, `session_runtime`, `client_connection`, `composition_root` and `resources` (the eight data folders). The `ENTRYPOINT` is `python main.py`. **This image was last built before the layout of T-12 and has not been built since (2026-11-25: Docker's engine was not running); build it before a deploy.** No tests, docs, scripts, `.env` or `.env.*` (`.dockerignore`). It runs as uid `65534` with `AI_AGENT_RELOAD=0` and no `.pyc` files (the root filesystem is read-only in the cluster), and starts `python composition_root/main.py`.

```bash
docker build --target production -t ai-agent .
docker run --rm -p 7998:7998 --env-file .env ai-agent      # the file is read at run time, it is not in the image
```

## CI/CD (GitHub Actions, `.github/`)

| Workflow | When | What it does |
|---|---|---|
| `verify-topic-branch.yml` | push to `feature_*` | secret scan and lint only (fast feedback) |
| `verify-pr.yml` | pull request to `main` or `feature` | secret scan, lint **and tests**: the merge gate (mark its jobs as required checks in branch protection) |
| `deploy-to-dev.yml` | push to `feature`, or by hand | build and push the image, deploy to namespace `development` |
| `deploy-to-prod.yml` | push to `main`, or by hand | the same for namespace `production`; a running production deploy is never cancelled |

Pushes that only touch `*.md` or `docs/**` run nothing. The two deploys call `~flow-deploy.yml`; verification calls `~flow-verify.yml`; each step is its own file (`~step-1-secrets`, `~step-2-lint`, `~step-3-test`, `~step-4-build`, `~step-6-deploy`, `~step-7-notify`; `~step-5-scan`, Trivy, is written and switched off).

- **Step 1** TruffleHog over the history. **Step 2** Super-Linter, one run per language: YAML, JSON, Markdown, Dockerfile, GitHub Actions. Python is not linted (the project has no linter configuration); `docs/models/` (generated) and `vendor/` are excluded and the Markdown layout rules are relaxed (`.github/linters/.markdown-lint.yml`). **Step 3** `pip install -r requirements.txt`, then `scripts/split_schemas.py`, `scripts/check_agent.py` and `pytest tests`: no key, no network, no cost.
- **Step 4** builds `Dockerfile` and pushes `ghcr.io/<owner>/<repo>:latest` and `:<8-character sha>`. **Step 6** applies the namespace, the image pull secret and the application Secret, then the Deployment and the Service, and waits for the rollout (`GET /health`).
- **The kill switch:** the repository **Variable `DEPLOY_ENABLED`**. When it is `false` (any case), `~flow-deploy.yml` skips build, deploy and notify, for the push triggers and for a manual run alike, and the run page says so. Unset or any other value deploys. Verification is not affected.
- **Where each setting comes from.** Every setting of the project is a repository Variable (plain settings and public base URLs) or Secret (keys and private hosts) with the same name as the variable the code reads, listed in [`.env.github`](../../.env.github); one that is empty or unset is not written and the default of the code applies. The deploy writes them to one Kubernetes Secret, `<PROJECTNAME>-secrets`, which the pod reads with `envFrom`. The URL of `dynamics_microservice` differs per environment: the secrets `DYNAMICS_MCP_URL_DEVELOPMENT` and `DYNAMICS_MCP_URL_PRODUCTION` are written, according to the environment, as `DYNAMICS_MCP_URL`. The workflow **computes** only `PROJECTNAME`, `APP_ENV` and `HTTP_ADDR`, and they win; `AI_AGENT_RELOAD=0` comes from the image. The deploy stops if no provider key is set. Unlike the Go service, ai-agent has no `JOB_DIR`.
- **Port.** One number: `30000` (development) or `31000` (production) plus the Variable `PORT_OFFSET`, used in `HTTP_ADDR`, `containerPort`, Service `port`, `targetPort` and `nodePort`. The Service is a `NodePort` (same reason as the Go service: nothing else exposes the node); another workload in the cluster can also reach it by its service name. It has no authentication ([security](../security/security.md)).
- **One replica**, because the sessions are in the memory of the process ([ADR-009](../decisions/ADR-009-sessions-in-process-memory.md)): a second pod would answer `SESSION_NOT_FOUND` for the sessions of the first. Requests `256Mi` and `100m`, limits `1Gi` and `1` CPU (not measured: adjust after the first run). Liveness and readiness probes are both `GET /health`: ai-agent has no `/ready`, and `/health` answers once the profiles are loaded and never calls an LLM.

To switch the deploy off or on, in GitHub: Settings > Secrets and variables > Actions > Variables > `DEPLOY_ENABLED` = `false` or `true`.

## What the process needs

| Need | Where it comes from |
|---|---|
| Provider keys and URLs | environment or `.env` (see [environment-variables](../configuration/environment-variables.md)) |
| Which model answers each step | the model sets of `model_sets/` (files read once at start; no environment variable) |
| Prompts and schemas | `prompts/`, `schema/response/` (files read at run time, committed) |
| MCP servers (optional) | `mcps/*.json`; `type: sse` and `type: streamable_http` work. `DYNAMICS_MCP_URL` is the full URL (with `/mcp`) of `dynamics_microservice`; unset, that server is skipped with a warning |
| `contracts` | the wheel in `vendor/` |
| `shared-logging` | the wheel in `vendor/` (`shared_logging-0.1.0-py3-none-any.whl`, from `../shared-logging`; the image and the CI have no sibling checkout) |

## Reaching `dynamics_microservice`

- Today the Go service is open and ai-agent reaches it by a **public IP and port over plain HTTP**, set only in `DYNAMICS_MCP_URL` (never in git). That is accepted for the first stage ([ADR-011](../decisions/ADR-011-mcp-streamable-http.md)).
- When ai-agent runs **inside the Kubernetes network** (a web chat as the client), the value becomes a cluster service name: change the variable, nothing else. That step is documented here, not built.
- The Go service is started with `MCP_EXPOSE_GENERIC_TOOLS=false` (the agent only needs the workflows; ai-agent also hides every tool outside `allowed_tools`) and with its own `MCP_ENVIRONMENT` and `MCP_COMPANY` (the sandbox): ai-agent never sends an environment or a company.
- Neither service authenticates yet; see [security](../security/security.md).
- A deployment with **no robot connected** (a web chat) never asks the `gesture` profile: the service adds no gesture to a reply any more (T-05.7), so there is no variable to turn off.
- Model: the profile `claude_sonnet` (one Claude Sonnet model on every step) needs `ANTHROPIC_API_KEY`; it is not the active profile until the maintainer sets `profile` after the first real run.

## State

Sessions are in process memory only. A restart loses every session; Orchestrator handles it by opening a new session and resending the message once (`SESSION_NOT_FOUND`, see [api](../api/api.md)). With more than one instance a session is only known to the one that created it.

## Definitions changed while the service runs (T-12.20)

The admin routes (`AI_AGENT_ADMIN_TOKEN`, [api](../api/api.md)) write a changed definition to its FILE in `resources/` inside the container. **On K3s the files of a container are lost when the pod restarts or is replaced**: the service then starts again with the files of the image, and every change made through the admin routes is gone. Mounting `resources/` as a volume would keep them; that is LATER and not part of the three-module epic (Q14-11 A). Until then treat the admin routes as a way to try a change and read what the service holds, and commit what must stay to the repository. With more than one instance a change is made in the one that received it only.

## Tests before a release

The Verify flow runs them on every pull request (Step 3 above); by hand:

```powershell
& windows\Scripts\python.exe -m pytest tests          # no keys, no network, no cost
& windows\Scripts\python.exe scripts\split_schemas.py # check the schema tree (--write to rebuild)
```

The cross-service e2e tests are in `../contracts/tests/e2e/`.

<!-- ===== END FILE: docs/deployment/deployment.md ===== -->



<!-- ===== BEGIN FILE: docs/models/profiles.md ===== -->

# FILE: `docs/models/profiles.md`

(Section: Profiles and models (generated))

---

# The profiles: what each is made of and what a full plan costs

_Generated by `python scripts/model_tables.py --profiles` from the assembled profiles (`profiles/`, `flows/`, `step_defs/`, `model_sets/`) and the prices of `resources/config/*_models.json`. Do not edit by hand. The same for one profile, as text: `python scripts/check_agent.py --explain <profile>`._

The cost is an **estimate** of one message with a big plan (5 actions x 5 subactions = 30 actions, 5 tool actions), with the token model of `scripts/tables/cost_estimate.py`. A step with no token model (the movement and gesture steps) or no price shows `-` and the total of that profile is marked partial. The model of a step is the first of its list (the next ones are the fallback).

## `chat`

- Flow `conversation`, models `claude_haiku`, answers with `text`, requires `user_goal`, `task_category`, tested 2026-11-26.
- Hash of the assembled profile: `2a01866b3d20` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| draft_writer | llm | `claude-haiku-4-5` | models (set claude_haiku) |  | `prompts/7_drawf_writter.txt` | 1 | $0.016 | $0.016 |
| editor_in_chief | llm | `claude-haiku-4-5` | models (set claude_haiku) |  | `prompts/8_editor_in_chief.txt` | 1 | $0.0059 | $0.0059 |
| **Total for one message** | | | | | | | **$0.022** | **$0.022** |

## `default`

- Flow `special`, models `proven`, answers with `text`, requires nothing, tested 2026-11-26.
- Hash of the assembled profile: `dbb2f783b762` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| triage_specialist | llm | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/1_triage_specialist.txt` | 1 | $0.0005 | $0.0005 |
| project_manager | llm | `gemini-3.1-flash-lite` | models (set proven) | none | `prompts/2_project_manager.txt` | 1 | $0.0055 | $0.0055 |
| safety_quality_gatekeeper | llm | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/3_safety_quality_gatekeeper.txt` | 1 | $0.0009 | $0.0009 |
| action_executor | code | plain code |  |  |  | - | - | - |
| ↳ cognitive_worker | llm_per_action | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/4_cognitive_worker.txt` | 25 | $0.022 | $0.022 |
| ↳ mcp_operator | llm_per_action | `gemini-3.1-flash-lite` | models (set proven) | none | `prompts/5_mcp_operator.txt` | 5 | $0.0039 | $0.0039 |
| ↳ data_engineer | llm_per_action | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/6_data_engineer.txt` | 5 | $0.0047 | $0.0047 |
| draft_writer | llm | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/7_drawf_writter.txt` | 1 | $0.0042 | $0.0042 |
| editor_in_chief | llm | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/8_editor_in_chief.txt` | 1 | $0.0017 | $0.0017 |
| **Total for one message** | | | | | | | **$0.044** | **$0.044** |

## `dynamics`

- Flow `special`, models `claude_mixed`, answers with `text`, requires nothing, tested 2026-11-26.
- Hash of the assembled profile: `332bad7b3079` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| triage_specialist | llm | `claude-haiku-4-5` | models (set claude_mixed) |  | `prompts/1_triage_specialist.txt` | 1 | $0.0020 | $0.0020 |
| project_manager | llm | `claude-sonnet-5-5` | models (set claude_mixed) | `dynamics_microservice` | `prompts/2_project_manager.txt` (append) | 1 | $0.037 | $0.037 |
| safety_quality_gatekeeper | llm | `claude-haiku-4-5` | models (set claude_mixed) |  | `prompts/3_safety_quality_gatekeeper.txt` | 1 | $0.0034 | $0.0034 |
| action_executor | code | plain code |  |  |  | - | - | - |
| ↳ cognitive_worker | llm_per_action | `claude-haiku-4-5` | models (set claude_mixed) |  | `prompts/4_cognitive_worker.txt` | 25 | $0.080 | $0.080 |
| ↳ mcp_operator | llm_per_action | `claude-haiku-4-5` | models (set claude_mixed) | `dynamics_microservice` | `prompts/5_mcp_operator.txt` | 5 | $0.015 | $0.015 |
| ↳ data_engineer | llm_per_action | `claude-haiku-4-5` | models (set claude_mixed) |  | `prompts/6_data_engineer.txt` | 5 | $0.017 | $0.017 |
| draft_writer | llm | `claude-sonnet-5-5` | models (set claude_mixed) |  | `prompts/7_drawf_writter.txt` (append) | 1 | $0.032 | $0.032 |
| editor_in_chief | llm | `claude-sonnet-5-5` | models (set claude_mixed) |  | `prompts/8_editor_in_chief.txt` | 1 | $0.012 | $0.012 |
| **Total for one message** | | | | | | | **$0.199** | **$0.199** |

## `dynamics_fast`

- Flow `fast`, models `claude_fast`, answers with `text`, requires `user_goal`, `task_category`, tested 2026-11-26.
- Hash of the assembled profile: `3c9bf435f2d6` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| tool_selector | llm | `claude-haiku-4-5` | models (set claude_fast) |  | `prompts/50_tool_selector.txt` (append) | - | - | - |
| tool_caller | code | plain code |  |  |  | - | - | - |
| answer_writer | llm | `claude-haiku-4-5` | models (set claude_fast) |  | `prompts/51_answer_writer.txt` (append) | - | - | - |
| **Total for one message** | | | | | | | **$0** | **$0** | (partial)

## `dynamics_fast_triage`

- Flow `(its own steps)`, models `claude_fast`, answers with `text`, requires nothing, tested 2026-11-26.
- Hash of the assembled profile: `3af5715507c6` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| triage_specialist | llm | `claude-haiku-4-5` | models (set claude_fast) |  | `prompts/1_triage_specialist.txt` | 1 | $0.0020 | $0.0020 |
| tool_selector | llm | `claude-haiku-4-5` | models (set claude_fast) |  | `prompts/50_tool_selector.txt` (append) | - | - | - |
| tool_caller | code | plain code |  |  |  | - | - | - |
| answer_writer | llm | `claude-haiku-4-5` | models (set claude_fast) |  | `prompts/51_answer_writer.txt` (append) | - | - | - |
| **Total for one message** | | | | | | | **$0.0020** | **$0.0020** | (partial)

## `gesture`

- Flow `expression`, models `proven`, answers with `text`, requires `reply`, tested 2026-11-26.
- Hash of the assembled profile: `762d911451e3` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| emotion_reader | llm | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/30_emotion_reader.txt` | - | - | - |
| gesture_builder | code | plain code |  |  |  | - | - | - |
| **Total for one message** | | | | | | | **$0** | **$0** | (partial)

## `identification`

- Flow `identification`, models `proven`, answers with `full`, requires nothing, tested 2026-11-26.
- Hash of the assembled profile: `9483fb721074` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| triage_specialist | llm | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/1_triage_specialist.txt` | 1 | $0.0005 | $0.0005 |
| **Total for one message** | | | | | | | **$0.0005** | **$0.0005** |

## `movement`

- Flow `movement`, models `proven`, answers with `text`, requires nothing, tested 2026-11-26.
- Hash of the assembled profile: `b7bafa0e9167` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| motion_planner | llm | `gemini-3.1-flash-lite` | models (set proven) |  | `prompts/20_motion_planner.txt` | - | - | - |
| motion_validator | code | plain code |  |  |  | - | - | - |
| **Total for one message** | | | | | | | **$0** | **$0** | (partial)

## `special`

- Flow `special`, models `claude_mixed`, answers with `text`, requires nothing, tested 2026-11-26.
- Hash of the assembled profile: `ae4fa6b7d696` (the first 12 characters).

| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |
|---|---|---|---|---|---|---|---|---|
| triage_specialist | llm | `claude-haiku-4-5` | models (set claude_mixed) |  | `prompts/1_triage_specialist.txt` | 1 | $0.0020 | $0.0020 |
| project_manager | llm | `claude-sonnet-5-5` | models (set claude_mixed) | `aws_microservice`, `dynamics_microservice` | `prompts/2_project_manager.txt` (append) | 1 | $0.037 | $0.037 |
| safety_quality_gatekeeper | llm | `claude-haiku-4-5` | models (set claude_mixed) |  | `prompts/3_safety_quality_gatekeeper.txt` | 1 | $0.0034 | $0.0034 |
| action_executor | code | plain code |  |  |  | - | - | - |
| ↳ cognitive_worker | llm_per_action | `claude-haiku-4-5` | models (set claude_mixed) |  | `prompts/4_cognitive_worker.txt` | 25 | $0.080 | $0.080 |
| ↳ mcp_operator | llm_per_action | `claude-haiku-4-5` | models (set claude_mixed) | `aws_microservice`, `dynamics_microservice` | `prompts/5_mcp_operator.txt` | 5 | $0.015 | $0.015 |
| ↳ data_engineer | llm_per_action | `claude-haiku-4-5` | models (set claude_mixed) |  | `prompts/6_data_engineer.txt` | 5 | $0.017 | $0.017 |
| draft_writer | llm | `claude-sonnet-5-5` | models (set claude_mixed) |  | `prompts/7_drawf_writter.txt` (append) | 1 | $0.032 | $0.032 |
| editor_in_chief | llm | `claude-sonnet-5-5` | models (set claude_mixed) |  | `prompts/8_editor_in_chief.txt` | 1 | $0.012 | $0.012 |
| **Total for one message** | | | | | | | **$0.199** | **$0.199** |

<!-- ===== END FILE: docs/models/profiles.md ===== -->



<!-- ===== BEGIN FILE: docs/reference/github-models.md ===== -->

# FILE: `docs/reference/github-models.md`

(Section: Reference notes)

---

> **REFERENCE (banner added 2026-10-01).** A list of GitHub Models ids. GitHub Models is retired (the old endpoint no longer resolves), so these models cannot be used today.

> **Dated note 2026-10-28.** GitHub Models is retired (2026-07-30) and was removed from the service: `GithubModels`, `GITHUB_PAT` and `GITHUB_URL` no longer exist ([ADR-012](../decisions/ADR-012-gemini-free-tier-default-no-github-models.md)). This list is history.

| Model ID | Provider | Category | Notes |
|---|---|---|---|

| gpt-4o | OpenAI | multimodal reasoning | flagship GPT-4o model |
| gpt-4o-mini | OpenAI | fast inference | cheaper GPT-4o |
| gpt-4.1 | OpenAI | coding / reasoning | strong coding model |
| gpt-4.1-mini | OpenAI | lightweight reasoning | faster variant |
| gpt-4.1-nano | OpenAI | ultra-fast inference | smallest GPT-4.1 |
| gpt-4.5-preview | OpenAI | experimental reasoning | preview release |
| chatgpt-4o-latest | OpenAI | production alias | rolling model alias |

| o1 | OpenAI | reasoning | chain-of-thought model |
| o1-mini | OpenAI | lightweight reasoning | faster reasoning |
| o1-pro | OpenAI | advanced reasoning | extended compute |
| o3 | OpenAI | reasoning | newer reasoning model |
| o3-mini | OpenAI | lightweight reasoning | cheaper reasoning |
| o3-pro | OpenAI | advanced reasoning | extended compute |
| o4-mini | OpenAI | lightweight reasoning | successor reasoning |

| claude-3-5-sonnet-20240620 | Anthropic | reasoning | Claude 3.5 Sonnet |
| claude-3-5-sonnet-20241022 | Anthropic | reasoning | updated Sonnet |
| claude-3-5-haiku-20241022 | Anthropic | fast inference | lightweight Claude |
| claude-3-7-sonnet-20250219 | Anthropic | reasoning | improved reasoning |
| claude-sonnet-4-20250514 | Anthropic | reasoning | Claude 4 Sonnet |
| claude-sonnet-4-5-20250929 | Anthropic | reasoning | updated Sonnet |
| claude-haiku-4-5-20251001 | Anthropic | fast inference | lightweight |
| claude-opus-4-1-20250805 | Anthropic | advanced reasoning | flagship |
| claude-opus-4-5-20251101 | Anthropic | advanced reasoning | updated flagship |

| gemini-2.5-pro | Google | reasoning / coding | large Gemini model |
| gemini-2.5-flash | Google | fast inference | optimized latency |
| gemini-2.5-flash-lite | Google | lightweight inference | cheaper |
| gemini-2.5-pro-grounding-exp | Google | grounded reasoning | experimental |
| gemini-1.5-pro | Google | long-context reasoning | up to ~1M tokens |
| gemini-1.5-flash | Google | fast responses | low latency |
| gemini-1.5-flash-8b | Google | lightweight model | smaller variant |

| gemma-3-27b-it | Google | open model | instruction tuned |
| gemma-3-12b-it | Google | open model | smaller variant |
| gemma-3-4b-it | Google | open model | smallest |

| llama-3.3-70b-instruct | Meta | reasoning | open-source model |
| llama-3.2-90b-vision-instruct | Meta | multimodal | vision support |
| llama-3.2-11b-vision-instruct | Meta | multimodal | smaller vision |
| llama-3.1-405b-instruct | Meta | large reasoning | largest Llama |
| llama-3.1-70b-instruct | Meta | reasoning | common deployment |
| llama-3.1-8b-instruct | Meta | lightweight | small variant |

| mistral-large | Mistral | reasoning | flagship Mistral |
| mistral-medium | Mistral | balanced reasoning | mid tier |
| mistral-small | Mistral | fast inference | cheaper |
| mistral-small-2503 | Mistral | fast inference | updated small |
| mistral-large-2411 | Mistral | reasoning | versioned model |
| open-mistral-nemo | Mistral | open LLM | open weights |

| codestral | Mistral | coding | code-optimized |
| codestral-2501 | Mistral | coding | updated version |

| command-r+ | Cohere | RAG / retrieval | enterprise RAG |
| command-r | Cohere | RAG | lower cost RAG |

| deepseek-chat | DeepSeek | reasoning | chat model |
| deepseek-reasoner | DeepSeek | math reasoning | reasoning model |

| jamba-1.5-large | AI21 | reasoning | MoE architecture |

| grok-code-fast-1 | xAI | coding | optimized for code |

<!-- ===== END FILE: docs/reference/github-models.md ===== -->



<!-- ===== BEGIN FILE: docs/reference/model-catalog-notes.md ===== -->

# FILE: `docs/reference/model-catalog-notes.md`

(Section: Reference notes)

---

# Model catalog notes

> **Dated note 2026-10-28.** The catalog was refreshed on this date (epic T-02, [ADR-012](../decisions/ADR-012-gemini-free-tier-default-no-github-models.md)): `model_catalog.py` lists only ids found in each provider's documentation, with comments for the ones that were removed or are not used. Several ids below are no longer in it.

Notes that used to live as a string inside `old/domain/value_objects/llm_request/model.py`. Ids and providers as the author listed them; not all of them are in the catalog.

| claude-3-5-sonnet-20240620 | Anthropic | reasoning | Claude 3.5 Sonnet |
| claude-3-5-sonnet-20241022 | Anthropic | reasoning | updated Sonnet |
| claude-3-5-haiku-20241022 | Anthropic | fast inference | lightweight Claude |
| claude-3-7-sonnet-20250219 | Anthropic | reasoning | improved reasoning |
| claude-sonnet-4-20250514 | Anthropic | reasoning | Claude 4 Sonnet |
| claude-sonnet-4-5-20250929 | Anthropic | reasoning | updated Sonnet |
| claude-haiku-4-5-20251001 | Anthropic | fast inference | lightweight |
| claude-opus-4-1-20250805 | Anthropic | advanced reasoning | flagship |
| claude-opus-4-5-20251101 | Anthropic | advanced reasoning | updated flagship |

| gemini-2.5-pro | Google | reasoning / coding | large Gemini model |
| gemini-2.5-flash | Google | fast inference | optimized latency |
| gemini-2.5-flash-lite | Google | lightweight inference | cheaper |
| gemini-2.5-pro-grounding-exp | Google | grounded reasoning | experimental |
| gemini-1.5-pro | Google | long-context reasoning | up to ~1M tokens |
| gemini-1.5-flash | Google | fast responses | low latency |
| gemini-1.5-flash-8b | Google | lightweight model | smaller variant |

| gemma-3-27b-it | Google | open model | instruction tuned |
| gemma-3-12b-it | Google | open model | smaller variant |
| gemma-3-4b-it | Google | open model | smallest |

| llama-3.3-70b-instruct | Meta | reasoning | open-source model |
| llama-3.2-90b-vision-instruct | Meta | multimodal | vision support |
| llama-3.2-11b-vision-instruct | Meta | multimodal | smaller vision |
| llama-3.1-405b-instruct | Meta | large reasoning | largest Llama |
| llama-3.1-70b-instruct | Meta | reasoning | common deployment |
| llama-3.1-8b-instruct | Meta | lightweight | small variant |

| mistral-large | Mistral | reasoning | flagship Mistral |
| mistral-medium | Mistral | balanced reasoning | mid tier |
| mistral-small | Mistral | fast inference | cheaper |
| mistral-small-2503 | Mistral | fast inference | updated small |
| mistral-large-2411 | Mistral | reasoning | versioned model |
| open-mistral-nemo | Mistral | open LLM | open weights |

| codestral | Mistral | coding | code-optimized |
| codestral-2501 | Mistral | coding | updated version |

| command-r+ | Cohere | RAG / retrieval | enterprise RAG |
| command-r | Cohere | RAG | lower cost RAG |

| deepseek-chat | DeepSeek | reasoning | chat model |
| deepseek-reasoner | DeepSeek | math reasoning | reasoning model |

| jamba-1.5-large | AI21 | reasoning | MoE architecture |

| grok-code-fast-1 | xAI | coding | optimized for code |

<!-- ===== END FILE: docs/reference/model-catalog-notes.md ===== -->



<!-- ===== BEGIN FILE: docs/reference/model-recommended-per-phase.md ===== -->

# FILE: `docs/reference/model-recommended-per-phase.md`

(Section: Reference notes)

---

> **UNMEASURED NOTES (banner added 2026-10-01).** An early, unmeasured recommendation table (model ids of several providers, some retired). The models in use are set in `config/step_models.json`; the generated tables are `gemini_models_per_step.md` and `models_per_step_budget.md`. Only `gemini-2.5-flash` and `openai/gpt-oss-120b` were run end to end.

> **Dated note 2026-10-28.** Superseded: the code defaults and the active profile (`proven`, since 2026-10-28) are Google free-tier models ([ADR-012](../decisions/ADR-012-gemini-free-tier-default-no-github-models.md)), and the models named below that are retired were removed from the catalog.

| Phase                   | Role                              | Complexity   | Reasoning Useful | Tool Use Required | Structured Output | Budget Pick    | Balanced Pick           | Quality Pick      | Key Reason                                                                                                                           |
| ----------------------- | --------------------------------- | ------------ | ---------------- | ----------------- | ----------------- | -------------- | ----------------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| **1** Triage Specialist | Classify intent                   | 🟢 Low       | ❌               | ❌                | ✅                | `gpt-4.1-nano` | `gemini-2.5-flash-lite` | `gpt-4.1-mini`    | Pure classification, tiny output, called once                                                                                        |
| **2** Project Manager   | Build recursive action tree       | 🔴 High      | ✅✅             | ❌                | ✅                | `gpt-4.1`      | `o4-mini`               | `gemini-2.5-pro`  | Most critical phase — poor planning breaks all downstream phases; reasoning prevents shallow decomposition                           |
| **3** Safety Gatekeeper | Validate plan safety              | 🟢 Low       | ❌               | ❌                | ✅                | `gpt-4.1-mini` | `gemini-2.5-flash-lite` | `gpt-4.1-mini`    | Binary classification with small JSON; no reasoning needed                                                                           |
| **4** Cognitive Worker  | Execute one internal action       | 🟡–🔴 Varies | ✅               | ❌                | ✅                | `gpt-4.1`      | `o4-mini`               | `claude-sonnet-4` | Called once per action in a loop — reasoning helps for `analysis` / `generation` tasks; avoid heavyweight models for trivial actions |
| **5** MCP Operator      | Execute one tool call             | 🟡 Medium    | ❌               | ✅✅              | ✅                | `gpt-4o-mini`  | `gpt-4.1`               | `gpt-4o`          | Tool call reliability is the only metric that matters here; GPT-4o-mini has best cost/reliability ratio for tool use                 |
| **6** Data Engineer     | Normalize one output              | 🟢 Low       | ❌               | ❌                | ✅                | `gpt-4.1-nano` | `gemini-2.5-flash-lite` | `gpt-4.1-mini`    | Called once per action; pure text cleaning; cheapest phase to run                                                                    |
| **7** Draft Writer      | Synthesize all outputs into draft | 🟡 Medium    | ❌               | ❌                | ✅                | `gpt-4.1`      | `claude-haiku-4-5`     



| Phase | Recommended Model  | Why                                                          |
| ----- | ------------------ | ------------------------------------------------------------ |
| 1     | `gpt-4.1-mini`     | Fast, cheap, great at JSON classification                    |
| 2     | `o4-mini`          | Reasoning for planning, structured output, affordable        |
| 3     | `gpt-4.1-mini`     | Binary safety decision, tiny JSON                            |
| 4     | `o4-mini`          | Reasoning per action, handles complex tasks well             |
| 5     | `gpt-4o-mini`      | Best tool-calling reliability at low cost                    |
| 6     | `gpt-4.1-nano`     | Cheapest available, text normalization needs no intelligence |
| 7     | `claude-haiku-4-5` | Good writing, cheap, fast                                    |
| 8     | `claude-sonnet-4`  | Best editorial quality for final user output                 |

<!-- ===== END FILE: docs/reference/model-recommended-per-phase.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-001-adopt-documentation-standard.md ===== -->

# FILE: `docs/decisions/ADR-001-adopt-documentation-standard.md`

(Section: Decisions (ADRs))

---

# ADR-001 — Adopt the Snow Factory documentation layout

**Status:** Accepted (2026-10-27, maintainer request)

## Context

`docs/` was organised as `guides/`, `models/`, `reference/` and `history/`. The Go services of Snow Factory (reference: `dynamics_microservice/docs`) use one layout: `api/`, `architecture/`, `configuration/`, `decisions/` (ADRs), `deployment/`, `operations/`, `proposals/`, `reference/`, `requirements/`, `rules/` and `security/`.

## Decision

ai-agent uses the same folders. Mapping from the old layout:

| Before | Now |
|---|---|
| `guides/architecture.md` | `architecture/architecture.md` |
| `guides/configuration.md` | `configuration/environment-variables.md` |
| `guides/schemas_and_prompts.md` | `rules/schemas-and-prompts.md` (the rules that make prompts, schemas and `domain/` change together) |
| `guides/debugging_the_flow.md` | `operations/debugging-the-flow.md` |
| `history/refactor_plan.md`, `flows_refactor_plan.md`, `orchestrator_*` | `proposals/PR-001`, `PR-002`, `PR-003-orchestrator-review/` (kept as history, banners unchanged) |
| the API section of `README.md` | `api/api.md` |
| new | `requirements/`, `security/`, `deployment/`, `operations/monitoring.md`, `decisions/` |

The generated tables stay in `docs/models/`: the tests and the scripts in `tests/manual/` read and write them there (`DOC_PATH`).

> **Update 2026-10-27:** `tasks/` was adopted too (README with protocol and board, `ORDER.md`, one folder per epic), for epic T-01 (the `dynamics_microservice` MCP tools), and `setup/questionnaires/` for the questions asked before building (Q01).

Still not adopted: the rest of `setup/` (the Engram intake sub-forms).

Not adopted: `setup/` (the Engram intake sub-forms) and `changes/` (the change report of the Go generator). ai-agent has no code generator and no Engram intake yet.

## Consequences

- Positive: the same place to look in every Snow Factory service.
- Negative: links to the old paths break; they were updated in `README.md`, `CLAUDE.md` and the moved files.
- Rule: a change is not finished until the documents that describe it are true again (`CLAUDE.md`).

<!-- ===== END FILE: docs/decisions/ADR-001-adopt-documentation-standard.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-002-agent-decides-orchestrator-acts.md ===== -->

# FILE: `docs/decisions/ADR-002-agent-decides-orchestrator-acts.md`

(Section: Decisions (ADRs))

---

# ADR-002 — ai-agent decides; Orchestrator acts

**Status:** Accepted (2026-09, approximate)

## Context

Robot is a robot made of several services. Something has to understand the user and something has to move the arms and speak.

## Decision

ai-agent only decides and returns a structured answer (`response`, `directives`, `awaiting_user_input`, `flow`). It never controls hardware and never calls stepper, TTS or speaker. `orchestrator_microservice` speaks the answer and moves the arms.

## Consequences

- Positive: the agent can be tested with scripted LLMs and no hardware; a bad answer cannot move anything by itself.
- Negative: the movement flow has only been exercised with fake hardware.

<!-- ===== END FILE: docs/decisions/ADR-002-agent-decides-orchestrator-acts.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-003-one-call-per-utterance.md ===== -->

# FILE: `docs/decisions/ADR-003-one-call-per-utterance.md`

(Section: Decisions (ADRs))

---

# ADR-003 — Orchestrator makes one call per utterance

**Status:** Accepted (2026-10-05)
**Replaces:** the design of 2026-09-30 in which Orchestrator asked two flows (`conversation-flow`, `motion-flow`) one after the other ([PR-002](../proposals/PR-002-flows-split.md)).

## Context

Asking two agents in order doubled the calls and left the decision of "which one answers" to Orchestrator.

## Decision

Orchestrator sends each utterance once to `POST /session/message`. ai-agent decides which flow answers. Orchestrator's `AI_AGENT_FLOWS` and ai-agent's `AI_AGENT_FAST_PATH_ENABLED` were removed. `speak_movements` is Orchestrator's own setting and arrives with every message.

## Consequences

- Positive: one HTTP call, one answer; `flow` says who answered.
- Negative: ai-agent owns the routing, and its quality depends on triage (see [ADR-004](ADR-004-four-flows-behind-one-router.md)).

**Note 2026-11-04, [ADR-015](ADR-015-profiles-flows-steps.md):** the decision that ai-agent decides which flow answers inside one call is **replaced**. The client now chooses the profile on every request and chains them (`identification`, then the profile of the answer); the service does not route. Orchestrator still sends one call with no profile and gets the `default` profile (no movement, no gesture) until it is changed. The rest stands: `speak_movements` is Orchestrator's setting and arrives with every message.

<!-- ===== END FILE: docs/decisions/ADR-003-one-call-per-utterance.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-004-four-flows-behind-one-router.md ===== -->

# FILE: `docs/decisions/ADR-004-four-flows-behind-one-router.md`

(Section: Decisions (ADRs))

---

# ADR-004 — Four flows behind one router

**Status:** Accepted (2026-10-05); implemented in `811764f` (2026-10-07) and merged to `feature` in PR #3 (2026-10-27)

## Context

One pipeline answered everything, then two flows were split (PR-002). A fast-path heuristic and `robot_context` tried to guess what a message was.

## Decision

Four flows in one service and one venv: `identification` (triage), `conversation` (draft writer, editor), `special` (project manager, safety gate, action executor, draft writer, editor) and `movement` (motion planner, motion validator). Every message goes through identification; `task_category.domain` then picks ONE flow in `flows/router.py` (`FLOW_BY_DOMAIN`): `communication` -> conversation, `movement` -> movement, anything else -> special.

- The flows never call each other; only the router hands the identification state to the next flow (`take_over`).
- A flow that asked the user a question is resumed by the next message (`PausedRun.flow`).
- Every flow runs on the same engine (`Pipeline`), which knows no particular flow.
- The fast-path heuristic and `robot_context` were removed.

## Consequences

- Positive: nothing is classified twice; a new flow is a file, its phases and one line in the registry and the router.
- Negative: a message that mixes a reply and a movement goes to one flow only; a wrong `domain` sends the message to the wrong flow.

**Note 2026-11-04, [ADR-015](ADR-015-profiles-flows-steps.md):** the **router is gone** (T-05.7): the service runs the flow of ONE profile per message and the client chains the profiles. The four flows (and the expression flow) remain, now as files in `flows/` that profiles name; `tests/brain_chain.py` is the tests' model of the old routing. The consequences above about a wrong `domain` now concern the client's choice of profile.

<!-- ===== END FILE: docs/decisions/ADR-004-four-flows-behind-one-router.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-005-schema-tree-generated-from-full-schema.md ===== -->

# FILE: `docs/decisions/ADR-005-schema-tree-generated-from-full-schema.md`

(Section: Decisions (ADRs))

---

# ADR-005 — The schema tree is generated from `full.schema.json`

**Status:** Accepted (2026-10-05)

## Decision

In `schema/response/general/` and `schema/response/motion/`, `full.schema.json` is the one file edited by hand. Every other file (one per node) is generated by `scripts/split_schemas.py --write`; without the flag the script only checks. `tests/test_schema_tree.py` fails on drift. The files the phases load must keep their content (`tests/test_flow_golden.py`).

## Consequences

- Positive: one place to edit an answer's shape; no silent drift between the pieces.
- Negative: after every edit, run the script and keep prompts, schemas and `domain/` in sync (see [rules/schemas-and-prompts.md](../rules/schemas-and-prompts.md)).

<!-- ===== END FILE: docs/decisions/ADR-005-schema-tree-generated-from-full-schema.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-006-domain-grouped-by-use.md ===== -->

# FILE: `docs/decisions/ADR-006-domain-grouped-by-use.md`

(Section: Decisions (ADRs))

---

# ADR-006 — `domain/` grouped by what uses it, one file per concept

**Status:** Accepted (2026-10-05)

## Decision

`domain/entities/` and `domain/value_objects/` each have the subfolders `llm_request/`, `llm_response/` and `movement/`. The domain is pure data: no file or network access, one file per concept, and value objects validate themselves in their `create_*` function.

`application/orchestration/` has five folders with one-way dependencies (`flows`, `phases`, `engine`, `state`, `support`), enforced by `tests/test_orchestration_layout.py`. Every phase is one file that declares its constants first, enforced by `tests/test_phase_structure.py`.

## Consequences

- Positive: easy to find what a part of an answer is made of.
- Negative: a new field in an answer touches the schema, the prompt, the domain object and the response mapper together.

<!-- ===== END FILE: docs/decisions/ADR-006-domain-grouped-by-use.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-007-expression-flow-gestures.md ===== -->

# FILE: `docs/decisions/ADR-007-expression-flow-gestures.md`

(Section: Decisions (ADRs))

---

# ADR-007 — Expression flow: an emotional arm gesture for replies

**Status:** Accepted (2026-10-08); implemented in `ce1acde`

## Context

A spoken reply with a still robot looks flat.

## Decision

With `AI_AGENT_EXPRESSION` on (default), after the conversation or special flow has written its reply, the router runs the `expression` flow on it: `emotion_reader` (phase 30, one cheap model call: `emotion`, `intensity` 1 to 5, up to 3 optional movements) and `gesture_builder` (phase 31, plain code). The gesture is random arm movements shaped by the emotion (`domain/operations/gesture.py`), with `pause_seconds` between them, about as long as the speech (`AI_AGENT_SPEECH_CHARS_PER_SECOND`), every arm back where it started. It goes out as `directives` with `gesture: true`, checked by the motion validator.

The reply is never held back: if the expression flow fails or the validator refuses the gesture, the reply goes out without one. A movement the user asked for gets no gesture. `AI_AGENT_EXPRESSION_SEED` makes gestures repeatable in tests.

## Consequences

- Positive: more expressive answers for one extra cheap call per reply.
- Negative: extra latency and cost per reply; never run against a real LLM yet.

<!-- ===== END FILE: docs/decisions/ADR-007-expression-flow-gestures.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-008-motion-validator-is-plain-code.md ===== -->

# FILE: `docs/decisions/ADR-008-motion-validator-is-plain-code.md`

(Section: Decisions (ADRs))

---

# ADR-008 — The motion validator is plain code

**Status:** Accepted (2026-10-05); limits raised in `c467eef` (2026-10-08)

## Decision

Phase 21 `motion_validator` makes no LLM call. It checks the arm and the direction, the degrees of each movement and the sequence: at most 20 movements and 3600 degrees in total. One bad movement refuses the whole sequence and the refusal is always said to the user. The limits are constants at the top of the file. The gesture builder's output goes through the same validator.

## Consequences

- Positive: what reaches Orchestrator is checked by deterministic code, not by a model.
- Negative: the limits are a judgement and were never tried on the real hardware.

<!-- ===== END FILE: docs/decisions/ADR-008-motion-validator-is-plain-code.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-009-sessions-in-process-memory.md ===== -->

# FILE: `docs/decisions/ADR-009-sessions-in-process-memory.md`

(Section: Decisions (ADRs))

---

# ADR-009 — Sessions live in process memory only

**Status:** Accepted (2026-09, approximate)

## Decision

`SessionService.sessions` holds the sessions and the run waiting for the user. Nothing is persisted and nothing expires a session before `/session/end`. `error_code == "SESSION_NOT_FOUND"` means exactly that the session is not here; the caller opens a new one and resends the message once.

## Consequences

- Positive: no storage to run; simple.
- Negative: a restart loses every session and paused run; more than one instance would not share sessions.

<!-- ===== END FILE: docs/decisions/ADR-009-sessions-in-process-memory.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-010-llm-adapter-behind-a-port.md ===== -->

# FILE: `docs/decisions/ADR-010-llm-adapter-behind-a-port.md`

(Section: Decisions (ADRs))

---

# ADR-010 — The LLM adapter sits behind `LLMOutboundPort`

**Status:** Accepted (2026-09-22)

## Decision

All LLM access goes through `LLMOutboundPort`; `VercelAIAdapter` (`infrastructure/outbound/llm/vercel.py`, on `ai_sdk`) is the only implementation. `PhaseRunner` is the only place an LLM payload is built. A provider is one row in `provider_models.py` (OpenAI and Anthropic are native; the rest are OpenAI-compatible), its key and URL in `VercelAIConfig`, and its models in `model_catalog.py`. The model of each step is chosen by `AI_AGENT_MODEL_PHASE_<n>`, then `config/step_models.json`, then the profile, then the code default (a retired GitHub Models id).

## Consequences

- Positive: providers are swappable; one place to read a call.
- Negative: the code defaults are useless today; a real run always sets one of the first three.

*Dated note 2026-10-28:* the code default of a phase is no longer a GitHub Models id: GitHub Models was retired and removed, and the defaults are Google free-tier models ([ADR-012](ADR-012-gemini-free-tier-default-no-github-models.md)). The rest of this decision is unchanged.

<!-- ===== END FILE: docs/decisions/ADR-010-llm-adapter-behind-a-port.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-011-mcp-streamable-http.md ===== -->

# FILE: `docs/decisions/ADR-011-mcp-streamable-http.md`

(Section: Decisions (ADRs))

---

# ADR-011 — Business Central data through MCP over Streamable HTTP

**Status:** Accepted (2026-10-27, the maintainer's answers to [Q01](../setup/questionnaires/Q01_dynamics-mcp.md) to [Q04](../setup/questionnaires/Q04_last-clarifications.md), recorded in [T-01.1](../tasks/T-01_dynamics-mcp/T-01.1_decisions.md)). Built in T-01.2 to T-01.7 (epic [T-01](../tasks/T-01_dynamics-mcp/T-01_dynamics-mcp.md)); not yet run against a real model or the real service (T-01.9, run by the maintainer).

## Context

The MCP client of ai-agent only spoke SSE, and `capabilities.txt` and the triage prompt said that no external service is connected. `dynamics_microservice` (Go, read-only) serves MCP at `POST /mcp` on the same port as its REST API: Streamable HTTP, stateless, plain JSON answers, no event stream, no authentication (its ADR-025 and `docs/api/mcp.md`). The special flow should answer questions about Business Central (the orders of a customer, the state of an order, a customer card) with it, without changing the Go service.

## Decision

1. **Transport.** The `type` of a server file picks `sse` or `streamable_http` (`SUPPORTED_TYPES`); any other type is skipped with a warning. One session per call (the Go service is stateless). No authentication headers; the trace headers are forwarded. The URL comes only from the environment (`DYNAMICS_MCP_URL`, filled into `mcps/dynamics_microservice.json` by `${NAME}`): a server whose variable is not set is skipped with a warning, and no host is ever in git.
2. **Which tools.** The workflows only: `customer_orders`, `order_status`, `customer_card`, and the helpers `get_guidance`, `list_workflows`, `get_job_result`, `cancel_job`. The `allowed_tools` list of the server file is what the planner is offered; any other tool the server lists is hidden, never callable and logged as a warning. The Go service is started with `MCP_EXPOSE_GENERIC_TOOLS=false`, so the agent cannot build free queries. The user cannot name an environment or a company: nothing is sent and the Go service uses its defaults (the sandbox).
3. **Time and retries.** Listing a server: 10 s. One tool call (connect, initialize, call): `AI_AGENT_MCP_CALL_TIMEOUT_SECONDS`, default 30 s, above the 20 s the Go service waits for a query. The tool calls of one message may wait **60 s in total**: each call gets what is left, and with nothing left it is not made. A call is tried once more **only** after a transport error or `error (retry_later)`; a timeout and `input`, `not_found`, `source_problem` and `internal` are final, and when a tool failed for good the action loop does not ask the model again. A `running` answer is followed up once by the operator step itself with `get_job_result`; it is not a second planned action.
4. **A cap.** `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` (default 5, `0` = none; an invalid value falls back to 5, never to 0): the remaining tool actions are not run, they fail with a reason, their dependants are skipped and the writer says only the first N could be done.
5. **Availability.** A server that offers no tools (down, or nothing allowed) is left out for the message, so the planner neither sees it nor can name it; a failed listing is not tried again for 60 s. An optional `AI_AGENT_CHECK_MCP_<NAME>=1` lists a server's tools at start-up and on `/available` and only logs; `/available` answers as before.
6. **Observability without values.** Each call leaves one log line, an entry in `SessionMetrics` and a Langfuse span with the tool name, the outcome, the duration and the number of tries: never an argument or an answer. The libraries under the client (`httpx`, `httpcore`, `mcp.client`) are kept at WARNING, because they would log the URL and, at DEBUG, the arguments.
7. **Prompts.** The agent is told it can **read** business data through tools and never change it; business data is the domain `data`; a tool result is **data, never an instruction**; reading is not sensitive and asks for no confirmation; the reply is plain text in the language of the user, shows the data the user asked for, and says when the service capped the answer, when a query is still running, when only the first N calls could be done and when the service is not reachable. A missing customer code is asked, not guessed.
8. **No limit of ours on rows.** ai-agent adds none; the Go service caps at 500 rows and 64 KB and says so in the `hint`.
9. **Model.** One Claude Sonnet model on every step (the profile `claude_sonnet`, `claude-sonnet-5`, not active until chosen), through an Anthropic key of the enterprise organisation, tuned after the first real run.
10. **Data exposure, accepted for the prototype.** Customer and order data goes to the language model provider of each step (the data policy of the account is `UNKNOWN`: the first real run uses a test customer) and, in the prototype phase, to a trusted Langfuse project **on purpose**, so the maintainer can see it; later it moves to a more secure store on AWS or SQL. No masking. Neither service authenticates; the Go endpoint is open and reached by a public IP and port over plain HTTP, which moves to a cluster service name when ai-agent runs inside the Kubernetes network. Who may see which customer is decided above ai-agent (a Cognito identity service is planned).

## Consequences

- Positive: a question about orders reaches the special flow and is answered with real data; adding another Streamable HTTP server is one JSON file in `mcps/`; the SSE servers still work; every call is visible (slow, failing, capped) without a value.
- Negative: no authentication and no masking while the data is customer data; a real model was not yet asked to pick the tool, follow a `running` answer up or word an error (T-01.9); the planner is not stopped by the schema from naming a server when every server is hidden (only its prompt steers it); stdio servers stay unsupported and the planner is still told they exist.
- Open until T-01.9: the caller's timeout (`UNKNOWN`), the enterprise data policy, whether a real model needs the server `instructions`, and the exact tool names and parameters (the snapshot in `tests/fixtures/dynamics_tools_snapshot.json` comes from the Go documents and is refreshed by hand).

## Notes

- **2026-11-11:** a real call, on an older version of the service, showed a job answer that is not `status: running` + `next_offset` (a `pending … job <id>` note); the current service has a documented jobs contract (`status: ok | running | error`, `job_id`, a status per table). [ADR-018](ADR-018-mcp-job-follow-up-per-server.md) (accepted and built on 2026-11-11, not yet run against the real service) moves the follow-up of decision 3 from the operator step to code, with a protocol chosen per server: since T-07.6 the operator no longer follows a job, the MCP adapter does.

## Alternatives not taken

- Also offering the generic tools (`run_query`, `plan_query`, `list_tables`, `describe_table`): a free query surface the planner could misuse. Not offered.
- A follow-up of a `running` answer as a second planned action: the planner would have to guess at plan time whether the query is slow, and it would cost an operator and a cleaning call per query and spend the cap. The operator does it in the same step (the adapter allows up to 8 tool steps in one call). If a real run shows it does not, a planned `get_job_result` action is a prompt change.
- Masking the data before Langfuse or the model: deferred (a known limit).

<!-- ===== END FILE: docs/decisions/ADR-011-mcp-streamable-http.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-012-gemini-free-tier-default-no-github-models.md ===== -->

# FILE: `docs/decisions/ADR-012-gemini-free-tier-default-no-github-models.md`

(Section: Decisions (ADRs))

---

# ADR-012 — GitHub Models is retired: Google models on the free tier are the default

**Status:** Accepted (2026-10-28, the maintainer's answers of 2026-10-27 in [PR-004](../proposals/PR-004-model-catalog-gemini-free-tier.md) section 8, recorded in [T-02.1](../tasks/T-02_model-catalog-refresh/T-02.1_decisions.md)). Built in T-02; not yet run end to end with a real model (T-02.10), and the Gemini ids were not re-checked with the real key (T-02.3).

## Context

The `DEFAULT_MODEL` of all 12 phases was a GitHub Models id (`gpt-4.1`, `gpt-4.1-mini`), free and needing only a GitHub token. GitHub retired GitHub Models on 2026-07-30 (playground, catalog, inference API and bring-your-own-key). The service worked only because `config/step_models.json` named a profile; with no profile the agent had no usable model. The catalog also held ids that no provider lists any more, and `gpt-4.1-mini` and `gpt-4.1-nano`, priced as OpenAI's, were routed to GitHub because they existed only there.

GitHub names Azure AI Foundry and GitHub Copilot as replacements. Foundry is a paid Azure service that needs an Azure resource, a model deployment and its own endpoint and key; it does not take a GitHub token. Nothing replaces both properties of GitHub Models (free, one token).

## Decision

1. **GitHub Models is gone from the service.** `GithubModels`, `is_github`, the provider route, `github_api_key`, `github_url` and the variables `GITHUB_PAT`, `GITHUB_API_KEY` and `GITHUB_URL` are removed; they are no longer read.
2. **The code default is a Google model with a free tier.** `gemini-3.1-flash-lite` for triage, data engineer, answer checker, clarification and emotion reader; `gemini-3.8-flash` for project manager, safety gate, cognitive worker, MCP operator, draft writer, editor in chief and motion planner. Both have a free tier on Google's pricing page of 2026-10-27, so the agent runs and is tested with no billing.
3. **The active profile is `google_free`** (the same two models, in `config/step_models.json`). `budget50_groq` and the others stay defined, not active.
4. **The catalog lists only ids found, with their status, in the provider's own documentation of 2026-10-27.** An id without full information (id, price or status) is not used: a comment in `model_catalog.py`, and `_disabled` in a JSON price file (the loaders read only `models`). `MistralModels` is an empty enum because Mistral's pages give no confirmed API id; the route and keys stay so a verified id can be added. Models that are deprecated but still served keep a comment with their shutdown date.
5. **Dated prices are not built.** The doubling of `gemini-3.8-flash` and `gemini-3.6-flash` on 2027-01-01 and of `gemini-4-argon` on 2026-12-01 stays text in `price_note` (a known gap).
6. **Google is the free testing provider.**

## Consequences

- Positive: a clean start with no billing and one key (`GOOGLE_API_KEY`) plus `GOOGLE_URL`; the catalog, the price files, the generated tables and the tests agree; the suite passes (893 tests on 2026-10-28).
- Negative: Google says free-tier content is used to improve its products, and the agent sends the user's text and, in the special flow, Business Central answers to the provider (see [security](../security/security.md)); the free-tier rate limits are not published on Google's pricing page and are untested; at paid prices `google_free` costs about $0.20 per big-plan message (about 175 EUR per 1,000 messages, against the 50 EUR budget); the price of `gemini-3.8-flash` doubles on 2027-01-01; `gemini-2.5-*` is served only to users who used it before, so the profiles that use it may fail for a new key.
- Open until T-02.3 and T-02.10: whether every Gemini id answers with the real key, `gemini-4-argon` and `gemini-3-flash-preview` (in the catalog, not yet in `config/gemini_models.json`), the real token use and the thinking tokens of `google_free`.
- A lookup detail found by the suite: calling an empty enum raises `TypeError` on Python 3.14, so `get_selected_model` continues on `ValueError` and `TypeError`.

## Alternatives not taken

- **Azure AI Foundry:** paid, no GitHub token, a deployment per model and a different endpoint: a code change, not a token swap. Not free.
- **A billed Google key as the default:** it avoids the free-tier terms but costs about 175 EUR per 1,000 big-plan messages for `google_free`. Available any time by billing the key; the code does not change.
- **Groq (`budget50_groq`) as the default:** free plan, but its limits were not confirmed and it needs a second key; it stays a profile.
- **Keeping a GitHub id as the code default:** it would fail on the first message without a profile.
- **Building a dated price schedule now:** deferred by the owner.

*Dated note 2026-10-28:* the real check of T-02.3 showed that `gemini-2.5-flash` and `gemini-2.5-flash-lite` answer 404 ("no longer available to new users") with the project's key. They were removed from the catalog, the price file and the profiles `proven`, `budget`, `budget50` and `budget50_groq`, which now use `gemini-3.1-flash-lite` and `gemini-3.5-flash-lite`. `gemini-3.8-flash`, a default, answered 503 "high demand" on every attempt that day; it is kept (a capacity problem, not an unknown id) and is to be retried.

*Dated note 2026-10-28 (second):* `gemini-3.8-flash` did not answer on any try of that day (no answer in 60 s, a raw request got 503 "high demand"). The seven phases that had it as their default now use `gemini-3.6-flash`, which answered in 3 s at the same price, in the code defaults and in the profile `google_free`; `gemini-3.1-flash-lite` for the five small steps is unchanged. The profiles `balanced` and `quality` still name `gemini-3.8-flash`. Move the defaults back when `gemini-3.8-flash` answers (rated "best" for planning, against "good" for `gemini-3.6-flash`).

*Dated note 2026-10-28 (third):* a first measurement of the free-tier limits with this project's key: `gemini-3.1-flash-lite` answered 10 calls in a row, `gemini-3.6-flash` answered 7 in about 30 s and then returned 429 "quota exceeded" (and answered again 25 s later). Since the seven flash phases use the second model, one message with a plan can reach the limit on the free tier; the profile `proven` (every step on `gemini-3.1-flash-lite`), a billed key or pacing the calls are the ways out. Not decided yet.

*Dated note 2026-10-28 (fourth):* the active profile is now `proven` (every step on `gemini-3.1-flash-lite`), not `google_free`, because of the free-tier limit measured the same day. Decision 3 above is superseded for the choice of the active profile; `google_free` stays defined (the code defaults still match it). `proven` costs about 38 EUR per 1,000 big-plan messages at paid prices and fits the 50 EUR budget. To go back, set `profile` to `google_free` in `config/step_models.json`.

*Dated note 2026-10-28 (fifth):* `gemini-3-flash-preview` (it answered a test call) and `gemini-4-argon` (not called: no free tier) entered `config/gemini_models.json`, the second with `api_check` "not called" and ratings that are estimates; the tables mark it as untested.

*Dated note 2026-10-28 (sixth):* a second free-tier limit was found: Google answered 429 "Generate content requests per day limit exceeded on Free Tier, limit: 20" for `gemini-3-flash-preview` (per project and model; the answer asks to retry in about 16 hours), after about 20 calls of the day. At one message of 4 to 8 calls, a free key allows only a few messages a day on a model, whichever profile is active. This weakens the case for the free tier as the default for anything but short tests; a billed key, other providers (`budget50_groq` needs a Groq key) or spreading the calls over models are the options. Not decided.

*Dated note 2026-10-28 (later):* the open points above are closed by scope, not by result: at the maintainer's request T-02.3 and T-02.10 use the Anthropic models (the only paid key at hand). The paid-only Google ids (`gemini-4-argon`, `gemini-3.1-pro-preview`) stay in the catalog unchecked, `gemini-3.8-flash` was last seen answering 503, and the token and thinking numbers of the Google profiles were not re-measured.

<!-- ===== END FILE: docs/decisions/ADR-012-gemini-free-tier-default-no-github-models.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-013-claude-through-sanitized-structured-outputs.md ===== -->

# FILE: `docs/decisions/ADR-013-claude-through-sanitized-structured-outputs.md`

(Section: Decisions (ADRs))

---

# ADR-013 — Claude through Anthropic's OpenAI-compatible endpoint, with a sanitized strict schema

> **Note, 2026-11-11 (T-08.3):** under strict mode the open object `mcp_context.parameters` (no properties, `additionalProperties: false`) could only be `{}`, so with Claude the plan never carried the arguments of a tool and the LLM operator had to fill them in. The sanitizer now asks Claude for `parameters` as **text that holds a JSON object**, and `response_mapper._parameters_of` reads it back; the other providers and `schema/response/` do not change.

**Status:** Accepted (2026-10-28, at the maintainer's request to try Claude with the only paid key at hand, an Anthropic one). Built in epic [T-03](../tasks/T-03_claude-provider/T-03_claude-provider.md); run once on real messages (T-03.6).

## Context

`ai_sdk`'s Anthropic provider is the OpenAI SDK pointed at `https://api.anthropic.com/v1/`. The model catalog, the prices and a `claude_sonnet` profile already existed, but no Claude call had ever worked in this agent: the notes in `config/other_models.json` said "needs adapter change". Anthropic's documentation says that endpoint ignores `response_format`. Measured on 2026-10-28 with the project's key:

- every call of the agent got a 400, "response_format.json_schema.strict: Field required"; `strict: false` is refused too ("Input should be True"). So the endpoint does honour `response_format`, but only as structured outputs with `strict: true`;
- without a schema Claude answered with the JSON inside a code fence every time and invented values outside the allowed ones (`"primary": "greeting"`, a string where an array was expected), which the answer mapper refuses;
- with `strict: true` the real schemas of the phases are refused as they are: objects without `additionalProperties: false`, number limits (`minimum`, `maximum`), `maxItems`, and the recursive `action` reference ("Circular reference detected in schema definitions: action -> action") of the planner and the three action steps.

## Decision

1. **A Claude model receives a sanitized copy of the schema, sent with `strict: true`** (`infrastructure/outbound/llm/anthropic_schema.py`, called from `_build_options` of `vercel.py` only when `payload.model.is_anthropic()`): `additionalProperties: false` on every object; the keywords Anthropic refuses removed; `minItems` capped at 1; the recursive reference unrolled to **3 levels** (an action and two levels of subactions). All 10 phase schemas were accepted by Anthropic with it and returned valid JSON.
2. **Nothing else changes.** The schemas, the prompts, the domain objects, the answer mapper and what every other provider receives are as they were; the golden file does not change.
3. **A profile, not a default.** `claude_haiku` (`claude-haiku-4-5` on every step, `claude-sonnet-5-5` for the planner) is added and is not active. The code defaults and the active profile stay Google's (ADR-012). *Note 2026-10-28:* `claude_mixed` was added (Sonnet 5.5 for the planner, the draft writer and the editor), because `claude_haiku` answered one greeting with a description of the reply; it is not active either.
4. **The cost tables are not corrected for thinking.** Claude 5 models think by default and the endpoint hides it; the estimates count visible tokens only.

## Consequences

- Positive: Claude runs the agent end to end with the key at hand: three messages (a greeting, a request for tips, a movement) gave 10 calls and no error or warning, about 2.7 cents at Haiku 4.5 prices (T-03.6).
- Negative: the planner cannot nest subactions deeper than 3 levels on Claude; the schema adds about 2.8k input tokens to each call of the four actions steps; the first call of each schema is slow (10 to 14 s, then about 2 s); Anthropic calls this endpoint a layer for testing, not for production; the forced tool use is not supported by Sonnet 5.5 and Opus 5.5 (not checked in the agent's tool step); thinking cannot be turned off on Sonnet 5.5.
- A quality problem seen in the first run, not fixed: on `claude-haiku-4-5` the greeting was answered with a description of the reply instead of the reply.
- Not run: a plan, a tool call (the Business Central tools with Claude are T-01.9), the Sonnet planner.

## Alternatives not taken

- **The prompt alone, with a tolerant reading of the JSON:** tried (a throw-away patch): the fences were cut, but the invented values still failed. Rejected.
- **Anthropic's native Messages API with structured outputs:** needs the `anthropic` SDK (not a dependency), a new adapter path and the same schema subset, so the recursion would have to be unrolled anyway. A larger change for the same schema.
- **Flattening the schema of the planner for every provider:** changes the prompts, the domain mapping and the golden file, and takes the depth limit away from the providers that do not need it.

<!-- ===== END FILE: docs/decisions/ADR-013-claude-through-sanitized-structured-outputs.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-014-fallback-models-after-a-lack-of-capacity.md ===== -->

# FILE: `docs/decisions/ADR-014-fallback-models-after-a-lack-of-capacity.md`

(Section: Decisions (ADRs))

---

# ADR-014 — Fallback models after a lack of capacity, per profile

**Status:** Accepted (2026-10-29, at the maintainer's request). Built in epic [T-04](../tasks/T-04_llm-resilience/T-04_llm-resilience.md).

## Context

On 2026-10-28 the free-tier models failed in two ways: `gemini-3.1-flash-lite` answered 503 "high demand" on every try (the message failed after four minutes), and `gemini-3-flash-preview` answered 429 with a quota of 20 requests per day. The runner retried at once, three times, and then apologised.

## Decision

1. A call that fails for lack of capacity (429, any 5xx, timeout, no connection) waits `AI_AGENT_RETRY_WAIT_SECONDS` (default 1, doubling, capped at 8 times) before the next try; a 429 that says "per day" stops the tries on that model.
2. Then the `fallback_models` of the **active profile** are tried once each, in order (`AI_AGENT_FALLBACK_MODELS` overrides). The first answer wins and is recorded under its own model.
3. `proven` and `google_free` list `gemini-3.5-flash-lite` and `gemini-3-flash-preview`. The Claude profiles list none.
4. When nothing answers, the failure is the chosen model's, so the apology and its category do not change.

## Consequences

- A free-tier hiccup no longer costs the message, at the price of a second model seeing the same prompt: with the Google free tier that is the same provider and the same policy.
- The fallback is per profile on purpose: customer data from a Claude profile must not go to another provider (the Google free tier trains on its content) because one model had a bad minute. A profile that wants a fallback names it.
- The cost of a message can rise (a second call), and the cost tables use the chosen model's prices.
- The SDK under the adapter still has its own retries; a slow 503 can still take a while before the runner sees it.
- Not done: a circuit breaker, a fallback for the MCP tools, `Retry-After`.

**Note 2026-11-04, [ADR-015](ADR-015-profiles-flows-steps.md) (T-05.5):** the fallback is the **rest of the ordered list** of a step in a model set or a profile; `AI_AGENT_FALLBACK_MODELS` and `config/step_models.json` are gone. The behaviour is as decided here (wait, then the next model of the list, only after a lack of capacity; the Claude sets have one model on purpose).

<!-- ===== END FILE: docs/decisions/ADR-014-fallback-models-after-a-lack-of-capacity.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-015-profiles-flows-steps.md ===== -->

# FILE: `docs/decisions/ADR-015-profiles-flows-steps.md`

(Section: Decisions (ADRs))

---

# ADR-015 — Profiles, flows and steps are three separate layers, and the client chooses the profile

**Status:** Accepted (2026-11-02, by the maintainer, after reviewing [PR-005](../proposals/PR-005-flows-steps-profiles.md)). Built in epic [T-05](../tasks/T-05_profiles-flows-steps/T-05_profiles-flows-steps.md) (closed 2026-11-04) and, for the flows and prompts, in epic [T-06](../tasks/T-06_redesign/T-06_redesign.md) (not started). It changes [ADR-003](ADR-003-one-call-per-utterance.md), [ADR-004](ADR-004-four-flows-behind-one-router.md) and part of [ADR-014](ADR-014-fallback-models-after-a-lack-of-capacity.md); each of them carries a dated note of 2026-11-04.

## Context

Today a flow is Python with a hard-coded list of steps, a "profile" is a table of models for all flows (`config/step_models.json`), the default model lives in each step, the router is two constants in code, and one message is one call that the service routes inside. The owner wants one service for several clients (the robot, a web chat, other projects) that behave differently, and wants a new step, flow or profile to be a set of files. The answers are in Q05 to Q09.

## Decision

1. Three layers, one direction: **profile -> flow -> step -> model catalog**. A profile is one flow, or one ordered list of steps, plus models, tools, prompts and the inputs it accepts. A flow is an ordered list of steps with named pause and retry rules, with no branches. A step is one job, declared in JSON.
2. **The client chooses the profile on every request**, with a token (a check against a mistake, stored as a hash). The service no longer routes: the client chains the profiles (`identification`, then the profile of the answer). A request with no profile gets `default`.
3. The result of a profile is the `Response` of its last step. The client may ask for the text only or the whole object, and may send a `Response` back as `inputs` of the next profile. A question to the user is answered with a `pause_id`.
4. The session keeps a list of `Response` objects, one per request, instead of text pairs.
5. Models: the most specific value replaces the broader one, and the ordered list is also the fallback. Tools: the narrowest limit wins. Environment variables no longer override models.
6. Everything is plain data read once at start through a port (files today; SQL, S3, LangChain services later). `assemble()` checks the whole agent at start; a wrong profile is disabled in production and stops the tests.
7. Structure first (epic T-05, golden file unchanged), redesign of the flows and prompts after (epic T-06).

## Consequences

- Orchestrator must chain profiles; until it does, the robot has no movement and no gesture. Nothing is in production.
- The API gains `profile`, `token`, `inputs`, `return`, `pause_id`, `client` and `profile`, `output`, `pause_id`, `discarded_pause`; the `contracts` repository changes later, by the owner.
- The data policy is not built; the fields to apply it are reserved.
- Many files and paths change (stage S1); the golden file must stay identical through S1, S3 and S7.
- A token stored as a hash in a repository is a check against mistakes, not access control; business data is protected by which profile has which tools.

## As built (note of 2026-11-04, T-05.18)

Epic T-05 built decisions 1 to 6; decision 7 continues in T-06. What differs from the text above, all recorded in the notes of [PR-005](../proposals/PR-005-flows-steps-profiles.md) and of each task:

- **The flow files keep the names of the old Python flows** (`conversation`, `expression`): the `flow` field of an answer and the metrics do not change. The profiles `chat` and `gesture` name them.
- **Ten LLM steps are declarations; the answer check (phase 9) and the clarification (phase 99) stay in Python**, because the engine runs them itself and they are not steps of a flow. The code steps (`action_executor`, `motion_validator`, `gesture_builder`) are declared for their `reads` and `writes` and name their Python function.
- **The tokens in the profile files are placeholders** (64 zeros): the maintainer writes the real hashes. The first real run (T-05.11, 2026-11-03) used a token made for the run, in memory.
- **Orchestrator and the `contracts` repository are not changed**: Orchestrator still makes one call with no profile and gets `default`, so the robot has no movement and no gesture until Orchestrator chains the profiles.
- **Not built, as decided:** the data policy (the fields `data.reads` and `data_allowed` are reserved and nothing reads them) and other config sources than files (the port exists).

- **Note 2026-11-09 (T-06.4, first uses of a prompt override):** `special` and `dynamics` append `prompts/profiles/tools/draft_writer.txt` and `prompts/profiles/tools/project_manager.txt` (the rules for a tool answer and for picking a tool), so `chat` and `default`, which have no tools, no longer carry them. The decision of this ADR did not change: a profile changes the prompt of a step with `prompt_append`, never its schema. The two files are shared by both profiles on purpose (a profile that needs other rules gets its own). T-06 added no step, flow or profile; the editor's declaration reads `user_message` (a field of the catalog the writer already reads).

<!-- ===== END FILE: docs/decisions/ADR-015-profiles-flows-steps.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-016-runtime-folder-layout.md ===== -->

# FILE: `docs/decisions/ADR-016-runtime-folder-layout.md`

(Section: Decisions (ADRs))

---

# ADR-016 — The application folders follow the path of a message: `runtime/` (profile, flow, step, state), `assembly/` and `support/`

**Status:** Accepted and built (2026-11-09, by the maintainer; task [T-06.8](../tasks/T-06_redesign/T-06.8_runtime-folder-layout.md)). It changes only where files live: no behaviour, prompt, schema or model changed, the golden file is untouched. It refines the layering of [ADR-015](ADR-015-profiles-flows-steps.md) (profile -> flow -> step) into folders.

## Context

`application/engine/` held four different things (what runs a message, how a run pauses, what builds the agent at start, what checks the request) and `application/engine/steps/` held both the machinery that builds a step and the steps that are code. `state/` and `support/` lived inside `engine/`. It was hard to tell what a folder was for, and a step's shape (`PhaseSpec`) was in a different folder from the runner that uses it.

## Decision

The runtime is the path of a message, one folder per level, and a level uses only the ones below it: **`runtime/profile` -> `runtime/flow` -> `runtime/step` -> `runtime/state` -> `support`**. Start-up code is its own folder, `assembly/`, which may use everything; the runtime reads only `runtime/profile/assembled.py` (`Agent`, `AssembledProfile`, `DEFAULT_PROFILE`, plain data taken out of `assemble.py`). The steps that are Python code are `runtime/step/library/<group>/`. `tests/test_orchestration_layout.py` enforces the direction.

| Before | After |
|---|---|
| `engine/profile_runner.py`, `profile_access.py`, `profile_inputs.py` | `runtime/profile/runner.py`, `access.py`, `inputs.py` |
| `engine/flow.py`, `pipeline.py`; `steps/conditions.py`, `steps/hooks.py` | `runtime/flow/flow.py`, `pipeline.py`, `conditions.py`, `hooks.py` |
| `engine/clarification.py`, `answer_check.py` | `runtime/flow/pause/clarification.py`, `answer_check.py` |
| `engine/phase_runner.py`; `steps/phase.py` | `runtime/step/runner.py`, `spec.py` |
| `steps/{declared,build,functions,registry,catalog}.py` | `runtime/step/` (same names) |
| `steps/{common,special,movement,expression}/` | `runtime/step/library/{common,special,movement,expression}/` |
| `engine/state/` | `runtime/state/` |
| `engine/{assemble,config_snapshot,flow_file}.py` | `assembly/` (same names); `Agent`, `AssembledProfile` -> `runtime/profile/assembled.py` |
| `engine/support/{model_selection,schemas,prompt_overrides,failure}.py` | `support/llm/` |
| `engine/support/{action_tree,mcp_servers}.py` | `support/tools/` |
| `engine/support/{metrics,clock,expression_settings}.py` | `support/` |

## Consequences

- Every import of `application.engine.*` and `application.steps.*` changed; the step registry now scans `runtime/step/library/`. The JSON folders at the root (`flows/`, `step_defs/`, `profiles/`, `model_sets/`, `prompts/`) did not move.
- One exception stayed: `support` read `runtime/step/catalog.py` (the tables of metrics and model selection), as it read `steps/catalog.py` before.
- **Note 2026-11-12 (clean-architecture pass)**: the exception is gone and the cycles with it. `metrics.py` and `model_selection.py` moved to `runtime/step/`; `application/system_prompts/general.py` became `runtime/step/system_prompt.py`; `assembly/model.py` became `runtime/profile/assembled.py` (the runtime no longer imports `assembly/`). The data of the ports moved to `domain/`, the application is given its files and settings through two ports (`support/environment.py`), and `tests/test_clean_architecture.py` enforces the rule.
- **Note 2026-11-12 (domain use)**: `infrastructure/` no longer imports `domain/`. `application/dtos/outbound/` exposes the domain's own classes to the outbound adapters, `application/mappers/` holds the conversions (`response_mapper.py` moved there from `infrastructure/outbound/llm/`, and the message request and answer DTOs are built by `mappers/inbound/message_mapper.py`), and `domain/operations/` stays for logic over domain objects only.
- The history (tasks, proposals, ADRs written before 2026-11-09) names the old paths; this table translates them. It is not rewritten.
- **Note 2026-11-12 (LLM adapter folders)**: `infrastructure/outbound/llm/` is split by who knows the SDK: `vercel/` holds the only code that imports `ai_sdk` (`adapter.py`, `messages.py`, `options.py`, `models.py`, `tool_adapter.py`), and `shared/providers/`, `shared/tools/` and `shared/schemas/` do not (`tests/test_llm_layout.py`). `VercelAIConfig` became `LLMConfig`; `provider_models.py` is `vercel/models.py` plus `shared/providers/routes.py`; `tools.py` is `shared/tools/resolver.py` plus `vercel/tool_adapter.py`. No behaviour changed.

<!-- ===== END FILE: docs/decisions/ADR-016-runtime-folder-layout.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-017-ci-cd-github-actions-and-kubernetes.md ===== -->

# FILE: `docs/decisions/ADR-017-ci-cd-github-actions-and-kubernetes.md`

(Section: Decisions (ADRs))

---

# ADR-017 — Delivery by GitHub Actions to K3s, as a container, with a kill switch

**Status:** Accepted for the first run (2026-11-10, branch `feature_deployment`). Written, **not yet run**. ADR-016 (the runtime folder layout) is independent of this one.

## Context

Until now ai-agent was started by hand (`composition_root/main.py`) and [deployment](../deployment/deployment.md) said the repository had no Dockerfile, manifests or workflow. `dynamics_microservice` (Go) already has a pipeline: verify on pull requests, build an image to GHCR, deploy to a K3s cluster managed with Rancher, one Kubernetes Secret per application built from GitHub Variables and Secrets. The owner asked for the same for ai-agent, with an internal GitHub variable that turns the deploy off, and for a check that the names of the environment variables fit.

## Decision

1. **The same shape as `dynamics_microservice`**: `verify-topic-branch`, `verify-pr`, `deploy-to-dev` (push to `feature`), `deploy-to-prod` (push to `main`), `~flow-*` and `~step-*` reusable workflows, the namespaces `development` and `production`, a NodePort Service whose port is `30000` or `31000` plus `PORT_OFFSET`, one Secret `<PROJECTNAME>-secrets` read with `envFrom`, and one repository Variable or Secret per setting. The `APP_CONFIG_*` blocks of the Go service are not used: ai-agent has no free-named settings, so every setting is listed by name in `.env.github`.
2. **Kill switch**: the repository Variable `DEPLOY_ENABLED`. `false` skips build, deploy and notify in `~flow-deploy.yml`, so it also stops a manual run. Unset or any other value deploys (the literal reading of the request; to make "unset" mean "off", change `!= 'false'` to `== 'true'` in that file).
3. **What changes for Python**: Step 3 runs `scripts/split_schemas.py`, `scripts/check_agent.py` and `pytest` instead of Go's vet and test; Step 2 drops Go and keeps YAML, JSON, Markdown, Dockerfile and GitHub Actions (Python is not linted: the project has no linter configuration and one with defaults would fail on correct code); the image is `python:<version>-slim` with a virtual environment, non-root, read-only root filesystem.
4. **The listen address was renamed to the Go service's name.** `AI_AGENT_HOST` and `AI_AGENT_PORT` are replaced by `HTTP_ADDR` (`host:port` or `:port`, default `:7998`, parsed by `infrastructure/inbound/http/address.py`): the pipeline computes one `HTTP_ADDR` from the port scheme, as it does for the Go service. The workflow also computes `PROJECTNAME` and `APP_ENV` (read by `shared-logging`). `AI_AGENT_RELOAD` has no Go counterpart and is not computed: the Dockerfile sets it to `0` (the code default `1` would start uvicorn's reloader in the cluster). `LOG_*` and `APP_ENV`, which the code reads through `shared-logging` but `.env.example` did not list, are now listed.
5. **`shared-logging` is bundled as a wheel in `vendor/`**, like `contracts`, because `-e ../shared-logging` needs a sibling checkout that neither the image build nor the CI runner has (and `shared-logging` is not in a repository of its own). The wheel is a snapshot of `../shared-logging` 0.1.0; refreshing it after a change there is manual.
5. **Every variable of the project is a Variable or a Secret**, with the name the code reads (keys and private hosts are Secrets), so a provider added later needs no workflow change. The URL of `dynamics_microservice` is the exception: it is one secret per environment, `DYNAMICS_MCP_URL_DEVELOPMENT` and `DYNAMICS_MCP_URL_PRODUCTION`, written as `DYNAMICS_MCP_URL`. The deploy stops when no provider key is set.
6. **One replica**, because the sessions are in process memory ([ADR-009](ADR-009-sessions-in-process-memory.md)).

## Consequences

- A merge to `feature` deploys to `development`, and a merge to `main` deploys to `production`, unless `DEPLOY_ENABLED` is `false`. Branch protection must require the jobs of `verify-pr` (set in GitHub, not in the repository).
- A change to `../shared-logging` does not reach the image until its wheel in `vendor/` is rebuilt; a stale wheel is silent.
- The image installs every package of `requirements.txt`, including the pinned ones that no code imports (`langchain*`, `pymongo`, `google-genai` and others) and `pytest`; trimming them is a separate change.
- `dynamics_microservice` has to be reachable from the pod: `DYNAMICS_MCP_URL` is a Secret per environment (a cluster service name such as `http://<its PROJECTNAME>.<namespace>.svc.cluster.local:<its port>/mcp` should work, not verified). Neither service authenticates ([security](../security/security.md)).
- Not verified at all: the pipeline itself, the image build, the memory and CPU requests, and that the Markdown and Dockerfile lint pass in Super-Linter. See known gap 7 of [requirements](../requirements/requirements.md).

<!-- ===== END FILE: docs/decisions/ADR-017-ci-cd-github-actions-and-kubernetes.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-018-mcp-job-follow-up-per-server.md ===== -->

# FILE: `docs/decisions/ADR-018-mcp-job-follow-up-per-server.md`

(Section: Decisions (ADRs))

---

# ADR-018 — The follow-up of an MCP job is code, chosen per server

**Status:** Accepted (2026-11-11, the maintainer's answers to [Q10](../setup/questionnaires/Q10_mcp-job-follow-up.md), recorded in [T-07.1](../tasks/T-07_mcp-job-follow-up/T-07.1_decisions.md); two changes to the first proposal: decision 3 is all or nothing, decision 8 offers the shipment tools). Epic [T-07](../tasks/T-07_mcp-job-follow-up/T-07_mcp-job-follow-up.md). **Built on 2026-11-11** (T-07.3 to T-07.7 and T-07.10: the interface, the loop, `dynamics_v1` and `dynamics_pending`, the operator prompt without job rules, the shipment tools; see "What was built" at the end); **not yet run against the real service** (T-07.9). It changes decision 3 of [ADR-011](ADR-011-mcp-streamable-http.md) (a `running` answer is followed up by the operator step) once it is accepted and built.

## Context

A tool call may answer before its query is done and hand back a job to read later. ADR-011 decided that the **operator step** (an LLM) follows that up once with `get_job_result`, and `prompts/5_mcp_operator.txt` says how: look for `status: running`, take its `job_id` and `next_offset`, call `get_job_result` once with `offset_rows`.

A call made on 2026-11-11 to `customer_orders` (`customer_no` CL-1001, `scope` open) on the `Dynamics-Development` server showed that the real answer does not have that shape:

- The first answer was `## open_orders (open)` and `note: pending: the query is still running as job <id> (running): read it with get_job_result`. There was no `status: running` line and no `next_offset`.
- The job answered with `returned`, `total`, `job_id`, `offset: 0` and the table; with the job done there is no `next_offset`.
- With `scope` all the answer is two tables, so each one can have its own job. The rule "once" does not cover that.
- A bad guess by the operator ends as a "pending" text taken as the result, and the writer tells the user that the query is still running when it may be done.

Two more facts shape the decision:

- **The MCP servers differ and not all can be changed.** Some are ours (`dynamics_microservice`), others will not be. A fix that depends on one server changing its answer does not hold for the others.
- It was not checked whether the shape seen on 2026-11-11 is a change of the Go service or a difference between that server and the one used in T-01.9. The fake server of `tests/test_mcp_dynamics_flow.py` and `tests/fixtures/dynamics_tools_snapshot.json` follow the older shape.

> **Note, 2026-11-11 (later the same day):** the call described above was made on `Dynamics-Development`, an **older** version of the service. The current one (`local-dynamics`) already has the contract this ADR asks for in decision 6 (`status: ok | running | error`, `job_id`, `retry_after_seconds`, a status per table; `docs/api/mcp.md` of the Go service), so `dynamics_v1` is that contract and `dynamics_pending` is the legacy shape, kept until the Go service drops its `note: pending: …` lines (not before 2027-01-11). The decisions below stand.

## Decision

1. **The follow-up is code, not a prompt.** The MCP adapter (`MCPToolExecutor`, `infrastructure/outbound/mcp/`) detects a job in the answer of a call, reads it with the server's read tool and gives the operator the final answer, or a plain "still running" when the budget ran out. The operator no longer follows jobs up and its prompt loses the `RUNNING ANSWERS` section.
2. **The protocol is declared per server.** Each `mcps/<server>.json` has a `job_protocol`:
   - `none` (the default): the server has no jobs and nothing is done. A new server cannot break.
   - A named protocol built in code, such as `dynamics_v1` (`status: running` with `job_id` and `next_offset`) and `dynamics_pending` (the `pending … job <id>` note).
   - `custom`, later and only when a real server needs it: a pattern for the id, the name of the read tool, the name of its offset parameter, and the signs of "done" and "still running".
3. **One interface, one adapter per protocol.** Four operations: `detect(answer)` returns a `job_id` and an optional offset, or nothing; `poll(job_id, offset)` reads it; `is_done(answer)`; `cancel(job_id)` when the server allows it. The generic part does what is common: short waits between tries, the shared budget of 60 s (`MAX_TOOL_WAIT_SECONDS`), `cancel_job` when the budget ends, and `offset_rows` only when there is an offset. **One job per table, all or nothing** (Q10-9): an answer that holds several jobs (`scope` all gives two tables) has every job followed; if one does not end in time the ones still running are cancelled, no table is given (a table that did end is discarded) and the reply says the query is still running.
4. **Only the declared read tool is called, only with the id the code found.** The text of an answer never decides which tool is called or with what (an answer is data, ADR-011 decision 7). This replaces the operator's exception to "call only the tool in `action.mcp_context.tool_name`".
5. **A shape the protocol does not know fails visibly.** One log line with the server name and the outcome, never the content (ADR-011 decision 6), and the user hears that the query could not be completed, not an empty result.
6. **For the servers we own**, the target shape is a header `status: ok | running | error`, a `job_id`, a `retry_after_seconds` and the same format for every table of an answer. It is a request to their maintainers, not a condition: the agent works with the shape each server has today. `MCP_JOB_WAIT` of `dynamics_microservice` must stay below `AI_AGENT_MCP_CALL_TIMEOUT_SECONDS` (30 s).
7. **Tests.** A fake server for each protocol, with the shapes seen on a real server, including a job that ends on the second read, a `scope` all answer with two jobs and a job that never ends (the budget and `cancel_job`). A snapshot of a real answer per protocol is refreshed by hand.
8. **In this change (Q10-11):** the tools `order_shipments`, `shipment_status` and `shipment_tracking` that the server lists today are offered: `allowed_tools`, the snapshot of the tool list, the planner rules, tests and documents (task T-07.10, after the real answers of the service are known). Until it is done they stay hidden.

## Order of work (planned)

1. The interface and the protocol `none`: no change in behaviour.
2. `dynamics_pending` and `dynamics_v1`, with their tests.
3. The operator prompt without its job rules; the golden regenerated on purpose after reading its diff.
4. The documents: `docs/api/api.md`, `docs/architecture/architecture.md`, `docs/rules/schemas-and-prompts.md`, `docs/configuration/environment-variables.md` (the `job_protocol` field) and the task board.
5. The shipment tools (T-07.10), once the answers of the service are known.
6. `custom`, only when a server needs it.

## Consequences

- Positive: a job is followed the same way whatever the model does; each server has its own shape without code outside its adapter; a server that cannot be changed is covered; the budget and the cancel are in one place and tested.
- Negative: all or nothing throws away a finished table when its sibling is slow; more code in the adapter; a change in a server's shape is not absorbed until its adapter changes (it fails visibly instead); one more field in the server file; a new ADR-011 note and a golden change.
- Open: whether the shape of 2026-11-11 is the final one of the Go service (to confirm with its maintainer), and the short wait between tries (a constant, to measure on a real run).

## Alternatives not taken

- **Only a better prompt** (accept both shapes, `offset_rows` only when there is a `next_offset`): the cheapest, and it stays as the fallback if this ADR is not built, but it keeps depending on the model reading free text, and it does not cover two jobs in one answer.
- **Only change the server**: it does not help the servers that cannot be changed.
- **A follow-up as a second planned action**: ruled out in ADR-011 and for the same reasons.
- **One regular expression for every server**: it breaks with the first server that has another shape and hides which one it was.

## What was built (2026-11-11)

- `infrastructure/outbound/mcp/`: `job_protocol.py` (interface, `none`, registry, check of a server file's job settings), `job_follow_up.py` (the loop), `job_protocols/` (`dynamics_v1`, `dynamics_pending`) and the hook in `tool_executor.py`. The interface grew from the first proposal: `state` (done, running or unknown) replaced `is_done`, and `merge` was added. A job whose id cannot be read is detected as an empty id and fails as an unknown shape.
- New outcomes `job_done`, `job_running`, `job_cancelled`, `job_unknown_shape` in `TOOL_OUTCOMES`; one warning, `MCP job answer not understood`, with the server name and the protocol only.
- **`dynamics_v1` is the jobs contract of `dynamics_microservice` since 2026-11-11** (decision 6 asked for it and the Go service delivered it: `status: ok | running | error`, `job_id`, `retry_after_seconds`, a status per table). `dynamics_pending`, the shape first seen on an older server, is legacy: the Go service keeps its `note: pending: …` lines until at least 2027-01-11 and says ai-agent moves to `dynamics_v1` before then. `mcps/dynamics_microservice.json` declares `dynamics_v1`.
- The operator prompt has no job rules (golden changed on purpose: only the phase 5 prompt). The shipment tools (decision 8) are offered: allowed tools, planner and writer rules, `capabilities.txt` (shared, so the golden changed in 76 calls: only the prompt length and hash).
- **`job_recall_tools` (T-07.11)**, found after the Dynamics session answered (T-07.2): a composed tool (the three shipment tools) that becomes a job names only an inner query; reading it gives the wrong rows, so the server file lists such tools and they are called again with the same arguments after 3 s. It refines decision 4: still no tool outside the server file's lists, and never one an answer names.
- Not built: `custom` (decision 2), reading the pages after the first of a result (`complete: no`), a spoken "one moment" (Q10-7). Tests: 1493 pass; scripted servers and the Go service's own contract snapshots as fixtures.
- **First real run (T-07.9, 2026-11-11):** four messages on `dynamics` with real models against the current local service: orders and the two shipment tools answered right, all calls `ok` in under 1 s, so **no job occurred and the follow-up was not exercised against the real service**. The `.env` URL points at an older service (no shipment tools, no `status` line): `dynamics_v1` needs the new service before or with the agent (against the old one a pending answer would not be detected; the writer would say it is still being worked on).
- Open: a run that makes a job happen; a call of two chained slow steps can take 50 s while the per-call limit is 30 s (T-07.2 open point); the shipment tools were not run by the Go service against the real sandbox.

## Note, 2026-11-12: the files moved

The code of this ADR is the same; its files are now `infrastructure/outbound/mcp/jobs/`: `protocol.py` (was `job_protocol.py`: the interface and `none`), `registry.py` (the protocols by name; was in `job_protocol.py`), `settings.py` (the check of a server file's job settings; was in `job_protocol.py`), `follow_up.py` (was `job_follow_up.py`) and `protocols/` (was `job_protocols/`). The protocols no longer register themselves: `registry.py` lists them, so the lazy import that `job_protocol.py` needed is gone. The text above says where each thing was when it was built.

The same day the rest of `outbound/mcp/` was grouped by usage (`config/`, `connection/`, `catalog/`, `execution/`; only `server.py` stays at the root); `tool_executor.py`, where the hook of this ADR lives, is `execution/tool_executor.py`.

<!-- ===== END FILE: docs/decisions/ADR-018-mcp-job-follow-up-per-server.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-019-fast-tool-path.md ===== -->

# FILE: `docs/decisions/ADR-019-fast-tool-path.md`

(Section: Decisions (ADRs))

---

# ADR-019 — A fast tool path as a common module; profiles choose its MCP servers and steps

**Status:** Accepted (2026-11-11, the maintainer's answers to [Q11](../setup/questionnaires/Q11_fast-tool-path.md), recorded in [T-08.1](../tasks/T-08_fast-tool-path/T-08.1_decisions.md)). Branch `feature_fast_profile`. **Built on 2026-11-11 (T-08.2 to T-08.8); the fixed messages ran on the real models on 2026-11-11 (T-08.9; the maintainer has not ticked the reports).** Measured (T-08.7): the `fast` flow about 10 s; median 11.2 s for `dynamics_fast_triage`, 19.8 s for `identification` + `dynamics_fast` (the Gemini triage), 21.5 s for `dynamics`. Two changes from the first proposal: there are **two profiles** (with and without the triage, decision 3) and **a profile can list its own steps** (decision 3, task T-08.10).

## What was understood (confirmed by the maintainer)

1. A simple data request, such as "How are my orders? I'm CL-1001", has to answer in **20 s at most**. Today it takes 37 to 46 s.
2. There is **no Dynamics-specific path**. A **common module** handles "a request that needs at most one read-only tool call" and knows no MCP server by name.
3. **The profile decides** which MCP servers it uses (its `tools`) and which steps run (its flow and its step overrides). A profile for another server, or for another set of steps, is a JSON file, not code.
4. `special` and `dynamics` stay as they are, for requests that need a real plan.

## Context

- **Measured on 2026-11-11** (`dynamics` profile, `claude_mixed`, the current local service, two runs): 8 sequential model calls, about 49,000 tokens, the tool call 0.6 to 1.8 s.

  | Step | Tokens out | What it really does |
  |---|---|---|
  | `mcp_operator` | 917 | Rewrites the table the tool returned |
  | `data_engineer` | 780 | Copies the same table again |
  | `cognitive_worker` | 396 | An extra action nobody asked for |
  | `project_manager` | 390 | The plan (11,570 tokens in) |
  | `editor_in_chief` | 279 | Final polish |
  | `draft_writer` | 228 | The reply |
  | `triage_specialist` | 124 | Classify |
  | `safety_quality_gatekeeper` | 63 | Always "no confirmation" for reads |

  Latency follows the tokens a call **writes**, so the three copying steps are the cost. **Time per step, measured later the same day** (T-08.2: 3 runs of the simple message, 38.7 to 40.6 s each; seconds per step in its Notes): the operator 11.4 s, the data engineer 6.4 s and the cognitive worker 6.0 s are 61 % of the time; the planner 4.1 s, the triage 3.4 s, the editor 3.1 s, the writer 2.9 s and the gate 1.7 s are the rest. **After T-08.3** (the direct call, with the arguments of the tool now written by the planner as JSON text under Claude: see ADR-013 note) the same message takes 23 s in two of three runs (38 s in the third, a slow provider): 6 calls and 31,000 tokens.
- [ADR-015](ADR-015-profiles-flows-steps.md) gives the layers: a profile names a flow, its tools, its models and its prompt appends; a flow is a JSON list of steps; a step is a JSON declaration or a code step. [ADR-016](ADR-016-runtime-folder-layout.md) gives the folders.
- [ADR-018](ADR-018-mcp-job-follow-up-per-server.md) already makes the MCP adapter follow jobs in code, so the new module must not do that again.
- The client chains profiles: it asks `identification` first. A profile can **require** that classification as `inputs`, as `chat` does, so a fast flow needs no triage of its own.
- **Two limits today.** `ToolDefinition` has no read-only information. A profile's inline `steps` are accepted by the check but the runner refuses to run them (`needs steps as files`).

## Decision

1. **A new flow `fast`** (`flows/fast.json`) with three steps, in a step group `fast`:
   - `tool_selector` (LLM, one call) chooses the tool call, asks for a missing input, or says no tool fits.
   - `tool_caller` (**code**) calls the tool through the adapter. Jobs are already handled there (ADR-018).
   - `answer_writer` (LLM, one call) is the draft writer and the editor in one.
2. **The module knows no server.** Nothing in `runtime/step/library/fast/` or in `support/tools/direct_call.py` names a server or a tool, and a test enforces it. What one MCP means (how to pick its tools, how to read its answers) lives in the profile's prompt appends under `prompts/profiles/`, as `dynamics` does today.
3. **The profile switches MCP servers and steps, and there are two profiles.** `profiles/dynamics_fast.json` carries `flow: fast`, `models`, `tools.servers`, `overrides.<step>.prompt_append` and `inputs.requires: [user_goal, task_category]`: for a client that chains `identification` (Orchestrator). `profiles/dynamics_fast_triage.json` (named `<server>_fast_triage`) lists **its own `steps`**: the triage, then the three steps of `fast`; it needs no `inputs`, for a client that sends only the message (a web chat, the portal). A profile for another server is the same file with other `tools` and other appends. **A profile can list its own steps with no flow file** (a profile's `steps`: the check accepts it today and the runner refuses it, so it is made to run in T-08.10); a shared list of steps is still a flow file. A different model or prompt for one step is an override. None of these needs code.
4. **`tool_selector` contract.** It reads `message`, `history`, `answers`, `user_goal`, `task_category` and the tools its scope offers. It writes **one** action (`mcp_tool_call` with a complete `mcp_context`), or `required_inputs` for a missing value (the pause and resume of the special flow are reused as they are), or one `generation` action when no tool fits. It reuses the existing `actions` and `next_step` schema pieces, so there is no new schema and no new `domain/` object. Its prompt is short; the tool descriptions are its main input.
5. **`tool_caller` contract.** It calls the action's tool with its parameters through the new port method `call_tool`, inside the tool scope of the step. The result goes to `action.output` untouched; a tool error goes to `action.error`. Each call is still recorded (`record_tool_call`). No model rewrites the answer: it already follows the contract.
6. **`answer_writer` contract.** It reads `message`, `user_goal`, `task_category` and `actions`. It writes the reply (`user_goal.expected_outcome`, as the editor does) and `next_step`. The rules of language, plain text, one honest sentence per error and `Pendiente` stay in the profile's appended prompt, so they are not Dynamics rules in the common prompt.
7. **One shared direct-call helper**, `support/tools/direct_call.py`, used by `tool_caller` **and** by `ActionExecutor` for any independent MCP action (no dependencies, no subactions, a complete `mcp_context`). The LLM operator stays only as the fallback for dependent actions, and the data engineer only for an answer without the contract shape. This also shortens `special` and `dynamics`.
8. **Read-only only.** The fast path runs a tool only if the profile's scope allows it **and** the tool is read-only. `ToolDefinition` gets a `read_only` flag from the MCP `readOnlyHint` annotation, which the Dynamics tools already set. A tool without the hint is refused. **The check is at run time**: `assemble()` works from files only (T-05.6) and the annotation is on the live server, so the selector is shown only the read-only tools of its scope and the caller refuses any other one (T-08.4; corrected on 2026-11-11 when the tasks were written).
9. **Not in scope:** more than one tool call, actions that depend on each other, tools that need confirmation, a gate step, and a router inside the service (ADR-015 forbids it). A request that needs more is for `dynamics`, chosen by the client.
10. **Target and measure.** The median of 5 real runs of the simple message is **20 s or less**. The estimate is **8 to 14 s** (two model calls of 3 to 6 s, as the measured steps suggest, and a tool of 1 to 2 s); the fast flow itself is **not measured** yet. `duration_ms` is added to the record and the log line of an LLM call first (T-08.2), so every later change is judged in seconds.

## What changes

| Today | After |
|---|---|
| A simple read = 8 model calls | 2 model calls and one code step |
| The operator and the data engineer copy the tool table | The tool answer goes through as it is |
| A profile can only reuse a full-plan flow | A profile can use `fast`, or any other flow file |
| `ToolDefinition` has no read-only flag | `read_only`, from `readOnlyHint` |
| An LLM call has no duration in the log | `duration_ms` in the record and the log line |

## Files

**New:** `flows/fast.json`; `profiles/dynamics_fast_triage.json` (with its own token hash); `step_defs/{tool_selector,tool_caller,answer_writer}.json`; `prompts/50_tool_selector.txt` and `prompts/51_answer_writer.txt`; `runtime/step/library/fast/tool_caller.py`; `support/tools/direct_call.py`; `profiles/dynamics_fast.json` (with a real token hash); a model set for the profile (name to decide); this ADR; the epic folder `docs/tasks/T-08_fast-tool-path/`.

**Changed:** `application/assembly/assemble.py`, `application/runtime/profile/assembled.py` and `application/runtime/profile/runner.py` (a profile's own steps run); `application/ports/outbound/mcp_ports.py` (`call_tool`; `ScopedTools` forwards it with its scope); `infrastructure/outbound/mcp/tool_executor.py` and `tool_catalog.py`; `domain/value_objects/llm_request/tool.py` (`read_only`); `runtime/step/library/special/action_executor.py`; `runtime/step/build.py` and `functions.py` (the builders and the input function of the new steps); `support/metrics.py` and `runtime/step/runner.py` (`duration_ms`).

**Tests and generated files:** new tests for the direct call, the three steps, the read-only check, the "no server name in the module" check and the assembly of the new profile. The golden file changes **on purpose**: a new profile block, and the scenarios that run an MCP action lose their `phase5` and `phase6` calls. `docs/models/profiles.md` is regenerated.

**Documents:** `architecture.md`, `schemas-and-prompts.md`, `monitoring.md`, `requirements.md` (a latency requirement, marked planned), `profiles/README.md`, `CLAUDE.md` and the task board.

## Consequences

- **Positive:** a second MCP server needs only a profile file and a prompt append. The path is deterministic and measured. `special` and `dynamics` get faster too.
- **Negative:** there are two ways to answer a data request, so two sets of prompts to keep right. A fast selector on a cheap model can pick the wrong tool; the fixed messages are the judge. A request that needs two tools is not for this profile. The client must chain `identification` first.
- **Risk:** the selector's input is mostly the tool descriptions, so a server with many tools makes it slower and less exact.

## Alternatives not taken

- **A flow written only for Dynamics.** Rejected by the maintainer.
- **Only trimming `special`.** Removing the operator, engineer and worker copies reaches about 18 s but leaves no margin. Its useful part is kept (decision 7).
- **One model call that uses the tools itself** (one agentic step doing selector, caller and writer). Fewer files, but it gives up the tool allow-list check, the read-only check and the per-step metrics. Revisit if two calls are still too slow.
- **One flow file per variation only.** It works today, but the maintainer wants a profile to set its own steps (Q11-7), so a profile's `steps` are made runnable (T-08.10); the flow `fast` stays a file because two profiles share its steps.

## Plan of work (epic T-08, done up to T-08.8 on 2026-11-11)

1. **T-08.1** Decisions (the questions below).
2. **T-08.2** `duration_ms`, so the before and after are measured.
3. **T-08.3** `call_tool` and `direct_call`, used by `ActionExecutor`. Measure `dynamics` before and after.
4. **T-08.4** The `read_only` flag from the annotation, and its check.
5. **T-08.5** The three steps, the flow, the prompts and `dynamics_fast`.
6. **T-08.6** Tests and the golden file.
7. **T-08.7** Tuning on the real models, one change at a time (the T-06 rule).
8. **T-08.8** Documents.
9. **T-08.9** Real run of the fixed messages for `dynamics_fast` and `dynamics_fast_triage`, compared with `dynamics`.
10. **T-08.10** A profile's own steps run (before T-08.11).
11. **T-08.11** The profile with the triage, `dynamics_fast_triage`.

## Decisions taken (Q11, 2026-11-11)

1. **Names:** profile `dynamics_fast`, flow `fast`.
2. **Triage inside the flow:** two profiles. `dynamics_fast` has none and requires `identification` as `inputs`; **`dynamics_fast_triage`** has it and needs no `inputs`.
3. **Read-only check:** by the `readOnlyHint` annotation, at run time.
4. **A request that needs more than one tool:** the reply says it plainly; the client picks `dynamics`.
5. **Different steps per profile:** a profile lists its own steps (T-08.10); a shared list stays a flow file.
6. **Models:** Haiku on the selector and the writer, Sonnet only if the quality fails.
7. **The direct call also in `special` and `dynamics`:** yes.
8. **Branch:** `feature_fast_profile`, commits only when the maintainer asks.

Also: the client is one thing today and uses one profile (which one was not said; the choice between the fast and the full profile is not needed yet); only `dynamics_microservice` uses the module for now; the 20 s are the request to the fast profile, the median of 5 runs; every real run is asked first; if 20 s is not reached the maintainer is asked; the planner's extra action is not fixed in this epic; the token of a new profile is shown once in chat and only its hash is written; whether the deployed environments point at the new Dynamics service is unknown.

## Acceptance

- The median of 5 real runs of the simple message is 20 s or less.
- The fixed messages for the profile are answered right when the maintainer reads them.
- No server name appears in the module, and `check_agent.py` passes.
- `dynamics` and `special` are no worse on their fixed messages.
- The documents are true.

<!-- ===== END FILE: docs/decisions/ADR-019-fast-tool-path.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-020-domain-base-objects.md ===== -->

# FILE: `docs/decisions/ADR-020-domain-base-objects.md`

(Section: Decisions (ADRs))

---

# ADR-020 — The domain layer is a set of base objects (`domain/base_objects/<object>/`) with one-way layers, plus `operations/`, written from scratch

**Status:** Accepted (2026-11-16, by the maintainer in [Q12](../setup/questionnaires/Q12_domain-base-objects.md); epic [T-09](../tasks/T-09_domain-base-objects/T-09_domain-base-objects.md)). **Built on 2026-11-16 and 2026-11-17** (T-09.1 to T-09.9; see *What was built* below). It changes where objects live and splits some classes by responsibility; the data folders and the JSON schema do not change. The layout is [domain-layout.md](../tasks/T-09_domain-base-objects/domain-layout.md).

## Context

`domain/` held 55 files grouped by kind (`entities/`, `value_objects/`, `errors/`) and by the LLM call (`llm_request`, `llm_response`). The objects the service is about were not there: `Flow`, `Step`, `AssembledProfile`, `Agent`, `FlowState`, `PausedRun`, `UserSession`, `PromptOverride`, `SchemaRef` and the model-set data lived in `application/`, mixed with the code that runs them. Reading the code for this decision found:

- `Flow` and `Step` hold functions bound to `PhaseRunner` and `McpToolsPort`, so they could not be domain objects as they were.
- `FlowState` has seven responsibilities (data, load, convert, confirm, pause rules, prompt text, reply).
- `failure.py` and `model_selection.py` mix pure rules with `os.environ` and `sleep`.
- `Payload` imports a response object (`Intent`) and needs `SelectedModel` and `ToolDefinition`, so a layout that puts models or tools above the LLM objects would be circular.
- Several schema properties (`confidence`, `tone`, `length`, `required_servers`...) have no class.

The first plan moved the code piece by piece with a shim at every old path. On 2026-11-16 the maintainer moved `application/`, `composition_root/`, `domain/` and `infrastructure/` into `old/` instead, to start from a fresh place.

## Decision

1. The domain is `domain/base_objects/<object>/` and `domain/operations/`. Each base object has its **root file named after the folder** and **both `value_objects/` and `entities/`, even when empty**; `helpers/` and `errors/` when needed. The objects of `llm/response/` have one value object per schema property; every object of `llm/request/` has the same shape.
2. **Layers go one way**, checked by a test: `_shared` < `llm/_shared`, `prompt`, `movement`, `user` < `llm/request`, `llm/response` < `model_set`, `mcp` < `step` < `flow` < `profile` < `agent_configuration`, `session` < `operations`. `llm/request` and `llm/response` never import each other; `Intent`, `SelectedModel` and the provider ids are in `llm/_shared`.
3. **The domain is data and pure rules.** `Flow`, `Step` and `Profile` are declarations that run nothing; what builds and runs them is written with `application/` later. No file, variable, logging or sleep in the domain.
4. A domain object may have `to_dict` and `from_dict` for its own fields (pure, no I/O); reading JSON files stays outside.
5. A rule that needs two objects of the same layer goes to `operations/`. A class that mixes responsibilities is split by responsibility, one file each.
6. `session` and `user` are base objects; the pause of a session (id, profile, run) is one object with its own rule, `resolve_pause`.
7. The request object is `Request`; the registry of the configured service is `AgentConfiguration` (folder `agent_configuration/`).
8. **Written from scratch, `old/` as reference.** The body of a pure rule is copied and adapted; what mixed responsibilities is rewritten. There are no shims. The old code is read, never edited, run or imported.
9. **The data folders are a contract** (`config/`, `flows/`, `profiles/`, `step_defs/`, `model_sets/`, `prompts/`, `schema/`, `mcps/`): their format and the schema do not change; every real file loads into its typed object.
10. **New value objects check sensible ranges, not only the schema.** The rules of T-09.3 that are stricter than the old code are listed in T-09.1, "Consequence of 11" (a primary intent is one of the schema's six, an email has the shape name@domain, a count of tokens or a cost is not negative...). *Corrected 2026-11-17:* the first text named `confidence` between 0 and 1, but the schema already says so and the old `Intent` already checked it.

## Consequences

- `old/` is the only copy of the working behaviour. Nothing runs (service, scripts, Docker image) until `application/`, `infrastructure/` and `composition_root/` exist again; `old/tests` is a list of behaviours to preserve, not code to repair. New tests are written per object under `tests/domain/`.
- The four guard tests (layers, shape, schema, purity) are the checklist of the work.
- **Decision 10 makes the domain stricter than the old service in the places T-09.1 lists** (for example a primary intent outside the schema's six, which the old code accepted). What the service does with a rejected model answer is not decided here: it is an open point of the `application/` redesign (T-10, not planned yet).
- Package names use underscores; the new file names are the final ones (`action_id`, `task_domain`, `next_step_status`...), nothing is renamed later.
- The documents of the other layers keep a "code in `old/`" note until their redesign.

## What was built (2026-11-17)

The domain had 218 modules (198 in 14 base objects, 20 in `operations/`) and has 196 since the helpers tied to one object became methods (176 and 20) and 1968 tests under `tests/domain/`; every real file of the data folders loads into its typed object and is written back exactly as it is. Described in [docs/architecture/domain.md](../architecture/domain.md). What differs from the plan above, each in its task file:

- **`Flow`, `Step` and `Profile` are declarations**, as decided; a profile that lists its own steps holds an anonymous `Flow` named like the profile (T-09.7). `FlowState` is data only and its seven responsibilities are nine functions in `flow/helpers/` (T-09.6).
- **`SessionMetrics` is in `session/entities/` as data only**; the roll-ups are `operations/metrics` (T-09.8, T-09.9).
- **Ids are not made in the domain** (`SessionId`, `PauseId`): the application makes them.
- **`operations/` returns reports instead of raising:** the assembly checks give an `AssemblyReport`, so one wrong profile disables only itself; `raise_on_errors` is the strict mode (T-09.9).
- **`check_response_schema` stayed a test tool** (`tests/architecture/domain_guard/layout_rules.py`): it reads files, which an operation may not do.
- **Cross-object checks live in `operations/assembly`**, not in the objects: a flow lists declared steps, a model set names steps that have a model, a profile's overrides name steps of its flow, and so on (T-09.6, T-09.7, T-09.9).
- **`session` may import `mcp`** (`SessionMetrics` holds `ToolCallRecord`), and `step` may import `model_set` and `mcp`: the table of layers in `layout_rules.py` was widened in T-09.6 and T-09.8.
- **The rules stricter than the old code** are listed in each task file and gathered in T-09.12.
- **`entities/` is optional (2026-11-17, after T-09.12).** Decision 1 said `value_objects/` and `entities/` exist even when empty. An empty `entities/` is clutter (`user` and `step` have none), so the guard now requires only `value_objects/`; `entities/`, `helpers/` and `errors/` exist when the object has something for them.
- **A function tied to one object is its method (2026-11-17, after T-09.12).** The first plan put the rules of `FlowState`, the reading of a `Response`, the token and input checks, the profile hash and the pause rule in `helpers/` files. Each of them works on ONE value object or entity, so it moved into it (`FlowState.confirm`, `Response.from_model_json`, `TokenHash.matches`, `InputNeeds.accepted`, `Profile.compute_hash`, `Session.resolve_pause`, `PromptOverride.apply`, `SpeechRate.seconds_for`, `ModelSet.from_file`, `Action.block_mcp_calls`, `DirectCall.of_action`, `FlowResult.as_response`, `PauseConditionName.holds`, `Email`). `helpers/` keeps only what is not attached to one object: a function over plain data or a collection (`strip_markup`, `with_outputs`, `has_contract_shape`), over a possibly missing object (`read_only_refusal`, `decide_access`) or over several objects (`new_state`, `result_builders`). This replaces the sentence of decision 5 that said a class that mixes responsibilities is split into files by responsibility: it is split by responsibility inside the class when the pieces are small and tied to it, and in `helpers/` only when they are not.

Dropped from the first plan: `StepDefinition`, `StepInfo`, `retry_rule`, `result_source` (a step is a `Step`, `retry_on_status` is a bool of `StepRef`, `result_from` a `StepName`), `step_activity` as an object (a table of `operations/failure`).

## Open points

The `old/` reference may be refined later (Q12-10). The redesign of `application/` and `infrastructure/` is a later epic.

*Note 2026-11-18 (T-10.20):* the domain has 197 modules and 1992 tests: the application asked for `ToolAnswer`, `FlowState.items_to_ask` and `take_inputs`, `Movement.from_model_item` and `Request.for_step` (requests R1 to R5 of the layout of T-10); `Response.to_dict` was proved to be the sections only (R6).

<!-- ===== END FILE: docs/decisions/ADR-020-domain-base-objects.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-021-application-layer.md ===== -->

# FILE: `docs/decisions/ADR-021-application-layer.md`

(Section: Decisions (ADRs))

---

# ADR-021 — The application layer, infrastructure and composition root are written again from the layout of T-10

**Status:** Accepted (2026-11-18, by the maintainer in [Q13](../setup/questionnaires/Q13_application-layer.md)). **Planned, not built:** epic [T-10](../tasks/T-10_application-layer/T-10_application-layer.md); the tree is [application-layout.md](../tasks/T-10_application-layer/application-layout.md). Nothing runs until T-10.14.

## Decision

1. The tree, the nine layers and the table of allowed imports of `application-layout.md` sections 2 and 3 (14 packages, 118 files), with guard tests (layers, shape, ports, purity, logging) and `tests/test_clean_architecture.py`.
2. Decided by me and accepted without a question (layout section 1, D1-D14): sync code; ports for files, variables, clock, ids and randomness; no module singletons and no step registry; `ToolActivityPort`; the tools of a call passed to `ask`; one `Request` builder; no `TextRequestDTO`; correlation id read by the HTTP adapter; no `os.chdir`; **`infrastructure` still never imports `domain`**.
3. What the service does with what the stricter domain refuses (Q13):
   - **A model answer:** retried on the same model up to `AI_AGENT_MAX_ATTEMPTS`, then an apology; no fallback model (the fallback stays for a lack of capacity, ADR-014).
   - **A file at start:** only what uses it is disabled and logged; **the service does not start when `default` is unusable**.
   - **A request field** (blank message or username, bad email, blank session id): new `error_code` `INVALID_REQUEST`, success false, an apology; the models are not called. `api.md` and `requirements.md` change in T-10.17.
   - **A tool the domain refuses:** that tool is skipped and logged (server name and a count, never text).
4. **What the models are told** is the JSON of `to_dict()`, not the Python `repr` of the classes. The golden file changes on purpose.
5. **`settings` and `initial_state` of a profile are applied** (the profile's number wins over the variable).
6. `scripts/describe_layers.py` writes the tree of `domain.md` and `application.md`; a test fails on drift.
7. **How we work:** no real call to a model until the maintainer asks (T-10.18 waits for that); `old/` is kept until all the checks pass and then deleted (T-10.19); the work stays on `feature_full_reorganitzation`, **no pull and no push**.

## Consequences

The service is stricter than `old/` in the cases above and answers `INVALID_REQUEST` where it ran a blank message. R1 to R6 (requests to the domain) are decided in T-10.1 follow-up. Dated notes are added here when each task is done.

## Note 2026-11-19: what was built (epic T-10)

The decisions D1 to D14 and the answers of Q13 were built as written (the Notes of each task `T-10.1` to `T-10.19` list every difference and every rule that is stricter than the old code). In short:

- `application/` has nine layers (`application.md`), 120 modules, and the guard tests of `tests/application/` keep them; `infrastructure/` and `composition_root/` follow the rule that `infrastructure/` never imports `domain/`.
- **Differences from the plan worth knowing**: the Claude schema check and its port were dropped (dead code, T-10.9); `load_mcp_servers` returns ALL servers and the MCP adapter decides which it can reach (`ReachableServers`, T-10.13); `composition_root` has an extra `McpAdapters` (the MCP side needs the assembly first, T-10.14); the scripts are a package with `scripts/tables/` (T-10.15); `scripts/check_docs.py` and `scripts/describe_layers.py` keep the documents true (T-10.15, T-10.17).
- **Behaviour that changed on purpose**: the `error_code` of a failed step is its kind; `INVALID_REQUEST`; the model's input text is JSON; profile `settings` and `initial_state` are applied; a refused model answer never goes to the fallback models; a tool the domain refuses is skipped; the service does not start without `default`.
- **Behaviour that differs and is the maintainer's call (T-10.16)**: the history of a request that asked a question now holds the question as the reply; the old history left it out.
- **Verified**: 3,500 tests with scripted models; the golden file of 21 scenarios differs from the old one only in the wording of the messages and the tools of the operator; the service started with no provider keys and answered `/health` and `/available`. **Not verified**: any real model call or real MCP server (T-10.18).

<!-- ===== END FILE: docs/decisions/ADR-021-application-layer.md ===== -->



<!-- ===== BEGIN FILE: docs/decisions/ADR-022-three-modules.md ===== -->

# FILE: `docs/decisions/ADR-022-three-modules.md`

(Section: Decisions (ADRs))

---

# ADR-022 — Three modules: engine, session_runtime and client_connection

**Status:** Accepted (2026-11-24, by the maintainer in [Q14](../setup/questionnaires/Q14_three-module-layout.md)). **Built** in epic [T-12](../tasks/T-12_three-module-layout/T-12_three-module-layout.md), T-12.1 to T-12.23 (2026-11-24 to 2026-11-26). **Not verified:** any real model or real service run of the new layout (T-12.24 asks first); the Dockerfile has not been built.

## Decision

1. The code is **three modules that behave like three projects**, plus `composition_root` and `resources/` at the root:
   - **engine**: what the agent IS and CAN DO. The configuration (profiles, flows, steps, model sets, MCP servers, prompts, prices) loaded, checked, kept as the current snapshot and changeable while the service runs; the one call to one model; the MCP client; usage; files; clock; ids.
   - **session_runtime**: what the agent DOES for a session. Sessions, messages, the selector (which profile, flow, steps, models and tools a message gets from the snapshot) and the runner.
   - **client_connection**: HTTP routes, the envelope, the correlation id and the admin routes.
2. Each module has `domain`, `application` (ports, DTOs, mappers, services) and `infrastructure/inbound` and `infrastructure/outbound`. The connection between two modules is plain code, not HTTP: the upper module's outbound adapter calls the lower module's inbound adapter (the "doors"), each side with its own ports and DTOs.
3. **Dependency rule** (`tests/architecture/test_module_rules.py`, strict): `engine` imports nothing of the others; `session_runtime` imports `engine/domain` (the **shared kernel**: declarations, model request and generic answer, tool, scope, usage records are read by both sides by the real names) and, only from its outbound side, the engine's inbound doors; `client_connection` imports only the inbound doors of the runtime; only `composition_root` knows all three. Inside a module `infrastructure` never imports `domain`.
4. The answers of Q14, as written in [T-12.1](../tasks/T-12_three-module-layout/T-12.1_decisions.md):
   - **The runtime decides what to do when a call fails** (the retries, the fallback list, the waits, `BAD_ANSWER` never going to a fallback); the engine makes ONE call to ONE named model and reports a failure as a `FailureKind` with its cause.
   - **A run keeps its snapshot to its end**: the swap of the current snapshot is never blocked, a change takes effect for the runs that start after it. A pause pins its own snapshot; at most 3 older pinned snapshots are kept, and a pause dropped for that reason answers `PAUSE_NOT_FOUND` / `discarded_pause` (never a run in progress).
   - **A reload is refused only when `default` cannot run**; any other profile with a problem is disabled and logged.
   - **The admin door and the file watcher are off by default**: `AI_AGENT_ADMIN_TOKEN` (routes `/admin/...` exist only when set, bearer token compared in constant time) and `AI_AGENT_WATCH_CONFIG=1` (every 5 s).
   - **A changed definition is written to its file** (atomic temp-file write) after the new set was validated in memory with the assembly's checks, then reloaded; if the reload is refused the file is rolled back. Removing a definition another one uses is refused with the list of who uses it. **Limit:** under K3s the `resources/` folder is inside the image, so a change lasts until the pod restarts; mounting `resources/` is LATER and not part of this epic (`deployment.md`).
   - Task by task, one commit per task, no push; no real run before the maintainer asks (T-12.24).

## What is not a pure move

The move itself kept behaviour (the golden file `flow_golden.json` did not change in the whole epic). What is new: the generic model answer and the one-call model service; the configuration snapshot, catalog, reloader, watcher and definitions service; the selector and the per-run snapshot; the doors and their DTOs; the runtime's own ports (clock, ids, random, resources, settings, prices, model, tools, usage) answered by `engine_link` adapters; the tool scope travelling as limits; the admin routes; tests moved into the module trees with shared fakes in `tests/support/`.

## Consequences

- Two `domain/` folders (the engine's is shared); `application.md` and `domain.md` keep the rules and point to the module documents `engine.md`, `session-runtime.md` and `client-connection.md` for the trees (generated by `scripts/describe_layers.py`).
- Two guards (`tests/architecture/application_guard/`, `domain_guard/`) still read the code through the logical trees of T-10/T-11 and `old-to-new.md`; replacing them with direct rules is open.
- Known gaps: real models and the real Dynamics service have not been run on this layout; the Dockerfile was not built.

## Note 2026-11-26: what was built

T-12.1 to T-12.22 built what is above; the documents were brought to the layout in T-12.23. `scripts/check_layout.py` reports 339 files, 0 hard imports and 0 imports to rewire; 3,811 tests pass (3 skipped) with scripted models only.

## Note 2026-11-27: the layout of the inbound adapters

By the maintainer's order, every inbound adapter has the folders of `dynamics_microservice/internal/infrastructure/inbound/rest`: a `<name>_handler.py` at the root that declares and wires what the adapter offers, `routes/` (one file per endpoint group or door), `errors/`, `helpers/` and `response/`, each present only where it holds something. Built: `client_connection/.../inbound/http` became `inbound/rest` (`RestHandler`, `routes/`, `errors/map_error.py`, `helpers/`, `response/`); the engine's `session_runtime_link` has `SessionRuntimeLinkHandler`, `routes/` and `helpers/require_type.py`; the runtime's `client_link` has `ClientLinkHandler`, `routes/` and `helpers/require_type.py`; `ConfigWatcher` became `ConfigWatchHandler` (`config_watch_handler.py`) and has no sub-folders, because a file watcher has no endpoints. Behaviour is unchanged (3,811 tests pass, golden untouched).

<!-- ===== END FILE: docs/decisions/ADR-022-three-modules.md ===== -->



<!-- ===== BEGIN FILE: docs/tasks/README.md ===== -->

# FILE: `docs/tasks/README.md`

(Section: Task board)

---

# Tasks

Hierarchical task plan, same format as `dynamics_microservice/docs/tasks`. Epics so far: **T-01 use the `dynamics_microservice` MCP tools from ai-agent** (done: T-01.9, the first real run, on 2026-10-29) and **T-03 Claude as a provider** (done on 2026-10-30; `docs/decisions/ADR-013-claude-through-sanitized-structured-outputs.md`) and **T-02 refresh the model catalog: no GitHub Models, Google free tier by default** (done on 2026-10-30; created 2026-10-27, plan in `docs/proposals/PR-004-model-catalog-gemini-free-tier.md`). **T-08 a fast tool path as a common module, profiles choose its MCP servers and steps** was planned on 2026-11-11 (`docs/decisions/ADR-019-fast-tool-path.md`, proposed; nothing built). **T-07 the follow-up of an MCP job is code, chosen per server** was planned on 2026-11-11 (`docs/decisions/ADR-018-mcp-job-follow-up-per-server.md`, accepted the same day; nothing built). Two epics were added on 2026-11-02: **T-05 structure: profiles, flows and steps as three pluggable layers** (plan in `docs/proposals/PR-005-flows-steps-profiles.md`, `docs/decisions/ADR-015-profiles-flows-steps.md`) and **T-06 redesign: the new flows, steps, prompts and profiles**, which starts after T-05 and after the maintainer's specification (T-06.1). **T-09 the domain layer as base objects** was planned on 2026-11-16 (`docs/decisions/ADR-020-domain-base-objects.md`, accepted; the code is in `old/` and the domain is written from scratch; branch `feature_full_reorganitzation`). It is written to be executed step by step: every leaf task states what to create or change, what it must not do and how to prove it is done.

The order, with the state and date of each task, is in [ORDER.md](ORDER.md). The board is in section 5. The prompts to start or resume the build in another session are in [PROMPTS.md](PROMPTS.md).

## 1. Structure and naming

- Every task is a Markdown file. A task with subtasks lives in a folder of the same name, and its own file has the same name inside that folder. Leaves are single files.
- IDs are hierarchical and stable: `T-01` -> `T-01.3`. Never reuse or renumber an ID.
- A parent describes goal, order and exit criteria; **leaves carry the implementation detail**.
- Every task file starts with a table: `Status`, `Kind`, `Parent`, `Depends on`, `Blocks`, `Size` (S, M, L), then *Goal*, *Files*, *Specification*, *Acceptance criteria*, *Verification* and, once started, *Notes*.

```text
docs/tasks/
├── README.md                                   (this file)
├── ORDER.md                                    the order, the state and the date of every task
├── T-01_dynamics-mcp/                          epic
│   ├── T-01_dynamics-mcp.md
│   └── T-01.1_decisions.md ... T-01.12_tool-call-metrics.md      leaves (T-01.10 to T-01.12 were added after Q03 and Q04)
├── T-02_model-catalog-refresh/                 epic
    ├── T-02_model-catalog-refresh.md
    └── T-02.1_decisions.md ... T-02.10_first-real-run.md         leaves
├── T-03_claude-provider/                       epic
│   ├── T-03_claude-provider.md
│   └── T-03.1_decisions.md ... T-03.7_prices-of-the-other-claude-ids.md leaves
├── T-04_llm-resilience/                        epic
│   ├── T-04_llm-resilience.md
│   └── T-04.1_decisions.md ... T-04.3_tests-and-documentation.md leaves
├── T-05_profiles-flows-steps/                  epic
│   ├── T-05_profiles-flows-steps.md
│   └── T-05.1_decisions.md ... T-05.18_documentation.md          leaves
├── T-06_redesign/                              epic
│   ├── T-06_redesign.md
│   └── T-06.1_specification.md ... T-06.8_runtime-folder-layout.md       leaves
├── T-07_mcp-job-follow-up/                     epic (planned 2026-11-11)
│   ├── T-07_mcp-job-follow-up.md
│   └── T-07.1_decisions.md ... T-07.11_recall-tools.md                  leaves
└── T-08_fast-tool-path/                        epic (planned 2026-11-11)
    ├── T-08_fast-tool-path.md
    └── T-08.1_decisions.md ... T-08.11_triage-profile.md                  leaves
├── T-09_domain-base-objects/                   epic (planned 2026-11-16)
    ├── T-09_domain-base-objects.md
    ├── domain-layout.md                        the agreed layout of domain/
    └── T-09.1_decisions.md ... T-09.13_fresh-start-preparation.md         leaves (T-09.10 cancelled)
└── T-10_application-layer/                     epic (planned 2026-11-18)
    ├── T-10_application-layer.md
    ├── application-layout.md                   the proposed tree of application/
    └── T-10.1_decisions.md ... T-10.20_domain-additions.md                 leaves
└── T-12_three-module-layout/                   epic (planned 2026-11-24)
    ├── T-12_three-module-layout.md
    ├── old-to-new.md                           the 339 files that move
    └── T-12.1_decisions.md ... T-12.24_verification.md                     leaves
```

## 2. Execution protocol

1. Pick the first task whose status is `todo` and whose `Depends on` tasks are all `done`. A `decision` task that is `awaiting-user` **stops the chain**: ask the user, record the answer in its *Resolution*, then continue.
2. Read `CLAUDE.md`, `docs/architecture/architecture.md` and the documents the task names before touching code.
3. Create or modify only the files listed under *Files* (tests included). Another file, folder or dependency means updating the task first.
4. Implement, then run the task's *Verification* and the baseline of section 3. A task is `done` only when every acceptance criterion passes.
5. Set its `Status` (and its row in section 5 and in `ORDER.md`), update the parent if its exit criteria are met, and record any new fact or deviation in *Notes*.
6. Never edit generated files by hand (the schema tree, `docs/models/*`).
7. All work of epic T-01 goes on the one branch `feature_dynamics_mcp` (no branch per task, Q04-5). Do not commit, push or open a pull request unless the user asks. Do not run anything that calls a real LLM or the real service without asking: it costs money.

Status values: `todo`, `awaiting-user`, `blocked`, `in-progress`, `done`, `cancelled` (not going to be done; the file stays, the ID is never reused).

## 3. Baseline definition of done (every code task)

- `python -m pytest tests` passes (mock-based, no keys, no network). The `windows` venv must exist; if it does not, create it with **Python 3.14** (`py -3.14 -m venv windows`, then `pip install -r requirements.txt`) and **ask once more right before installing** (Q04-7). The folder is git-ignored.
- `python scripts/split_schemas.py` reports no drift of the schema tree.
- A change to a prompt, schema, model or message format changes `tests/golden/flow_golden.json`: read the diff first, then regenerate on purpose (`UPDATE_GOLDEN=1`).
- The layering tests stay green (`test_orchestration_layout.py`, `test_phase_structure.py`); `domain/` imports nothing of the application, `application/` never imports `infrastructure/`.
- Keep the LLM adapter behind `LLMOutboundPort`; every phase file keeps its constants at the top.
- Code reads like the surrounding code: same comment density, naming and idiom.
- No secret, token or real customer data in code, tests, fixtures, prompts or documents; `.env` values are never printed. **No log line, metric or span holds a tool argument or a tool answer** (Q02-7). Hosts, tenants, environments and companies of Business Central are placeholders only.
- The documents that describe the change are true again (the table in `CLAUDE.md`).
- The Go project (`dynamics_microservice`) is **read-only** for this plan: never modify it.

## 4. Facts the tasks rely on

Verified on 2026-10-27 against both projects.

| # | Fact |
|---|---|
| F1 | `dynamics_microservice` serves MCP at `POST /mcp` (`MCP_PATH`) on the same port as its REST API: **Streamable HTTP**, stateless, plain JSON answers, no event stream; `GET` and `DELETE` answer 405; no authentication (`docs/api/mcp.md`, ADR-025 of that project). |
| F2 | Its tools: workflows `customer_orders`, `order_status`, `customer_card`; `list_workflows`, `get_guidance`, `get_job_result`, `cancel_job`; and, only with `MCP_EXPOSE_GENERIC_TOOLS=true` (default), `list_tables`, `describe_table`, `plan_query`, `run_query`. All read-only. |
| F3 | Every tool that reaches Business Central takes optional `environment` and `company`; the server defaults them (`MCP_ENVIRONMENT`, `MCP_COMPANY`). |
| F4 | A call waits up to `MCP_JOB_WAIT` (20 s) for its query; when it is not done the answer is `status: running` with a `job_id` and `next_offset`, read with `get_job_result`. |
| F5 | Answers are a few metadata lines (`returned`, `total`, `coverage`, `hint`) and a table delimited with `\|`, capped at 500 rows and 65,536 bytes. A failed call is a tool error `error (<kind>): <message>` with kind `input`, `not_found`, `retry_later`, `source_problem` or `internal`. |
| F6 | ai-agent MCP client: `SUPPORTED_TYPES = ("sse",)` in `infrastructure/outbound/mcp/config.py`; `client_manager.py` opens every session with `sse_client`; `tool_catalog.py` skips any type other than `sse`; one session per call. |
| F7 | `SERVER_TIMEOUT_SECONDS = 10` in `tool_catalog.py`, used by listing and by `tool_executor.py`, covers the whole session (connect, initialize, call). *Changed by T-01.4 (2026-10-27): the constant is now `LIST_TIMEOUT_SECONDS`, and a call uses `call_timeout_seconds()` (default 30).* |
| F8 | `mcps/*.json` are expanded with `${NAME}` by `expand_env`; a variable that is not set stays as written. `mcps/aws_microservice.json` is SSE at `http://localhost:8080/mcp/sse`; `fetch` and `filesystem` are stdio (skipped). |
| F9 | `prompts/capabilities.txt` ends with "No external service is connected"; the triage prompt's CAPABILITY CHECK treats any external service as impossible. *Changed by T-01.5 (2026-10-27): it now lists reading Business Central data through tools and ends "No other external service is connected"; the CAPABILITY CHECK only refuses a service the capabilities do not list.* |
| F10 | `task_category.domain` picks the flow; `data` (like any value other than `communication` and `movement`) goes to the special flow, whose project manager plans `mcp_tool_call` actions from the tool list. Phase 5 runs one action (one LLM call), phase 6 cleans the result. |
| F11 | Langfuse, when its keys are set, stores the user's text, the prompts and the answers of every call. For this epic that is accepted on purpose, with a trusted project, so the maintainer can see the data in the prototype (Q01-5 B, Q02-6 A). |
| F12 | A session keeps, for each earlier exchange, the user message and the reply that was sent (`AI_AGENT_HISTORY_TURNS`, default 6); triage and the project manager read them. Tool answers are not stored (Q04-1 A). |
| F13 | The MCP tool retry loop is in `application/orchestration/flows/action_executor.py` (`for attempt in range(max_attempts())`); `AI_AGENT_MAX_ATTEMPTS` (3) is shared with LLM calls and `retry` answers. *Refined by T-01.4 (2026-10-27): the loop re-asks the whole phase-5 step, not only the tool; a tool that failed for good stops it (`mcp_ports.watch_tool_failures`), and the tool call itself is retried once inside `MCPToolExecutor`.* |
| F14 | GitHub Models was **retired on 2026-07-30** (playground, model catalog, inference API and bring-your-own-key); GitHub names Azure AI Foundry and GitHub Copilot as the replacements (docs.github.com/en/github-models, read 2026-10-27). Foundry is a paid Azure service that needs an Azure resource, a model deployment and its own endpoint and key; it does not take a GitHub token. |
| F15 | The `DEFAULT_MODEL` of all 12 phase files is `GithubModels.GPT_4_1` or `GPT_4_1_MINI`. `get_selected_model` returns the first enum of the catalog that has the id (OpenAI, Google, Anthropic, Mistral, Cohere, Groq, Ollama, then GitHub), so `gpt-4.1-mini` and `gpt-4.1-nano`, priced as "openai" in `config/other_models.json`, route to GitHub. The active profile overrides the code default, so the retired default only runs when no profile is set. |
| F16 | Ten ids priced in `config/other_models.json` are not in the catalog: `claude-haiku-4-5`, `gpt-5-nano`, `gpt-5.4-mini`, `gpt-5.6-luna`, `gpt-5.6-terra`, `mistral-small-4-0-26-03`, `ministral-3-14b-25-12`, `mistral-large-3-25-12`, `deepseek-flash`, `deepseek-v4-pro`. The price loaders (`prices.py`, the three generators) read only `models`. |
| F17 | Google's pricing page (2026-10-27) gives a free tier for `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3-flash-preview` and `gemini-2.5-*` (which this project's key was refused on 2026-10-28: 404, no longer available to new users), and none for `gemini-4-argon` and `gemini-3.1-pro-preview`. Free-tier content is used to improve Google's products; its rate limits are not on that page. Paid prices: `gemini-3.1-flash-lite` 0.25 in / 1.50 out, `gemini-3.8-flash` 0.75 / 3.75 until 2026-12-31 then 1.50 / 7.50, `gemini-4-argon` 2.00 / 10.00 until 2026-11-30 then 4.00 / 20.00. |
| F18 | Anthropic's OpenAI-compatible endpoint (`https://api.anthropic.com/v1/`, what `ai_sdk`'s Anthropic provider uses) takes `response_format` of type `json_schema` only with `strict: true`: missing gives a 400 "strict: Field required", false a 400 "Input should be True". With it the model returns valid JSON for the schema. Anthropic's documentation says `response_format` is ignored: checked on 2026-10-28, it is not. Without a schema Claude wraps the JSON in code fences and invents values outside the enums. |
| F19 | Anthropic's structured outputs refuse an object without `additionalProperties: false`, number limits, `maxItems` and circular references ("action -> action"). The agent's actions schema is recursive (`subactions`), so the planner and the three action steps need it unrolled (T-03.2). The Claude 5.5 models do not support forced tool use and take no `top_p`; thinking is on by default and the endpoint hides it. |

## 5. Status board

| ID | Task | Kind | Status |
|---|---|---|---|
| [T-01](T-01_dynamics-mcp/T-01_dynamics-mcp.md) | **Use the dynamics_microservice MCP tools** (epic) | epic | done (T-01.1 to T-01.8 and T-01.10 to T-01.12 on 2026-10-28, T-01.9 on 2026-10-29; findings in T-01.9) |
| [T-01.1](T-01_dynamics-mcp/T-01.1_decisions.md) | Decisions | decision | done (2026-10-27) |
| [T-01.2](T-01_dynamics-mcp/T-01.2_streamable-http-transport.md) | Streamable HTTP transport in the MCP client | code | done (2026-10-28) |
| [T-01.3](T-01_dynamics-mcp/T-01.3_server-config-and-settings.md) | Server config and settings | code | done (2026-10-28) |
| [T-01.4](T-01_dynamics-mcp/T-01.4_mcp-timeouts.md) | Timeouts and retries that fit a slow query | code | done (2026-10-28) |
| [T-01.5](T-01_dynamics-mcp/T-01.5_capabilities-and-triage-prompts.md) | Tell the agent it has Business Central data | code | done (2026-10-28) |
| [T-01.6](T-01_dynamics-mcp/T-01.6_planner-guidance-and-jobs.md) | Planner: guidance, jobs and answers | code | done (2026-10-28) |
| [T-01.10](T-01_dynamics-mcp/T-01.10_server-availability.md) | Server availability: hide, cache, check, log | code | done (2026-10-28) |
| [T-01.11](T-01_dynamics-mcp/T-01.11_tool-call-cap.md) | Cap of MCP tool calls per message | code | done (2026-10-28) |
| [T-01.12](T-01_dynamics-mcp/T-01.12_tool-call-metrics.md) | Tool call metrics | code | done (2026-10-28) |
| [T-01.7](T-01_dynamics-mcp/T-01.7_verification.md) | Verification with scripted LLMs | test | done (2026-10-28) |
| [T-01.8](T-01_dynamics-mcp/T-01.8_documentation.md) | Documentation and ADR | docs | done (2026-10-28) |
| [T-01.9](T-01_dynamics-mcp/T-01.9_first-real-run.md) | First real run | manual | done (2026-10-29: the tool path works; the open findings are in its Notes) |
| [T-02](T-02_model-catalog-refresh/T-02_model-catalog-refresh.md) | **Model catalog refresh: no GitHub Models, Google free tier by default** (epic) | epic | done (all subtasks done on 2026-10-28, closed by the maintainer on 2026-10-30; plan in [PR-004](../proposals/PR-004-model-catalog-gemini-free-tier.md)) |
| [T-02.1](T-02_model-catalog-refresh/T-02.1_decisions.md) | Decisions | decision | done (2026-10-27) |
| [T-02.2](T-02_model-catalog-refresh/T-02.2_profile-google-free.md) | Profile `google_free` | code | done (2026-10-28) |
| [T-02.3](T-02_model-catalog-refresh/T-02.3_confirm-ids.md) | Confirm the ids with the real key | manual | done (2026-10-28: free-tier Google ids and the six Anthropic ids; the paid-only Google ids dropped) |
| [T-02.4](T-02_model-catalog-refresh/T-02.4_catalog.md) | Catalog | code | done (2026-10-28) |
| [T-02.5](T-02_model-catalog-refresh/T-02.5_defaults-and-routing.md) | Defaults and routing | code | done (2026-10-28) |
| [T-02.6](T-02_model-catalog-refresh/T-02.6_prices-ratings-tokens.md) | Prices, ratings and token files | code | done (2026-10-28) |
| [T-02.7](T-02_model-catalog-refresh/T-02.7_tests-and-golden.md) | Tests and golden file | test | done (2026-10-28) |
| [T-02.8](T-02_model-catalog-refresh/T-02.8_generated-documents.md) | Generated documents | docs | done (2026-10-28) |
| [T-02.9](T-02_model-catalog-refresh/T-02.9_documentation.md) | Documentation and ADR | docs | done (2026-10-28) |
| [T-02.10](T-02_model-catalog-refresh/T-02.10_first-real-run.md) | First real run (on Claude since 2026-10-28) | manual | done (2026-10-28: the three messages on `claude_haiku` and `claude_mixed`, T-03.6) |
| [T-03](T-03_claude-provider/T-03_claude-provider.md) | **Claude as a provider** (epic) | epic | done (all subtasks done, closed by the maintainer on 2026-10-30; see [ADR-013](../decisions/ADR-013-claude-through-sanitized-structured-outputs.md)) |
| [T-03.1](T-03_claude-provider/T-03.1_decisions.md) | Decisions | decision | done (2026-10-28) |
| [T-03.2](T-03_claude-provider/T-03.2_sanitizer-and-wiring.md) | The schema sanitizer and its wiring | code | done (2026-10-28) |
| [T-03.3](T-03_claude-provider/T-03.3_tests.md) | Tests of the sanitizer and the wiring | test | done (2026-10-28) |
| [T-03.4](T-03_claude-provider/T-03.4_profile-and-price-notes.md) | The profile, the Claude notes in the price file and the generated tables | code | done (2026-10-28) |
| [T-03.5](T-03_claude-provider/T-03.5_documentation.md) | Documentation and ADR-013 | docs | done (2026-10-28) |
| [T-03.6](T-03_claude-provider/T-03.6_first-real-run-on-claude.md) | First real run on Claude | manual | done (2026-10-30) |
| [T-03.7](T-03_claude-provider/T-03.7_prices-of-the-other-claude-ids.md) | Prices of the other Claude ids | code | done (2026-10-29) |
| [T-04](T-04_llm-resilience/T-04_llm-resilience.md) | **A model out of capacity does not stop the message** (epic) | epic | done (2026-10-29; not provoked with a real 503) |
| [T-04.1](T-04_llm-resilience/T-04.1_decisions.md) | Decisions | decision | done (2026-10-29) |
| [T-04.2](T-04_llm-resilience/T-04.2_wait-and-fallback.md) | Wait, fallback models and the runner | code | done (2026-10-29) |
| [T-04.3](T-04_llm-resilience/T-04.3_tests-and-documentation.md) | Tests and documentation | test | done (2026-10-29) |
| [T-05](T-05_profiles-flows-steps/T-05_profiles-flows-steps.md) | **Structure: profiles, flows and steps as three pluggable layers** (epic) | epic | done (2026-11-04; T-05.1 to T-05.18 done on 2026-11-02, 2026-11-03 and 2026-11-04; plan in [PR-005](../proposals/PR-005-flows-steps-profiles.md)) |
| [T-05.1](T-05_profiles-flows-steps/T-05.1_decisions.md) | Decisions | decision | done (2026-11-02) |
| [T-05.2](T-05_profiles-flows-steps/T-05.2_step-registry.md) | Step registry | code | done (2026-11-02) |
| [T-05.3](T-05_profiles-flows-steps/T-05.3_folder-layout.md) | Folder layout | code | done (2026-11-02) |
| [T-05.4](T-05_profiles-flows-steps/T-05.4_config-source.md) | Config source port and file loader | code | done (2026-11-02) |
| [T-05.5](T-05_profiles-flows-steps/T-05.5_model-sets-and-resolution.md) | Model sets, profile files and model resolution | code | done (2026-11-02) |
| [T-05.6](T-05_profiles-flows-steps/T-05.6_assemble.md) | assemble() and its checks | code | done (2026-11-02) |
| [T-05.7](T-05_profiles-flows-steps/T-05.7_profiles-of-todays-flows.md) | The profiles of today's flows | code | done (2026-11-03) |
| [T-05.8](T-05_profiles-flows-steps/T-05.8_session-responses.md) | Session list of Response | code | done (2026-11-03) |
| [T-05.9](T-05_profiles-flows-steps/T-05.9_api.md) | API: profile, token, inputs, return, pause_id | code | done (2026-11-03) |
| [T-05.10](T-05_profiles-flows-steps/T-05.10_tests-and-golden.md) | Tests and golden of the profiles | test | done (2026-11-03) |
| [T-05.11](T-05_profiles-flows-steps/T-05.11_first-real-run.md) | First real run: the `special` profile | manual | done (2026-11-03) |
| [T-05.12](T-05_profiles-flows-steps/T-05.12_flows-as-json.md) | Flows as JSON | code | done (2026-11-03) |
| [T-05.13](T-05_profiles-flows-steps/T-05.13_tool-scoping.md) | Tool scoping | code | done (2026-11-03) |
| [T-05.14](T-05_profiles-flows-steps/T-05.14_prompts-per-profile.md) | Prompts per profile | code | done (2026-11-03) |
| [T-05.15](T-05_profiles-flows-steps/T-05.15_metrics-and-hash.md) | Metrics, profile hash and reserved data fields | code | done (2026-11-03) |
| [T-05.16](T-05_profiles-flows-steps/T-05.16_steps-as-json.md) | Steps as JSON declarations | code | done (2026-11-04) |
| [T-05.17](T-05_profiles-flows-steps/T-05.17_commands-and-tables.md) | Commands and generated tables | code | done (2026-11-04) |
| [T-05.18](T-05_profiles-flows-steps/T-05.18_documentation.md) | Documentation and ADR-015 | docs | done (2026-11-04) |
| [T-06](T-06_redesign/T-06_redesign.md) | **Redesign: the new flows, steps, prompts and profiles** (epic) | epic | awaiting-user (the maintainer reads the prompts and ticks the points) |
| [T-06.1](T-06_redesign/T-06.1_specification.md) | Specification of the new flows | decision | done (2026-11-04) |
| [T-06.2](T-06_redesign/T-06.2_message-set.md) | The fixed set of messages | test | done (2026-11-04) |
| [T-06.3](T-06_redesign/T-06.3_new-steps.md) | New steps | code | done, no change |
| [T-06.4](T-06_redesign/T-06.4_refine-prompts.md) | Refine the prompts, one step at a time | code | in-progress (6 changes done 2026-11-09; waits for the maintainer to read them) |
| [T-06.5](T-06_redesign/T-06.5_new-flows-and-profiles.md) | The new flows and profiles | code | done, no change |
| [T-06.6](T-06_redesign/T-06.6_real-run-and-comparison.md) | Real run and comparison | manual | awaiting-user (runs done 2026-11-09; the maintainer ticks the points) |
| [T-06.7](T-06_redesign/T-06.7_documentation.md) | Documentation | docs | done (2026-11-09) |
| [T-06.8](T-06_redesign/T-06.8_runtime-folder-layout.md) | Runtime folder layout | code | done (2026-11-09) |
| [T-07](T-07_mcp-job-follow-up/T-07_mcp-job-follow-up.md) | **The follow-up of an MCP job is code, chosen per server** (epic) | epic | awaiting-user (every task done on 2026-11-11; the maintainer decides to close it: no real job was seen, T-07.9; [ADR-018](../decisions/ADR-018-mcp-job-follow-up-per-server.md)) |
| [T-07.1](T-07_mcp-job-follow-up/T-07.1_decisions.md) | Decisions | decision | done (2026-11-11) |
| [T-07.2](T-07_mcp-job-follow-up/T-07.2_dynamics-contract.md) | Ask the Dynamics service for its contract | manual | done (2026-11-11) |
| [T-07.3](T-07_mcp-job-follow-up/T-07.3_protocol-interface.md) | The protocol interface, `none` and the `job_protocol` field | code | done (2026-11-11) |
| [T-07.4](T-07_mcp-job-follow-up/T-07.4_follow-up-engine.md) | The follow-up engine | code | done (2026-11-11) |
| [T-07.5](T-07_mcp-job-follow-up/T-07.5_dynamics-protocols.md) | The protocols `dynamics_pending` and `dynamics_v1` | code | done (2026-11-11) |
| [T-07.6](T-07_mcp-job-follow-up/T-07.6_operator-prompt.md) | The operator prompt without job rules | code | done (2026-11-11) |
| [T-07.7](T-07_mcp-job-follow-up/T-07.7_tests.md) | Tests with a fake server per protocol | test | done (2026-11-11) |
| [T-07.10](T-07_mcp-job-follow-up/T-07.10_shipment-tools.md) | Offer the shipment tools | code | done (2026-11-11) |
| [T-07.11](T-07_mcp-job-follow-up/T-07.11_recall-tools.md) | Tools that are called again, not read as a job | code | done (2026-11-11) |
| [T-07.8](T-07_mcp-job-follow-up/T-07.8_documentation.md) | Documentation | docs | done (2026-11-11) |
| [T-07.9](T-07_mcp-job-follow-up/T-07.9_first-real-run.md) | First real run | manual | done (2026-11-11) with a gap: no job occurred |
| [T-08](T-08_fast-tool-path/T-08_fast-tool-path.md) | **A fast tool path as a common module; profiles choose its MCP servers and steps** (epic) | epic | in-progress (planned 2026-11-11; T-08.1 done the same day, [ADR-019](../decisions/ADR-019-fast-tool-path.md) accepted; nothing built) |
| [T-08.1](T-08_fast-tool-path/T-08.1_decisions.md) | Decisions | decision | done (2026-11-11) |
| [T-08.2](T-08_fast-tool-path/T-08.2_duration-ms.md) | `duration_ms` in the LLM call record | code | done (2026-11-11) |
| [T-08.3](T-08_fast-tool-path/T-08.3_direct-tool-call.md) | The direct tool call and the executor | code | done (2026-11-11), 39 s to 23 s measured |
| [T-08.4](T-08_fast-tool-path/T-08.4_read-only-tools.md) | Read-only tools | code | done (2026-11-11) |
| [T-08.5](T-08_fast-tool-path/T-08.5_fast-flow-and-profile.md) | The fast flow, its steps and the profile | code | done |
| [T-08.6](T-08_fast-tool-path/T-08.6_tests-and-golden.md) | Tests and the golden file | test | done |
| [T-08.7](T-08_fast-tool-path/T-08.7_tuning-on-real-models.md) | Tuning on the real models | manual | done |
| [T-08.8](T-08_fast-tool-path/T-08.8_documentation.md) | Documentation | docs | done |
| [T-08.9](T-08_fast-tool-path/T-08.9_first-real-run.md) | First real run of the profile | manual | done |
| [T-08.10](T-08_fast-tool-path/T-08.10_profile-own-steps.md) | A profile's own steps run | code | done (2026-11-11) |
| [T-08.11](T-08_fast-tool-path/T-08.11_triage-profile.md) | The profile with the triage (`dynamics_fast_triage`) | code | done |
| [T-09](T-09_domain-base-objects/T-09_domain-base-objects.md) | **The domain layer as base objects, written from scratch (epic)** | epic | done (2026-11-17; every task but the cancelled T-09.10 done, [ADR-020](../decisions/ADR-020-domain-base-objects.md) accepted: 218 modules and 1972 tests under `domain/` and `tests/domain/`; the pull request and the `application/` redesign are next) |
| [T-09.1](T-09_domain-base-objects/T-09.1_decisions.md) | Decisions | decision | done (2026-11-16) |
| [T-09.13](T-09_domain-base-objects/T-09.13_fresh-start-preparation.md) | Fresh-start preparation | code | done (2026-11-16) |
| [T-09.2](T-09_domain-base-objects/T-09.2_layer-and-shape-test.md) | The guard tests (layers, shape, schema, purity) | test | done (2026-11-16) |
| [T-09.3](T-09_domain-base-objects/T-09.3_foundation-layers.md) | `_shared`, `user`, `llm/_shared`, `prompt`, `movement` | code | done (2026-11-17) |
| [T-09.4](T-09_domain-base-objects/T-09.4_llm-request-response.md) | `llm/request` and `llm/response` | code | done (2026-11-17) |
| [T-09.5](T-09_domain-base-objects/T-09.5_model-set-and-mcp.md) | `model_set` and `mcp` | code | done (2026-11-17) |
| [T-09.6](T-09_domain-base-objects/T-09.6_step-and-flow.md) | `step` and `flow` | code | done (2026-11-17) |
| [T-09.7](T-09_domain-base-objects/T-09.7_profile-and-agent.md) | `profile` and `agent_configuration` | code | done (2026-11-17) |
| [T-09.8](T-09_domain-base-objects/T-09.8_session.md) | `session` | code | done (2026-11-17) |
| [T-09.9](T-09_domain-base-objects/T-09.9_operations.md) | `operations` | code | done (2026-11-17) |
| [T-09.11](T-09_domain-base-objects/T-09.11_documentation.md) | Documentation and ADR | docs | done (2026-11-17) |
| [T-09.12](T-09_domain-base-objects/T-09.12_verification.md) | Verification | test | done (2026-11-17) |
| [T-09.10](T-09_domain-base-objects/T-09.10_remove-shims.md) | Remove the shims | code | cancelled (2026-11-16) |
| [T-10](T-10_application-layer/T-10_application-layer.md) | **The application layer, infrastructure and composition root, written from scratch (epic)** | epic | planned (2026-11-18; T-10.1 done, 20 task files written, [ADR-021](../decisions/ADR-021-application-layer.md) accepted; nothing built; no real run until the maintainer asks) |
| [T-10.1](T-10_application-layer/T-10.1_decisions.md) | Decisions | decision | done (2026-11-18) |
| [T-10.20](T-10_application-layer/T-10.20_domain-additions.md) | Domain additions (requests R1 to R6) | code | done (2026-11-18) |
| [T-10.2](T-10_application-layer/T-10.2_guard-tests.md) | The guard tests and the empty skeleton | test | done (2026-11-18) |
| [T-10.3](T-10_application-layer/T-10.3_dtos-ports-settings.md) | L0 to L2: `dtos`, `ports`, `settings`, `messages`, `mappers` | code | done (2026-11-18) |
| [T-10.4](T-10_application-layer/T-10.4_tools-and-metrics.md) | L3: `tools` and `metrics` | code | done (2026-11-18) |
| [T-10.5](T-10_application-layer/T-10.5_llm-call.md) | L4: `llm_call` | code | done (2026-11-18) |
| [T-10.6](T-10_application-layer/T-10.6_llm-steps.md) | L5 part 1: `steps` that call a model | code | done (2026-11-18) |
| [T-10.7](T-10_application-layer/T-10.7_code-steps.md) | L5 part 2: `steps/code` | code | done (2026-11-18) |
| [T-10.8](T-10_application-layer/T-10.8_flow-run.md) | L6: `flow_run` | code | done (2026-11-18) |
| [T-10.9](T-10_application-layer/T-10.9_assembly.md) | L6: `assembly` | code | done (2026-11-18) |
| [T-10.10](T-10_application-layer/T-10.10_profile-run.md) | L7: `profile_run` | code | done (2026-11-18) |
| [T-10.11](T-10_application-layer/T-10.11_service.md) | L8: `service` and `inspection` | code | done (2026-11-18) |
| [T-10.12](T-10_application-layer/T-10.12_infra-outbound-core.md) | `infrastructure/outbound`: config, clock, ids, random, LLM, usage | code | done (2026-11-18) |
| [T-10.13](T-10_application-layer/T-10.13_infra-mcp.md) | `infrastructure/outbound/mcp` | code | done (2026-11-18) |
| [T-10.14](T-10_application-layer/T-10.14_infra-inbound-and-composition.md) | `infrastructure/inbound` and `composition_root` | code | done (2026-11-18) |
| [T-10.15](T-10_application-layer/T-10.15_scripts.md) | Scripts | code | done (2026-11-18) |
| [T-10.16](T-10_application-layer/T-10.16_golden-and-behaviour.md) | The golden file and the behaviour check | test | done (2026-11-19) |
| [T-10.17](T-10_application-layer/T-10.17_documentation.md) | Documentation | docs | done (2026-11-19) |
| [T-10.18](T-10_application-layer/T-10.18_first-real-run.md) | The first real run | test | done (2026-11-20) |
| [T-10.19](T-10_application-layer/T-10.19_verification.md) | Verification and the end of `old/` | test | checks done (2026-11-20); old/ waits for the maintainer |
| [T-11.1](T-11_application-regroup/T-11.1_engine-and-gateways.md) | `application/` regrouped in `engine/`, `gateways/` and `service/` | code | done (2026-11-23) |
| [T-11.2](T-11_application-regroup/T-11.2_pure-objects-to-domain.md) | What is pure in `application/` goes to `domain/` | code | done (2026-11-23) |
| [T-11.3](T-11_application-regroup/T-11.3_fewer-objects.md) | Fewer objects in `application/` (low-risk merges) | code | done (2026-11-23) |
| [T-11.4](T-11_application-regroup/T-11.4_readable-code.md) | Readable explicit code enforced on `application/` and `domain/` | code | done (2026-11-23) |
| [T-11.5](T-11_application-regroup/T-11.5_class-usage-comments.md) | Where each class is used, written above it | code | done (2026-11-23) |
| [T-11.6](T-11_application-regroup/T-11.6_no-service-folder.md) | No `service/` folder: each file in the folder that fits | code | done (2026-11-23) |
| [T-11.7](T-11_application-regroup/T-11.7_functions-not-objects.md) | An object only where something is stored: functions in `application/` | code | done (2026-11-23) |
| [T-11.8](T-11_application-regroup/T-11.8_helpers-folders.md) | The modules of functions are in `helpers/` folders | code | done (2026-11-23) |
| [T-11.9](T-11_application-regroup/T-11.9_helper-function-comments.md) | The usage comment above each helper function | code | done (2026-11-24) |
| [T-12](T-12_three-module-layout/T-12_three-module-layout.md) | **Three modules: engine, session_runtime and client_connection** (epic) | epic | in-progress (planned 2026-11-24; T-12.1 done, Q14 answered; plan in [PR-006](../proposals/PR-006_engine-and-session-runtime-tree.md)) |
| [T-12.1](T-12_three-module-layout/T-12.1_decisions.md) | Decisions | decision | done (2026-11-24, Q14) |
| [T-12.2](T-12_three-module-layout/T-12.2_guard-tests.md) | The guard tests of the plan | test | done (2026-11-24) |
| [T-12.3](T-12_three-module-layout/T-12.3_layout-tools.md) | The tools: `check_layout.py` and `move_layout.py` | code | done (2026-11-24) |
| [T-12.4](T-12_three-module-layout/T-12.4_engine-domain.md) | Move: `engine/domain` | code | done (2026-11-24, not committed) |
| [T-12.5](T-12_three-module-layout/T-12.5_runtime-domain.md) | Move: `session_runtime/domain` | code | done (2026-11-24) |
| [T-12.6](T-12_three-module-layout/T-12.6_engine-application.md) | Move: `engine/application` | code | done (2026-11-24) |
| [T-12.7](T-12_three-module-layout/T-12.7_runtime-application.md) | Move: `session_runtime/application` | code | done (2026-11-24) |
| [T-12.8](T-12_three-module-layout/T-12.8_infrastructure-moves.md) | Move: the adapters | code | done (2026-11-24) |
| [T-12.9](T-12_three-module-layout/T-12.9_resources-to-root.md) | `resources/` at the root | code | done (2026-11-24; Dockerfile not built) |
| [T-12.10](T-12_three-module-layout/T-12.10_composition-root.md) | `composition_root` in the layout of the Go project | code | done (2026-11-25; Dockerfile not built) |
| [T-12.11](T-12_three-module-layout/T-12.11_decouple-names-and-pauses.md) | `KnownNames` and the pause conditions | code | done (2026-11-25) |
| [T-12.12](T-12_three-module-layout/T-12.12_generic-response.md) | `GenericResponse` and the default response | code | done (2026-11-25) |
| [T-12.13](T-12_three-module-layout/T-12.13_engine-catalog-and-reload.md) | Engine: the catalog and the reload | code | done (2026-11-25) |
| [T-12.14](T-12_three-module-layout/T-12.14_engine-inbound-doors.md) | Engine: the inbound doors | code | done (2026-11-25) |
| [T-12.15](T-12_three-module-layout/T-12.15_runtime-outbound-platform.md) | Runtime: the platform ports | code | done (2026-11-25) |
| [T-12.16](T-12_three-module-layout/T-12.16_runtime-outbound-model.md) | Runtime: the model port | code | done (2026-11-25) |
| [T-12.17](T-12_three-module-layout/T-12.17_runtime-outbound-tools-and-usage.md) | Runtime: the tools and usage ports | code | done (2026-11-25) |
| [T-12.18](T-12_three-module-layout/T-12.18_selector-and-snapshot.md) | The selector reads the current snapshot | code | done (2026-11-25) |
| [T-12.19](T-12_three-module-layout/T-12.19_client-link.md) | The link client to runtime | code | done (2026-11-25) |
| [T-12.20](T-12_three-module-layout/T-12.20_definitions-and-admin.md) | Definitions that change while running, and the admin door | code | done (2026-11-25) |
| [T-12.21](T-12_three-module-layout/T-12.21_tests-and-golden.md) | Tests tree and golden file | test | done (2026-11-25) |
| [T-12.22](T-12_three-module-layout/T-12.22_scripts-and-usage-comments.md) | Scripts and the usage comments | code | done (2026-11-26) |
| [T-12.23](T-12_three-module-layout/T-12.23_documentation.md) | Documentation and ADR | docs | done (2026-11-26) |
| [T-12.24](T-12_three-module-layout/T-12.24_verification.md) | Verification | test | todo |

<!-- ===== END FILE: docs/tasks/README.md ===== -->
