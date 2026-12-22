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
packs/                 the data the agent reads (ADR-025): one self-contained folder per pack (default, dynamics, robot) with profiles/ flows/ step_defs/ model_sets/ mcps/ (one JSON file each), prompts/, schema/, config/state_fields.json and pack.json; a pack can also be an installed package (entry point `ai_agent.packs`, read-only)
resources/             only config/: the global prices, budget and measured runs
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

A profile, flow, step, model set, MCP server, prompt, the catalog of the fields of the state or a price list is a FILE of its pack (`packs/<pack>/`; a price list is in `resources/config/`) and can be added, replaced or removed while the service runs. `DefinitionsService` (`engine/application/catalog/`, behind the engine's `DefinitionsPort`) works in this order: the new content is put over the real source in memory (`OverlayConfigSource`) and ASSEMBLED with the same checks as the start (`CandidateAssembly`); it is accepted only if it brings no problem the current configuration does not have, the definition itself has none and `default` can still run; only then does `ConfigSourcePort.write_definition` write the file (`DefinitionFiles`: a temporary file moved into place) and `ConfigurationReloader` load the files again, which gives the next snapshot (a reload that is refused puts the file back). So what something still needs cannot be removed, and a change that does not validate writes nothing. The price list is not in the assembly: it is checked as a price list and the runtime reads it again on every message (`PricesPort`).

The door goes through the three modules like the others: the engine's `DefinitionsAdapter`, the runtime's `DefinitionsPort` (`DefinitionsLinkAdapter`) and `ConfigurationAdminService` (which gives the error codes), the runtime's `ConfigurationAdminLinkAdapter`, the client's `ConfigurationAdminPort` and `AdminRoutes`, which exist only when `AI_AGENT_ADMIN_TOKEN` is set (`docs/api/api.md`). A changed definition lives in its file: lost on a pod restart until `packs/` is a volume (`docs/deployment/deployment.md`).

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
| conversation, special, fast | `user_goal.agent_response` after the last step (never `user_goal.expected_outcome`, which stays the outcome the triage wrote; [ADR-024](../decisions/ADR-024-agent-response.md)) | none |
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
| 1 | `triage_specialist` | `step_defs/triage_specialist.json` | identification, special, dynamics_fast_triage | Classifies: `intent`, `user_goal` (`summary` and `expected_outcome`, the outcome the user wants; `agent_response`, the reply, stays empty), `task_category` (its `domain` picks the profile) and `next_step` (asks the user when a detail is missing) |
| 2 | `project_manager` | `step_defs/project_manager.json` | special | Splits the goal into a tree of `actions` (with subactions) and sets `next_step`. Sees the MCP servers and the history |
| 3 | `safety_quality_gatekeeper` | `step_defs/safety_quality_gatekeeper.json` | special | Fills `safety_and_validation`; may require a confirmation |
| 4 | `cognitive_worker` | `step_defs/cognitive_worker.json` | special | Runs one non-MCP action given the outputs it depends on |
| 5 | `mcp_operator` | `step_defs/mcp_operator.json` | special | Runs one `mcp_tool_call` action with the tools of the MCP servers (blocked if a confirmation is pending). **Only for an action that depends on another** or whose `mcp_context` is incomplete, or when the tools port cannot call a tool: an independent action with a complete plan is called by code (`session_runtime/application/runtime/tools/direct_tool_call.py`); a job in its answer is read to its result before the answer reaches it, by the MCP adapter, within the 60 s the tool calls of a message share |
| 6 | `data_engineer` | `step_defs/data_engineer.json` | special | Cleans the result of an MCP action **that does not start with the `key: value` lines of the tool contract**; a contract answer is already clean and goes on as it is |
| 7 | `draft_writer` | `step_defs/draft_writer.json` | conversation, special | Writes the first user-facing answer into `user_goal.agent_response` (it returns `summary` and `expected_outcome` as it got them); reads the user's own words (`user_message`) so it answers in their language, short and speakable |
| 8 | `editor_in_chief` | `step_defs/editor_in_chief.json` | conversation, special | Polishes it; the reply is `user_goal.agent_response`. It reads `user_message` only so the reply stays in the user's language |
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
| `inbound/rest/` | `rest_handler.py` (`RestHandler`); `routes/`: `HealthRoutes` (`/health`, `/available`), `SessionRoutes` (`/session/start`, `/session/message`, `/session/end`), `AdminRoutes` (`/admin/...`, only with `AI_AGENT_INTERNAL_ADMIN=1` and `AI_AGENT_ADMIN_TOKEN`); `errors/map_error.py`; `helpers/`: `HttpAddress` (`HTTP_ADDR`), the bearer-token check, `openapi_responses`; `response/`: `Envelope` (the `contracts.api` envelope) and the session answers. `MessageAnswer` (the `data` of `/message`) and `with_correlation_id` (read from `shared_logging`, put in the request) are mappers in `client_connection/application/mappers/` |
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

## 11b. The developer page `web_ui/`

Not part of the service's layers. `web_ui/` is a separate Next.js project (a pure API client with its own hexagonal layout and guards, described in [`web_ui/docs/architecture`](../../web_ui/docs/architecture/README.md)). What the service gives it is optional and off by default: the public routes, `/admin/*`, `/docs`, `/internal/dashboard/*` and `/internal/traces/*` (the last three groups and the first only with their own `AI_AGENT_INTERNAL_*` switch and the admin token), and, with the trace switch on, a recorder of the events of every message (`TracePort`, `session_runtime/application/runtime/trace/`, a bounded in-memory store). With every switch unset the service behaves as before: the answer and the golden file do not change.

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
