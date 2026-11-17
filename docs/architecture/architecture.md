# Architecture

How ai-agent works, from the HTTP request to the LLM call and back. Written from the code on 2026-10-06 (after the
four-flow redesign). When this file and the code disagree, the code is right: fix this file.

Related: [`schemas-and-prompts.md`](../rules/schemas-and-prompts.md) (the JSON Schemas and prompts the phases use),
[`environment-variables.md`](../configuration/environment-variables.md) (every setting), [`debugging-the-flow.md`](../operations/debugging-the-flow.md).

## 1. The big picture

ai-agent is the "mind" of OBLIVION. It receives what the user said (text), decides, and returns a structured answer:
what to say, which arm movements to run, and whether it is waiting for the user. **It never controls hardware** and
never calls another service except the LLM providers and MCP tool servers. Brain acts on its answer.

```text
POST /session/message
   -> SessionFastAPI            infrastructure/inbound/http/fastapi.py   (HTTP <-> DTOs, runs the flow in a worker thread)
   -> SessionService            application/service/session_service.py  (sessions, history, the run waiting for the user)
   -> MessageFlowService        application/service/message_flow_service.py   (one per message; owns the metrics)
   -> ProfileRunner.run()       application/runtime/profile/runner.py   (ONE profile: its flow, its models, its MCP servers)
        the profile of the request (`default` when it names none) names one flow (a flow file) or lists its own `steps`
        (T-08.10: an anonymous flow, built when the agent is assembled and named like the profile):
           identification -> triage                                                      chat -> draft writer, editor
           special, dynamics, default -> triage, project manager, safety gate, action executor, draft writer, editor
           movement -> motion planner, motion validator                                  gesture -> emotion reader, gesture builder
   -> FlowResult(reply, movements, paused, flow, state, gesture)

   -> MessageReceivedResponseDTO -> contracts AIAgentMessageResponse (response, directives, awaiting_user_input, flow)
```

Every flow is run by the same runtime (`Pipeline`). A flow is only data: a name, its steps, and how to build its result.
The runtime knows no particular flow, and the flows never call each other. **The service does not move a message from one flow to the next
any more** (T-05.7, PR-005 section 2): the client does, by asking one profile after another (section 4.1).

## 2. The folders

```text
composition_root/main.py          builds the app (run this one)
application/
  dtos/inbound/                   the request and answer objects the HTTP layer and the services exchange
  dtos/outbound/                  the domain's own classes an outbound adapter exchanges with the application (llm, tools, usage, config), under a path an adapter may import
  mappers/inbound/, mappers/outbound/   the conversions at the two edges (message request and answer; the LLM's JSON into a `Response`)
  ports/inbound/                  what the HTTP layer calls and the services implement
  ports/outbound/                 LLMOutboundPort, McpToolsPort, UsageReporterPort (LLM calls and, optionally, MCP tool calls), ConfigSourcePort (profiles, flows, step declarations, model sets and prompts, read once at start; T-05.4)
  service/                        session_service, message_flow_service, user_session (the session keeps one `HistoryEntry` per request: `runtime/state/history.py`)
  runtime/step/system_prompt.py   builds the system message of a phase
  runtime/ assembly/ support/     the agent (section 3 to 8): runtime/ runs a message (profile, flow, step, state), assembly/ builds the agent at start, support/ is the shared base
profiles/ flows/ step_defs/ model_sets/   data folders of PR-005, empty until their tasks (T-05.4 onward)
domain/                           pure data (section 9)
infrastructure/                   adapters: inbound HTTP, outbound LLM, MCP, usage (section 10)
prompts/  schema/  config/  mcps/ data files the code reads (see rules/schemas-and-prompts.md and configuration/environment-variables.md)
scripts/split_schemas.py          builds the schema tree from schema/response/*/full.schema.json
tests/                            pytest (all mock-based) and tests/manual (real LLM / MCP, costs money)
docs/                             this documentation
```

Every folder of `application/` and `infrastructure/` (and each sub-folder) has a `README.md` that says what the folder holds, what each file does and how it fits in a message's path (2026-11-10). Keep them true when a file moves.

Dependencies point inward: `domain` imports nothing of the application; `application` never imports `infrastructure`;
`composition_root` is the only place that knows every layer.

## 3. `application/runtime/`, `application/assembly/`, `application/support/` and the `flows/` files

The runtime is the path of a message, top to bottom: a **profile** runs one **flow**, a flow runs its **steps**, a step reads and writes the **state**. Each level is a folder
(until 2026-11-09 they were `application/engine/` and `application/steps/`, which mixed the levels; ADR-016). The dependencies go one way and `tests/test_orchestration_layout.py` keeps it so:

```text
runtime/profile/   level 1: one profile = one run   runner.py (ProfileRunner), access.py (the token, SHA-256), inputs.py (the inputs a profile asks for)
runtime/flow/      level 2: the steps of one flow   flow.py (Flow), pipeline.py (Pipeline: runs, retries, pauses, resumes), conditions.py and hooks.py (the names a flow file may use)
  pause/             asking the user, reading the answer   clarification.py (phase 99), answer_check.py (phase 9)
runtime/step/      level 3: one step                spec.py (PhaseSpec), runner.py (PhaseRunner: the only place an LLM payload is built), declared.py (a step_defs file -> a PhaseSpec),
                                                     build.py, functions.py, registry.py, catalog.py, metrics.py (SessionMetrics), model_selection.py (ModelResolver), system_prompt.py
  library/           the steps that are Python code   common/ (answer checker, clarification), special/ (action executor), movement/ (motion validator), expression/ (gesture builder)
runtime/profile/assembled.py  Agent and AssembledProfile: what assembly/ builds and the runtime reads (plain data)
runtime/state/     WHAT travels through a run       FlowState, MotionFlowState, ExpressionFlowState, PausedRun, FlowResult, history
assembly/          start-up only                    assemble.py (the checks), config_snapshot.py (the configuration read once through `ConfigSourcePort`), flow_file.py (a flow file -> a Flow),
support/           shared helpers                   clock.py, expression_settings.py, environment.py (the files and settings the application is given); llm/ (schemas, prompt_overrides, failure); tools/ (action_tree, mcp_servers, scoped_tools, direct_call)
flows/ (root)      WHAT each flow is                one JSON file per flow: its steps in order, its pause and retry rules, its hooks and the step its result comes from
```

`profile -> flow -> step -> state -> support`: a level uses only the ones below it. The runtime never imports `assembly/`; `flow` and `step` never import a
profile; `step/library` never imports the runner or a flow; the runtime never names the steps of one flow (the flow files name them and the registry finds them);
`support` uses nothing of the runtime. `assembly/` uses the runtime and the runtime never imports it: it runs at start, not for a message.

**Clean architecture** (2026-11-12, `tests/test_clean_architecture.py`; `infrastructure/` imports no `domain/` at all: it uses `dtos/`, `ports/` and `mappers/outbound` of `application/`): `composition_root -> infrastructure -> application -> domain`, and inside `application/` `service -> assembly -> runtime -> support -> ports, dtos -> domain`, with no cycle. `domain/` imports only the standard library; `application/ports/` holds only abstract classes; `infrastructure/` reaches the application only through `ports/` and `dtos/`; the application opens no file and reads no environment variable (it is given `ResourcePort` and `SettingsPort` by `composition_root/environment.py`, `application/support/environment.py`). Known leftover: `shared_logging` (a logging library) is imported in seven files of `application/`; the step registry lists its own package to import the step files.

## 3.1 Assembling the agent (T-05.6)

`assembly/assemble.py` builds the whole agent from the configuration snapshot (`assembly/config_snapshot.py`: profiles, flows, step declarations, model sets and the
catalog of fields `config/state_fields.json`, read once at start) and refuses what cannot work. Every problem names its file and its key. At start a profile with a
problem is **disabled** and logged at ERROR (`Configuration problem`, `Profile disabled`) and the others serve; `scripts/check_agent.py` and the tests stop on the first
problem (`Agent.raise_on_errors`). It checks: unknown names and keys; `flow` xor `steps` in a profile; that every step reads only what an input, an `initial_state` or an earlier step
provides (the fields are those of the catalog, which a test keeps equal to the state classes); that a flow has a `result_from` and that its result writes `user_goal` (unless it is plain
code); the models of every list (a custom answer schema must pass the rules of Claude); the token (`token_sha256`, 64 hex characters; the message never repeats it); and the tool
names (`server`, `server.tool` or a bare name that only one server has). **Until flows and steps are files (T-05.12, T-05.16)** a profile may name a Python flow and a step with no
declaration: the checks that need `reads` and `writes` skip them. Nothing serves a profile yet (T-05.9): the service still has one agent.

## 3.2 What a session remembers (T-05.8)

A session keeps a list of `HistoryEntry` (`runtime/state/history.py`), one per request: `message` (the user's words), `reply` (what was answered) and `response` (the
structured `Response` of the run, `FlowState.as_response()`: the fields of the state at the end of the run, the other side of `load_from`). `UserSession.history` derives
the messages the steps read from them (a user message, then its reply when there is one), so `history_as_dicts()` and `message_with_history()` give exactly what they gave when the
session kept text pairs. `AI_AGENT_HISTORY_TURNS` is the number of **requests** kept (it was 2 x messages). A request adds an entry only when its run has a `user_goal`
(`response_of`): the `gesture` profile and a movement nobody classified add none (PR-005 section 7). `user_goal` holds a summary and the expected outcome, not the user's words, and a
question to the user is a reply that is in no `user_goal`, so the entry keeps the words and the reply next to the `Response` (a deviation from Q09-4, which assumed `user_goal`
held both). The history is the session's own copy: it will never be read from the `inputs` of a request (T-05.9). Entries are never logged.

## 4. The four flows

| Flow | File | Steps | Answers | LLM calls |
|---|---|---|---|---|
| `identification` | `flows/identification.json` | triage | nothing: its `Response` is what the client reads (`default_return: full`) | 1 |
| `conversation` | `flows/conversation.json` | draft writer, editor | a plain reply | 2 (3 with identification) |
| `special` | `flows/special.json` | project manager, safety gate, action executor, draft writer, editor | a reply after planning and executing | 5 or more, plus one per action |
| `movement` | `flows/movement.json` | motion planner, motion validator (plain code) | movements to run and a short spoken line | 1 (2 with identification) |

### 4.1 One profile per message, and the client's chain (`runtime/profile/runner.py`)

The service runs the flow of **one profile** per message (`ProfileRunner.run`): the profile gives the flow, the models (its `ModelResolver`) and the MCP servers
(`tools`, see section 4.2: the tools a step may use are those every level allows). Nothing routes. The
**client** chains the profiles, and `tests/brain_chain.py` models that chain for the tests:

```text
identification(message)                      -> the Response (the classification); stops here if the triage asks the user
domain = task_category.domain
  communication -> chat(message, inputs=that Response)       movement -> movement(message)       anything else -> special(message)
reply -> gesture(reply, message)             (not after movement: the user asked for movements, the robot does those)
```

- `SessionService` resolves a request (T-05.9): the profile and its token (`runtime/profile/access.py`: SHA-256 compared in constant time; one refusal for an unknown profile and a wrong token), the question it answers (`pause_id`), the `inputs` (`runtime/profile/inputs.py`: only the fields the profile takes, read with the LLM-answer mapper) and `return`; then `ProfileRunner.run(..., inputs=...)`. A request with no profile runs `default`.
- `special` and `dynamics` start with their own triage: a client that asks `identification` and then `special` classifies twice, and the service does not report it.
- A run that stopped to ask the user is resumed by the next message **of the same profile** (`PausedRun.flow`); another profile gets `ProfileMismatch` (T-05.9 turns it into `PROFILE_MISMATCH`).
- The domain comes from triage (`task_category.domain`, an enum of nine values, defined in the schema and in
  `old/domain/value_objects/llm_response/task_category/domain.py`). The triage prompt tells the model what each value means.

- `speak_movements` is Brain's setting. It is put in the movement flow's state for the message (also for a resumed run,
  so the answer to a question uses the setting of its own message).
- `FlowResult.flow` and `FlowResult.state` say which flow answered and with which state; `PausedRun.flow` says which flow
  stopped, so the next message is routed back to it.
- A message that mixes a reply and a movement ("hello, now raise your arm") goes to one flow only: the domain decides.

### 4.2 What each flow's result carries

| Flow | `reply` | `movements` |
|---|---|---|
| conversation, special | `user_goal.expected_outcome` after the editor | none |
| movement | the validator's refusal (always said), else the planner's `spoken_reply`; **empty** when movements go ahead and `speak_movements` is off. When nothing moves and nothing was refused (triage was wrong about the domain), the planner's line is said so the user always hears something | the validated sequence, in order (`degrees` is signed) |
| identification (paused) | the question for the user | none |

### 4.3 Pausing for the user

A step can say "the flow must stop and ask the user" (`pause_if`). The pipeline then writes the question (phase 99,
`runtime/flow/pause/clarification.py`), saves a `PausedRun` (the state, the step that waited, why, the flow) in the session, and
returns the question with `awaiting_user_input = true`. The next message of the session is checked by phase 9
(`runtime/flow/pause/answer_check.py`): an **answer** (the step that waited runs again with it), a **yes** or **no** (for a
confirmation of the safety gate), **not an answer** (the question is asked again, the run keeps waiting) or **stop**
(the run is forgotten). Pausing happens in: identification (triage), special (project manager, safety gate) and
movement (motion planner). Stop and decline end the run with a fixed sentence (`FlowResult.ended_early`).

### 4.2 Which tools a step may use (T-05.13)

A `tools` object (`{"servers": [...], "tools": [...]}`) can be set at five levels: the profile, `flows.<flow>` of the profile, the flow file, a step of the flow file (`{"step": ..., "tools": ...}`) and `overrides.<step>` of the profile. A level names whole servers and/or single tools (`server.tool`, or a bare name when only one server has it; assembly refuses a bare name two servers share); **a level that sets nothing sets no limit; `{"servers": []}` is no tool**. The tools a step may use are those **every level that is set allows** (the narrowest wins): a flow or a step that names a tool the profile does not allow gets nothing extra. The outer limit stays `allowed_tools` of `mcps/*.json`.

`Pipeline` builds each step with the servers and the tools port of its own scope (`old/domain/value_objects/tools/tool_scope.py`: `ToolScope`; `application/support/tools/scoped_tools.py`: `ScopedTools`, `scoped`), so the planner and the MCP operator are **shown only** the allowed tools (and a server with none left is not shown). Each server descriptor of a limited scope carries the scope: the LLM adapter (`infrastructure/outbound/llm/shared/tools/resolver.py`) exposes only the allowed tools to the model and runs them through `MCPToolExecutor.execute(..., scope=)`, which **refuses** any other and calls no server (outcome `not_found`, no try). The tools of the action executor are those of the step `action_executor` (its MCP operator runs inside it). `ProfileRunner.servers_of(profile, step)` says which servers a profile or a step may use. No log, metric or span holds an argument or an answer, as before.

### 4.3 The prompt of a step in a profile (T-05.14)

`overrides.<step>.prompt_append` and `prompt_replace` of a profile (a file under `prompts/` or an inline text) change the step's part of the system prompt; the generic rules, the capabilities and the date stay in front. The text is read at assembly (`AssembledProfile.prompts`: step -> `PromptOverride`, `support/llm/prompt_overrides.py`); `Pipeline` hands it to `PhaseRunner`, the only place a payload is built, which applies it in `run_phase` and `run_action` (so a step run once per action gets it too). A profile cannot change an answer schema, so a replacement keeps the format; the step must have a prompt and be one of the profile's flow. The clarification (phase 99) has a prompt that is part of its code and takes no override. Today `special` and `dynamics` use it for two steps (T-06.4): the draft writer's rules for a tool answer and the project manager's rules for picking a tool, both under `prompts/profiles/tools/`; `chat` and `default` have no tools and do not carry them.

### 4.4 The fast tool path (ADR-019, epic T-08)

A request that needs **at most one read-only tool call** has its own short path, with no MCP server named in the module. Flow `fast` (`flows/fast.json`): `tool_selector` (LLM: sees only the read-only tools of its scope and writes ONE `mcp_tool_call`, or `required_inputs`, or one `generation` action when no tool fits), `tool_caller` (code, `runtime/step/library/fast/tool_caller.py`: calls the tool through `support/tools/direct_call.py` and `McpToolsPort.call_tool`, keeps the answer untouched, refuses a second call and a tool not marked `readOnlyHint`), `answer_writer` (LLM: the reply in the user's language, with the tool-answer rules of `prompts/profiles/tools/draft_writer.txt`). 2 model calls and one code step, against 8 model calls of the full plan. The two profiles that use it: `dynamics_fast` (requires the classification of `identification` as `inputs`) and `dynamics_fast_triage` (the profile's **own steps**, T-08.10: the triage first, no `inputs`). A request that needs more than one tool is answered with a plain sentence; the client asks `dynamics`. The direct call is also used by the `action_executor` of `special` and `dynamics` (T-08.3), which no longer asks the operator and the data engineer to copy the table. Measured: `docs/requirements/requirements.md` NFR-8.

## 5. Phases

**Since T-05.16 an LLM step is a JSON declaration**, `step_defs/<name>.json` (below, section 5.1); Python stays for the `code` steps and for the two prompts the runtime runs itself (the answer check, phase 9, and the clarification, phase 99). A Python step file declares what it uses as constants at the
top (`PHASE_ID`, `STEP_NAME`, `DEFAULT_MODEL`, `PROMPT_FILE`, ...; the numbers are labels) and
registers itself in `runtime/step/registry.py` (`register_step(__name__, kind)`: `llm`, `llm_per_action` or `code`; a name or a phase id used twice is an error) and `runtime/step/catalog.py` reads the registry: the prompt loader, the model selection and the metrics take their tables from it.
`tests/test_phase_structure.py` enforces one phase per file and that every constant and file exists.

| Id | Step name | Folder / file | Used by | What it does |
|---|---|---|---|---|
| 1 | `triage_specialist` | `step_defs/triage_specialist.json` | identification | Classifies: `intent`, `user_goal`, `task_category` (its `domain` picks the flow) and `next_step` (asks the user when a detail is missing) |
| 2 | `project_manager` | `step_defs/project_manager.json` | special | Splits the goal into a tree of `actions` (with subactions) and sets `next_step`. Sees the MCP servers and the history |
| 3 | `safety_quality_gatekeeper` | `step_defs/safety_quality_gatekeeper.json` | special | Fills `safety_and_validation`; may require a confirmation |
| 4 | `cognitive_worker` | `step_defs/cognitive_worker.json` | special | Runs one non-MCP action given the outputs it depends on |
| 5 | `mcp_operator` | `step_defs/mcp_operator.json` | special | Runs one `mcp_tool_call` action with the tools of the MCP servers (blocked if a confirmation is pending). **Only for an action that depends on another** or whose `mcp_context` is incomplete, or when the tools port cannot call a tool: an independent action with a complete plan is called by code (`support/tools/direct_call.py`, T-08.3, ADR-019); a job in its answer is read to its result before the answer reaches it, by the MCP adapter (not by the operator), within the 60 s the tool calls of a message share |
| 6 | `data_engineer` | `step_defs/data_engineer.json` | special | Cleans the result of an MCP action **that does not start with the `key: value` lines of the tool contract** (an envelope, noise); a contract answer is already clean and goes on as it is (T-08.3) |
| 7 | `draft_writer` | `step_defs/draft_writer.json` | conversation, special | Writes the first user-facing answer into `user_goal.expected_outcome` (the reply read by `FlowState.final_text()` has stray model tags stripped); reads the user's own words (`user_message`) so it answers in their language, short and speakable |
| 8 | `editor_in_chief` | `step_defs/editor_in_chief.json` | conversation, special | Polishes it; the reply is `user_goal.expected_outcome`. It reads `user_message` (the user's own words, T-06.4 change 7) only so the reply stays in the user's language: its other inputs are in English |
| 9 | `answer_checker` | `common/answer_checker.py` | the runtime | Reads the next message of a session with a saved run (answer / yes / no / not an answer / stop) |
| 20 | `motion_planner` | `step_defs/motion_planner.json` | movement | Writes the ordered movement list, `is_motion_request` and a short `spoken_reply`; asks the user when the arm or the degrees are missing |
| 21 | `motion_validator` | `movement/motion_validator.py` | movement | **No LLM call.** Valid arm and direction, degrees within limits, at most 20 movements and 3600 degrees in total; one bad movement refuses the whole sequence |
| 30 | `emotion_reader` | `step_defs/emotion_reader.json` | expression | Reads the feeling of an exchange (what the user said and what the robot answers): `emotion`, `intensity` 1 to 5 and up to 3 optional movements of its own |
| 31 | `gesture_builder` | `expression/gesture_builder.py` | expression | **No LLM call.** Builds the gesture: random movements shaped by the emotion (`old/domain/operations/gesture.py`), about as long as the speech, every arm back where it started; the motion validator checks it and a refused gesture is dropped |
| 99 | `user_clarification` | `common/user_clarification.py` | the runtime | Writes the question for the user (plain text, temperature 0.7, 2000 tokens) |

A phase's answer is one JSON object built from the schema pieces it names in `SCHEMAS` (section 5.1 of
`rules/schemas-and-prompts.md`). Phases 4, 5 and 6 answer with the actions schema, one call per action.

The code defaults of `DEFAULT_MODEL` are Google models with a free tier: `gemini-3.1-flash-lite` for triage, data engineer, answer
checker, clarification and emotion reader, `gemini-3.6-flash` for the others ([ADR-012](../decisions/ADR-012-gemini-free-tier-default-no-github-models.md)). The model really used is chosen by
the model sets of `model_sets/` through `ModelResolver` (`runtime/step/model_selection.py`, see [environment-variables](../configuration/environment-variables.md)): an ordered list per step, the most specific value wins; each profile names its set (`proven` puts `gemini-3.1-flash-lite` on every step, [ADR-012](../decisions/ADR-012-gemini-free-tier-default-no-github-models.md)).

### 5.1 What a step declaration is (T-05.16)

`step_defs/<name>.json` says everything an LLM step is: `kind` (`llm` one call, `llm_per_action` one call per planned action with `for_each: "actions"`, `code` a Python step), `legacy_id` and `group` (labels: the old phase number and the family it sorts with), `prompt.file`, `default_models` (the default of the step when a profile says nothing), `intent`, `format_name`, `answer` (`pieces`: `{name, file, key}` of existing schema pieces of `schema/response/`, and `required`; or a whole `schema` / `schema_file`; a piece with `mcp_servers: true` is the actions schema that names the servers the step may use), `reads` and `writes`. **`reads` and `writes` are fields of `config/state_fields.json` only** (a non-coder cannot create a field): a read is `"field"`, `"field?"` (it may be missing: nothing before it has to write it) or `{"key": "field"}` (the model is told it under another key; `draft_writer` tells the user's words as `user_message`). A plain `reads` is what the model is told, in that order; a plain `writes` copies each field of the answer into the state when it is there (`write_always` copies it even when it is not). When the input or the result is more than that the declaration names a function of `application/runtime/step/functions.py` (`functions.input`, `functions.apply`, `functions.extra`: a developer writes it, a declaration cannot invent one). `application/runtime/step/declared.py` builds the `PhaseSpec` (or `ActionPhaseSpec`) a flow runs from the declaration; `runtime/step/build.py` builds the function of a step. `assemble()` checks every key (the schema files and their keys, the prompt file, the number, the group, the model, the functions, the fields) and then the data flow of every profile: a step may read only what an input, an initial value or an earlier step gives it. The three steps of the action executor (4, 5 and 6) are declared too and run by it, not by a flow; the three code steps (`action_executor`, `motion_validator`, `gesture_builder`) are declared for their `reads` and `writes` and name their Python function.

The prompt of a declared step is read **through the configuration source** at assembly (`Agent.step_prompts`), so a configuration in another folder brings its own prompts. **Adding a step is one JSON file and its prompt**, and a flow that names it (`tests/test_step_declarations.py` does it on a temporary copy). Known limit: the tables that are not part of the agent (`PHASES`, the metric names of a phase id, the cost tables) are built from the declarations of this repository, so a step added elsewhere shows as `phase_<number>` in the metrics and cannot be named in `overrides` of a profile.

## 6. Running a flow (`runtime/flow` and `runtime/step`)

### 6.1 `Pipeline` (`runtime/flow/pipeline.py`)

`Pipeline(outbound_port, mcp_list, metrics, mcp_tools, flow=...)` builds the steps of a flow once and then
`run(message, history, paused, state)`:

1. a paused run is resumed (`_resume`); otherwise a state is created (or the caller's is used);
2. each step runs (`_run_step`: a step whose answer says `retry` or `error` runs again, up to `AI_AGENT_MAX_ATTEMPTS`,
   then an `AgentFailure`);
3. after a step, `pause_if` can stop the run (section 4.3); `Flow.jump_after` can jump to another step (no flow uses it today);
4. at the end `Flow.build_result(state)` makes the `FlowResult`, which the pipeline tags with the flow name and the state.

There is no default flow: `Pipeline` needs its `flow`.

### 6.2 `PhaseRunner` (`runtime/step/runner.py`): the only place an LLM payload is built

| Part | Value |
|---|---|
| System message | `0_generic_prompt.txt` + `capabilities.txt` + `CURRENT DATE AND TIME` + the phase prompt (`runtime/step/system_prompt.py`) |
| User message | one string: phase 1 the user text with the conversation so far; other phases `str()` of a dict of domain objects (the prompts are written against that format) |
| Response format | `json_schema` named by the phase's `FORMAT_NAME`, built by `object_schema(required, properties)` from the schema pieces (the actions' `$defs` are moved to the root) |
| Sampling | temperature 1.0, max tokens 10000 (phase 99: 0.7 and 2000) |
| Tools | none, except phase 5: the MCP servers, expanded by the adapter into the tools of each reachable `sse` or `streamable_http` server |
| Model | `PhaseRunner.models_for`: the ordered list of the step in this flow from the `ModelResolver` (a model set or a profile), else the code default |

`send()` asks the LLM, retries a failed call up to `AI_AGENT_MAX_ATTEMPTS` unless the error cannot get better
(`failure.worth_retrying`; after a lack of capacity it waits first, and then asks the rest of the step's ordered list once each, ADR-014), records the token usage in `SessionMetrics`, and raises an `AgentFailure` that says what
happened and in which activity (`PHASE_ACTIVITIES`).

### 6.3 Failures

`AgentFailure(category, phase_id)` carries what the user is told. Categories: connection, timeout, rate limit, auth, not
found, bad request, bad answer, unknown (`support/llm/failure.py`, `classify`). The session service answers with
`success = false`, an **apology that is always speakable** in `response` (what happened, in which activity and why), and
the technical reason in `message`. An unknown session answers `error_code = SESSION_NOT_FOUND`.

## 7. State

| Class | File | What it holds |
|---|---|---|
| `FlowState` | `runtime/state/flow_state.py` | `message`, `history`, `answers` (what the user said when asked), and the sections the phases fill: `intent`, `user_goal`, `task_category`, `mcp_routing`, `actions`, `missing_information`, `constraints`, `safety_and_validation`, `next_step`. `take_over(other)` copies the shared fields from the identification state |
| `MotionFlowState` | `runtime/state/motion_state.py` | `FlowState` plus `motion_requested`, `movements`, `motion_rejection`, `spoken_reply`, `speak_movements`. `as_motion(state)` narrows a `FlowState` for the movement steps |
| `PausedRun` | `runtime/state/paused_run.py` | the saved run: state, step index, kind (`input` / `confirmation`), question, requested items, **flow** |
| `FlowResult` | `runtime/state/paused_run.py` | `reply`, `paused`, `movements`, `flow`, `state`, `ended_early` |

Who writes what: triage loads `intent`, `user_goal`, `task_category`, `next_step`; the project manager `actions`, `next_step`
and the complexity; the safety gate `safety_and_validation`, `next_step`; the action executor the `output`/`error` of each
action; the draft writer and editor `user_goal` (and the editor `next_step`); the planner `motion_requested`, `movements`,
`spoken_reply`, `next_step`; the validator `movements` and `motion_rejection`. `constraints`, `mcp_routing` and
`missing_information` have schemas and domain objects but no phase writes them today.

## 8. The special flow's action executor (`runtime/step/library/special/action_executor.py`)

An action is ready when its subactions and every action it depends on are settled (done or failed). It receives their
outputs. Its type picks the phase: `mcp_tool_call` is **called by code when it is independent and its plan is complete** (`direct_call_of`, `call_directly`: no model rewrites the answer, T-08.3) and otherwise goes to the MCP operator (phase 5); its answer goes through the data engineer (6) only when it does not have the shape of the tool contract. Any
other type to the cognitive worker (4). Rules:

- execution order comes from `support/tools/action_tree.py` (parents after their subactions; unknown or circular dependencies
  are marked as failed, not run);
- `AI_AGENT_PARALLEL_ACTIONS=<n>` runs independent actions together (default 1; tool calls stay sequential);
- an MCP action is **blocked** while `requires_confirmation` is set (the run pauses at the safety gate first);
- the tool calls of one message may wait **60 s in total** (`MAX_TOOL_WAIT_SECONDS`, a budget the action loop opens for the run and the MCP adapter spends from: each call gets what is left, and with nothing left it is not made and answers a timeout). A query that answers with a job (it is not done yet) is followed up **in code by the MCP adapter** (`infrastructure/outbound/mcp/job_follow_up.py`, ADR-018, T-07.4 to T-07.6; built and tested with scripted servers on 2026-11-11, **not yet run against the real service**, T-07.9): the protocol the server file declares (`job_protocol`: `none`; `dynamics_v1`, the jobs contract of `dynamics_microservice` since 2026-11-11 and the one its file declares; `dynamics_pending`, the older shape, legacy) finds the jobs of the answer, the adapter reads each one with the server's read tool (a short wait between reads, 1 s doubling up to 5 s, inside the 60 s; a composed tool named in `job_recall_tools`, the shipment tools, is called again after 3 s instead) and gives the operator the final answer; with several jobs in one answer it is all or nothing, and a job still running when the time is spent is cancelled and the answer says it is still running. Before T-07.6 the operator step followed the job itself, once. It is not a second planned action;
- at most `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` (default 5, `0` = no limit) MCP actions run in one message, counted when an action starts (its retries do not count); the others fail with "the limit ... was reached, so only the first N could be done" and their dependants are skipped. The prompt wording that makes the reply say so is T-01.6;
- a failed action never stops the others: its dependants are skipped and the writer is told what worked.

## 9. `domain/`

> **2026-11-17: the domain was rewritten (epic T-09, ADR-020).** The new `domain/` is described in [domain.md](domain.md). This section describes the previous
> one, now in `old/domain/`, which the code of `application/` and `infrastructure/` in `old/` still imports.

Pure data, no file or network access, with one file per concept. `entities/` and `value_objects/` each have three
subfolders by what uses them:

```text
old/domain/
  entities/
    llm_request/    payload.py                       what is sent to a model
    llm_response/   action.py, response.py, tokens_usage.py   what comes back
  value_objects/
    llm_request/    message, model, model_catalog, max_tokens, temperature, top_p, reasoning,
                    response_format, tool
    llm_response/   intent/, user_goal/, task_category/, next_step/, safety_and_validation/,
                    missing_information/, constraints/, mcp_routing/, action/    (one folder per answer section)
    movement/       movement.py                      an arm movement; ARMS and DIRECTIONS
    tools/          tool_limit, tool_scope, tool_call_record   which tools a step may use; one tool call as the metrics see it
    config/         loaded.py                        what a configuration source gave for one kind of file
    usage/          call_details.py                  what went in and out of one LLM call (for the usage report)
  errors/           config_error.py                  a configuration file that cannot be used
```

Ports (`application/ports/`) hold only the abstract classes; the data they exchange lives here (2026-11-12).

Value objects validate themselves in their `create_*` function (an empty id or an unknown enum value raises). The
response mapper builds them from the LLM's JSON, one function per section.

## 10. `infrastructure/`

| Folder | Job |
|---|---|
| `inbound/http/fastapi.py`, `responses.py` | `SessionFastAPI` (`/session/start`, `/session/message`, `/session/end`, `/health`, `/available`) and the response envelope from `contracts.api` |
| `outbound/llm/vercel/` | the only code that imports `ai_sdk` (2026-11-12): `adapter.py` (`VercelAIAdapter.ask`: one stateless call, messages in, `Response` out), `messages.py`, `options.py` (seed, response format, tools), `models.py` (domain model to `ai_sdk` model) and `tool_adapter.py` (`resolve_tools`: `ToolSpec` to `ai_sdk` `Tool`) |
| `outbound/llm/shared/providers/` | no SDK: `config.py` (`LLMConfig`: provider keys and URLs from the environment), `routes.py` (a table of OpenAI-compatible routes: add a provider by adding a row; `ErrProviderNotSupported`) and `availability.py` (`any_provider_configured`) |
| `outbound/llm/shared/schemas/anthropic_schema.py` | the schema a Claude model receives: `strict`, `additionalProperties: false`, the keywords Anthropic refuses removed, the action recursion unrolled to 3 levels ([ADR-013](../decisions/ADR-013-claude-through-sanitized-structured-outputs.md)) |
| `outbound/llm/shared/tools/` | no SDK: `resolver.py` (`resolve_tool_specs`: turns the MCP server list of a step into `ToolSpec` objects, honouring the `ToolScope`), `handlers.py` (the function that runs a tool through the executor) and `spec.py` (`ToolSpec`) |
| (moved to `application/mappers/outbound/response_mapper.py`, 2026-11-12) | LLM JSON to `Response`, one function per section |
| `outbound/config/file_source.py` | `FileConfigSource`: reads `profiles/`, `flows/`, `step_defs/`, `model_sets/` (one JSON file each; a name that starts with `_` is skipped) and the prompt files; a file that cannot be read is reported by name, the others still load; a prompt name cannot leave the project. Nothing uses the snapshot yet (T-05.6) |
| `outbound/mcp/config.py` `load_tool_snapshot` | the MCP servers of `mcps/*.json` and the tools each lists in `allowed_tools`: what a profile may name (not the live list of a server) |
| `outbound/llm/shared/schemas/anthropic_schema.py` `anthropic_schema_problems` | what Claude's endpoint would cut in a **custom** answer schema (a reference nested deeper than 3 levels); `assemble()` uses it, the schemas of the phases are not checked with it (their action recursion is unrolled on purpose) |
| `outbound/mcp/` | by usage, only `server.py` (`McpServer`, a view of one server entry: the one place that knows its fields) at the root. `config/loader.py` (reads `mcps/*.json`, skips a server whose `${NAME}` url is not filled or whose job settings cannot work; `load_tool_snapshot`), `connection/` (`client_manager.py`: SSE or Streamable HTTP connection by `type`, forwards the trace headers, keeps `httpx`, `httpcore` and `mcp.client` out of the logs; `limits.py`: the 10 s listing limit, the 60 s quiet time after a failed listing, the 30 s call limit `AI_AGENT_MCP_CALL_TIMEOUT_SECONDS`; `call_result.py`: the answer dicts, the kind of an error, the timeout test), `catalog/` (`tool_catalog.py`: which server offers which tool, only those in its `allowed_tools`, a listing is kept and a failed one is not retried for 60 s; `availability.py`: the optional `AI_AGENT_CHECK_MCP_<NAME>` check, log only), `execution/` (`tool_executor.py`: what the LLM adapter calls, refuses a tool outside the step's scope, one retry after a transport error or `retry_later`, hands a job answer to `jobs/`; `masking.py`: the personal columns of an answer) and `jobs/` (ADR-018: `protocol.py` the interface of a job protocol, `detect`, `read_arguments`, `state`, `merge`, `cancel_arguments`, and `none`; `registry.py` the protocols by name; `settings.py` the check of a server file's job settings; `follow_up.py` the loop: reads with a wait of 1 s doubling to 5 s, all or nothing for several jobs, cancel when the time is spent, an unknown shape fails; `protocols/` with `dynamics_v1`, the jobs contract of `dynamics_microservice` since 2026-11-11, and `dynamics_pending`, the older shape, legacy). The protocols import `protocol.py`, `registry.py` imports the protocols: nothing is imported lazily (2026-11-12) |
| `outbound/usage/langfuse.py`, `prices.py` | optional cost reporting to Langfuse (section 11) |

## 11. Observability

- **Logging and tracing:** `shared_logging` (`init_logging("ai-agent")`, `TracingMiddleware`); messages are constant strings with
  keyword fields. The trace headers are forwarded to MCP servers.
- **Metrics:** `SessionMetrics` records tokens per phase, per model and per call for each message, and the MCP tool calls of the message (tool, outcome, duration, tries; never a value).
- **No value in any log, metric or span:** a tool argument or a tool answer is never logged, measured or traced; the libraries under the MCP client are kept at WARNING for that reason (see [monitoring](../operations/monitoring.md)).
- **Langfuse (optional, `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` set):** each message is a trace and each LLM call a
  `generation` named after its step, with model, tokens (thinking tokens included), cost, **and the payload sent and the
  answer received, which include the user's text and the prompts**. Use a Langfuse project you trust with them. A failure
  of the reporter never breaks a call.

## 12. Tests that guard the structure

| Test | Guards |
|---|---|
| `test_orchestration_layout.py` | the one-way dependencies of section 3 |
| `test_phase_structure.py` | one phase per file, every constant, every referenced file exists |
| `test_schema_tree.py` | the schema tree matches `full.schema.json`, the motion enums match `ARMS` / `DIRECTIONS` |
| `test_flow_golden.py` | every LLM call (model, prompts, messages, schema, sampling, tools) against `tests/golden/flow_golden.json`; since T-05.10 also one block per profile (`profile_identification`, `profile_chat`, `profile_special`, `profile_movement`, `profile_gesture`), and a test that the request of every step in a block is the request it had in the client's chain, only the model being the profile's |
| `test_profiles_mock.py` | `default` and `dynamics`, which run the steps of `special` and have no block: their tools, models and token |
| `test_plug_and_play.py` | a new profile is one file: a copy of the configuration in a temporary folder, one new file, the agent answers, nothing of the repository changed |
| `test_router.py`, `test_flows.py`, `test_motion_flow.py`, `test_resume.py` | the client's chain (`brain_chain.py`), flows, pausing and resuming |
| `test_profiles.py` | the nine profiles, one profile per message, the tools and models of each, the resume rule |
| `contracts/tests/e2e/` (workspace) | a real ai-agent process driven over HTTP and by Brain, with a scripted LLM |

## 13. How to extend it

- **A new LLM step:** `step_defs/<name>.json` (copy `draft_writer.json`) and its prompt in `prompts/`, then a flow that names it; a Python function only when its input or result is not a plain list of fields (`runtime/step/functions.py`). **A new code step:** its file in `steps/<folder>/` (constants first, then `register_step(__name__, "code")`) and a declaration for its `reads` and `writes`.
- **A new flow:** a file in `flows/` (its steps in order, `pause_if` and `retry_on_status`, `on_pause` and `on_resume` if a step can ask, `result_from`) and a profile in `profiles/` that names it; no Python while it uses the steps, conditions and hooks that exist (`scripts/check_agent.py` says what is wrong)
  (the client chooses the profile; the domain in the schema and the triage prompt only if it is a new one).
- **A new domain value:** `schema/response/general/full.schema.json` (then `python scripts/split_schemas.py --write`),
  `old/domain/value_objects/llm_response/task_category/domain.py`, the triage prompt, and the client's table from domain to profile (`docs/api/api.md`).
- **A new field in an answer:** the full schema, the prompt, the domain object and the response mapper, together
  (`rules/schemas-and-prompts.md`, section 4).
- **A new provider:** a row in `infrastructure/outbound/llm/shared/providers/routes.py`, its key and URL in `LLMConfig`, its
  models in `old/domain/value_objects/llm_request/model_catalog.py`. A provider with limits of its own on the schema (Claude) gets its own copy of it inside the adapter (`shared/schemas/anthropic_schema.py`), never a change of the schemas of the phases.

If a change alters a prompt, a schema, a model (a model set or a profile too: a profile block pins the models of its profile) or a message format, regenerate the golden file on purpose
(`UPDATE_GOLDEN=1 python -m pytest tests/test_flow_golden.py`) and read the diff first.
