# The working tree of `application/` (proposal, for review)

**Proposed 2026-11-18. A PLAN ONLY: no code was written, no file was moved, nothing in `old/` or `domain/` was touched.** It is the base of epic T-10 ([the task list](T-10_application-layer.md)) and of the questionnaire [Q13](../../setup/questionnaires/Q13_application-layer.md). Names of folders and files are meant to be **final** (nothing renamed later), as in T-09.

What I read for it (every claim about the old design cites the file):

- Domain: `docs/architecture/domain.md`, `ADR-020`, `T-09.9_operations.md` ("What stays in `application/`"), `T-09.12_verification.md` (inventory of the 67 files of `old/tests`), `tests/architecture/domain_guard/layout_rules.py`, and the public methods of `FlowState`, `Session`, `AgentConfiguration`, `Step`, `Flow`, `Profile`, `ToolScope`, `ModelSet`, `Response`, `Action`, `ToolWaitBudget`, `InputNeeds`, `Check`, `resolve_models`.
- Old application (all read in full unless said): `service/{session_service,message_flow_service}.py`, `runtime/profile/{runner,access,inputs,assembled}.py`, `runtime/flow/{pipeline,flow,hooks,conditions}.py`, `runtime/flow/pause/{answer_check,clarification}.py`, `runtime/step/{runner,declared,functions,metrics,registry,model_selection,build,catalog,spec,system_prompt}.py`, `runtime/step/library/{special/action_executor,fast/tool_caller,common/answer_checker,common/user_clarification,movement/motion_validator,expression/gesture_builder}.py`, `runtime/state/{history,response_json}.py`, `assembly/{assemble,config_snapshot}.py`, `support/**`, all `ports/`, `dtos/`, `mappers/inbound/`.
- Old infrastructure and composition root: **only partly read** (`composition_root/main.py` and `environment.py`, the first 80 lines of `mcp/execution/tool_executor.py`, `llm/vercel/adapter.py`, `config/file_source.py`, the head of `inbound/http/fastapi.py`, `outbound/usage/prices.py`, the head of `llm/shared/tools/resolver.py`). The rest of `infrastructure/` is described from `CLAUDE.md` and from its file names; the tasks that port it start by reading it.
- **Not read:** `old/application/mappers/outbound/response_mapper.py` (212 lines; I assume `Response.from_model_json` replaces it, as T-09.4 says), the ADRs 009, 010, 011, 013, 014, 015, 016, 018, 019 (I used what `CLAUDE.md` and the code say of them), `docs/api/api.md`.

---

## 1. What I decided (not asked) and why

| # | Decision | Why |
|---|---|---|
| D1 | **Sync code, as before.** No `async`. | FastAPI runs the sync handlers in a thread pool and the MCP adapter calls `anyio.run` in the worker thread (`old/infrastructure/outbound/mcp/execution/tool_executor.py`). Changing the style is not part of a reorganisation. |
| D2 | **No module-level singletons and no import-time side effects.** `application/support/environment.py` (`install()` of two ports in module globals) and `runtime/step/registry.py` (every step file registers itself when imported, `load_all()` scans folders) are **dropped**; everything is built by constructors and the composition root passes the ports. | The old `install_environment()` had to run "before the first import of the application" (`old/application/support/environment.py`); the step catalog read files at import. Order-dependent imports are the most fragile part of the old design. |
| D3 | **Everything that touches the outside world is a port**: files (`ResourcePort`), variables (`SettingsPort`), the clock and the sleep (`ClockPort`), ids (`IdsPort`), randomness (`RandomPort`). `application/` imports no `os`, `time`, `uuid`, `random` (only the type, in `ports/`), `datetime`, `pathlib`. | The old runtime used `time.sleep`, `time.monotonic`, `uuid.uuid4`, `datetime.now` directly (`support/llm/failure.py`, `runtime/step/runner.py`, `service/session_service.py`, `support/clock.py`). The test of the old runner had to replace `_clock` by hand. A guard test (`test_purity.py`) makes it a rule. |
| D4 | **Keep the rule "`infrastructure/` never imports `domain/`".** An adapter gets the domain classes it needs from `application/dtos/outbound/*.py` (re-exports) and `application/dtos/inbound`. | (a) The adapter then sees exactly what the port promises, and the surface is a short list of files instead of 196 modules with paths like `domain.base_objects.llm.request.message.message`; (b) it is the rule of ADR-009/`tests/test_clean_architecture.py` and costs four tiny files; (c) the domain just got deeper paths and may be reorganised again without touching the adapters. Dropping it would also be valid clean architecture (outer may import inner); if you prefer that, T-10.3 loses four files and one guard. It is a decision I took, not a question. |
| D5 | **Per-message state is an object, not a service rebuilt per message.** `MessageFlowService` was rebuilt for every message with 11 constructor arguments because it held the metrics, `paused_run` and `last_response` (`old/application/service/message_flow_service.py`). New: `MessageService` is built once; the per-message `MessageMetrics` is created in it and handed down. The seam `message_service_type` and `MessageInboundPort` are dropped. | One long-lived object with no hidden per-message fields is easier to test and cannot leak state between messages. |
| D6 | **No `TextRequestDTO` / `TextResponseDTO`.** `SessionService -> MessageFlowService -> Text*DTO -> MessageReceived*DTO` had an internal hop that only copied fields (`old/application/mappers/inbound/message_mapper.py`). The service maps the `FlowResult` straight to the answer DTO. The unused `MessageType`, `StepStatus`, `InteractionStatus`, `ControlType`, `AudioRequestDTO`, `AudioResponseDTO` of `dtos/inbound/message.py` are dropped (a grep over `old/` finds them only in that file). | Dead code and a copy step. The HTTP contract does not change. |
| D7 | **The tools a call may use are passed to the LLM port explicitly:** `LLMOutboundPort.ask(request, tools=None)`, where `tools` is a `McpToolsPort` (the `ScopedTools` of the step). `Request.tools` holds the domain `Tool` definitions already filtered by that scope. | The old design passed "server descriptors" (dicts with `name`, `config`, `scope`) inside the payload and the adapter expanded them with a global executor (`old/infrastructure/outbound/llm/shared/tools/resolver.py`): MCP leaked into the request. Now the request is plain domain data and the scope travels with the call. |
| D8 | **The ambient channel of tool calls stays, but behind a port.** Old `ports/outbound/tool_failures.py` and `tool_wait_budget.py` are not abstract: they hold `ContextVar`s and context managers (the old `CLAUDE.md` says "ports hold only abstract classes", which was not true). The Vercel SDK runs the tool loop **inside** `ask()`, so a step cannot see the tool answers any other way. New: `ports/inbound/tool_activity_port.py` (`ToolActivityPort`: `report_call`, `report_final_failure`, `remaining_wait_seconds`, `spend_wait_seconds`) is what the MCP adapter calls; `tools/context_tool_activity.py` implements it with the `ContextVar`s and offers `watch_attempt()` and `wait_budget(seconds)` to the steps. The composition root builds one and gives it to both. | Keeps the behaviour and the thread rules (`contextvars.copy_context().run` in the parallel executor), removes the module-level functions, keeps `ports/` abstract. |
| D9 | **Steps are built from the domain `Step` and a table of named functions, with no registry.** `Step` (declaration) + `steps/named_functions.py` (name -> function) + `steps/code/code_steps.py` (name -> code step) replace `PhaseSpec`, `ActionPhaseSpec`, `StepEntry`, `catalog.py`, `registry.py`, `declared.py`'s global cache and the "constants at the top" convention. | The domain already holds each step's `kind`, `reads`, `writes`, prompt, models, intent and answer pieces. |
| D10 | **One place builds a `Request`:** `llm_call/request_builder.py`. | Old `PhaseRunner` says it is "the only place that builds an LLM payload" but `Clarifier` builds its own `Payload` (`old/application/runtime/flow/pause/clarification.py`). |
| D11 | **One function per file in `steps/inputs/`, `steps/applies/`, `steps/extras/`**, like the domain's one value object per file. | The old `functions.py` held ten functions for six different steps; each changes for its own reason. |
| D12 | **Logging stays `shared_logging.get_logger` inside `application/`** (no `LogPort`), but a guard test checks every log call: the message is a constant text and the keyword names come from an allow-list (names, counts, durations, ids; never `token`, `inputs`, `arguments`, `answer`, `content`, `message`, `reply`, `question`, `email`, `username`). | Constraint 5 becomes a test instead of a habit. The correlation id moves to the HTTP adapter (see D13). |
| D13 | `current_context()` of `shared_logging` (the correlation id) is read by the **inbound HTTP adapter** and put in the request DTO; `SessionService` no longer imports it (`old/application/engine/session/session_service.py` lines 52-54). | It is a web concern; the field `correlation_id` already exists in `BaseRequestDTO`. |
| D14 | **`scripts/` are outside the layers.** They build the application through the composition root's functions and print. `effective_models` and the per-profile server list (used only by tables and `check_agent.py --explain`, `old/tests/profile_tables.py`) go to `application/engine/inspection/`. | They are not part of serving a message. |

---

## 2. Layers inside `application/` and the table of allowed imports

```
L8  service        inspection
L7  profile_run
L6  flow_run       assembly              (never import each other)
L5  steps
L4  llm_call
L3  tools          metrics               (never import each other)
L2  settings       messages     mappers  (never import each other)
L1  ports
L0  dtos
```

Dependencies go one way; a package imports only the ones listed. **Every package imports `domain/` (`domain.base_objects.*` and `domain.operations.*`) and nothing else outside `application/`, the standard library and `shared_logging`** (`dtos/inbound` also imports `pydantic`). Nothing imports `infrastructure`, `composition_root` or `old`.

| Package | Layer | May import (of `application/`) |
|---|---|---|
| `dtos` | L0 | nothing |
| `ports` | L1 | `dtos` |
| `settings` | L2 | `ports` |
| `messages` | L2 | nothing |
| `mappers` | L2 | `dtos` |
| `tools` | L3 | `ports`, `settings`, `dtos` |
| `metrics` | L3 | `ports`, `settings`, `dtos` |
| `llm_call` | L4 | `ports`, `dtos`, `settings`, `metrics` |
| `steps` | L5 | `llm_call`, `tools`, `metrics`, `settings`, `messages`, `mappers`, `ports`, `dtos` |
| `flow_run` | L6 | `steps`, `llm_call`, `tools`, `metrics`, `settings`, `messages`, `ports`, `dtos` |
| `assembly` | L6 | `steps`, `ports`, `dtos` (it needs the names of the functions and the code steps) |
| `profile_run` | L7 | `flow_run`, `steps`, `llm_call`, `tools`, `metrics`, `settings`, `ports`, `dtos` |
| `service` | L8 | `profile_run`, `flow_run`, `llm_call`, `tools`, `metrics`, `settings`, `messages`, `mappers`, `ports`, `dtos` (not `assembly`: the composition root runs it and hands over an `AgentConfiguration`) |
| `inspection` | L8 | `assembly`, `profile_run`, `steps`, `llm_call`, `tools`, `ports`, `dtos` (the runtime prompts of `steps` give the default models of the answer check and the clarification) |

Rules that go with the table:

1. A package imports only from a lower layer, so the table cannot hold a cycle (a test checks it, as `layout_rules.py` does for the domain).
2. **`ports/` holds abstract classes only** (every method `@abstractmethod`, no module-level state, no `ContextVar`, no function). The one exception is that `random_port.py` may import `random` to name the type `random.Random`, `clock_port.py` `datetime`, and `dtos/inbound/base_request_dto.py` `uuid` and `datetime` for the field types (purity exceptions named in `layout_rules.py`).
3. `dtos/outbound/*.py` are re-export files (`from domain... import X` and `__all__`); the guard checks they hold nothing else.
4. A file has one public class (as in the domain); the exceptions are the re-export files of `dtos/outbound` and `steps/named_functions.py` / `steps/code/code_steps.py` (tables of names).
5. `application/` opens no file, reads no variable, sleeps nothing, makes no id and no random number except through a port.

### Guard tests (details in section 6)

`tests/architecture/application_guard/layout_rules.py` (the table above, as data) and `test_layers.py`, `test_shape.py`, `test_ports.py`, `test_purity.py`, `test_logging.py`; plus `tests/test_clean_architecture.py` for the outer layers.

---

## 3. The tree

A line is the single responsibility of the file. "From" says where it comes from in `old/application` (or `old/infrastructure`).

```
application/
  dtos/                                    L0  data the outside world exchanges with the application
    inbound/                               what the HTTP layer sends and receives (pydantic)
      base_request_dto.py                      BaseRequestDTO: request id, user id, correlation id, metadata, timestamp.   From dtos/inbound/base_request.py
      base_response_dto.py                     BaseResponseDTO: success, message, error code, correlation id.   From base_request.py
      start_session_request_dto.py             StartSessionRequestDTO.   From dtos/inbound/session.py
      start_session_response_dto.py            StartSessionResponseDTO.   From session.py
      end_session_request_dto.py               EndSessionRequestDTO.   From session.py
      end_session_response_dto.py              EndSessionResponseDTO.   From session.py
      message_received_request_dto.py          MessageReceivedRequestDTO (profile, token, inputs, return, pause_id, client).   From session.py
      message_received_response_dto.py         MessageReceivedResponseDTO (response, movements, gesture, awaiting_user_input, flow, profile, output, pause_id, discarded_pause).   From session.py
    outbound/                              the domain classes an outbound adapter may use, re-exported (D4)
      config.py                                ConfigError, Loaded, ConfigSnapshot.   From dtos/outbound/config.py
      llm.py                                   Request, Response, SelectedModel, Tool, TokensUsage, Role, Message...   From dtos/outbound/llm.py
      tools.py                                 McpServer, ToolScope, ToolCallRecord, ToolAnswer(*), Tool.   From dtos/outbound/tools.py
      usage.py                                 RequestRecord, CallDetails.   From dtos/outbound/usage.py
  ports/                                   L1  abstract classes only (rule 2)
    inbound/                               what the outside calls
      session_port.py                          SessionInboundPort: start_session, end_session, message_received, is_available.   From ports/inbound/session.py
      tool_activity_port.py                    ToolActivityPort: the MCP adapter reports a tool call, a final failure, and spends the wait budget (D8).   From ports/outbound/tool_failures.py + tool_wait_budget.py
    outbound/                              what the application calls
      llm_port.py                              LLMOutboundPort: ask(request, tools) -> Response, is_available.   From ports/outbound/llm_ports.py (D7)
      mcp_tools_port.py                        McpToolsPort: list_tools(server), call_tool(name, arguments, scope) -> ToolAnswer.   From ports/outbound/mcp_ports.py
      usage_reporter_port.py                   UsageReporterPort: report, report_tool_call (never raises).   From usage_ports.py
      config_source_port.py                    ConfigSourcePort: the profiles, flows, steps, model sets, MCP servers, state fields and prompts, as plain data.   From config_ports.py (+ MCP servers, see section 4)
      resource_port.py                         ResourcePort: read text, read JSON, list files, by a path from the project root.   From environment_ports.py
      settings_port.py                         SettingsPort: one setting by name, read each time.   From environment_ports.py
      clock_port.py                            ClockPort: now (aware), monotonic seconds, nanoseconds, sleep.   New (D3)
      ids_port.py                              IdsPort: a session id, a pause id, a trace id, a request id (the 12-character id of an LLM call).   New (D3)
      random_port.py                           RandomPort: a generator, seeded or free.   From support/expression_settings.py new_rng
  settings/                                L2  readers of variables, one reason each; they read through SettingsPort on every call
    retry_settings.py                          RetrySettings: max_attempts(), retry_wait_seconds().   From support/llm/failure.py
    tool_settings.py                           ToolSettings: max_mcp_calls() (warns on a bad value, never 0), parallel_actions().   From failure.py, special/action_executor.py
    history_settings.py                        HistorySettings: the HistoryLimit (AI_AGENT_HISTORY_TURNS), the profile's setting wins (Q13-7).   From composition_root/main.py
    speech_settings.py                         SpeechSettings: the SpeechRate (AI_AGENT_SPEECH_CHARS_PER_SECOND) and the gesture seed.   From support/expression_settings.py
  messages/                                L2  the fixed sentences of the application, one file per topic (constants only)
    refusal_messages.py                        the three refusals (INVALID_PROFILE, PROFILE_MISMATCH, PAUSE_NOT_FOUND) with their error code and apology.   From session_service.py _REFUSALS
    pause_messages.py                          "I stopped that", "I will not do that", the not-an-answer fallback, the default question.   From pipeline.py, answer_check.py, user_clarification.py
    action_messages.py                         no result, tool cap reached, unresolvable dependencies.   From action_executor.py
    tool_caller_messages.py                    one call only, incomplete call, no tools, no result.   From tool_caller.py
  mappers/                                 L2  conversions, no decisions
    inbound/
      message_response_mapper.py               a FlowResult (+ pause id, output, discarded) -> MessageReceivedResponseDTO.   From mappers/inbound/message_mapper.py message_response_of
  tools/                                   L3  the MCP tools as the steps see them
    tool_servers.py                            ToolServers: the names of the servers a step may use, how they are shown to the model (read-only option) and the tool as a server lists it.   From support/tools/mcp_servers.py
    scoped_tools.py                            ScopedTools(McpToolsPort): only the tools a ToolScope allows; a call outside it is refused and no server is called.   From support/tools/scoped_tools.py
    tool_scopes.py                             ToolScopes: the ToolScope of a step from the profile, flow, flow-file and override levels.   From pipeline.py scope_of
    direct_tool_call.py                        DirectToolCall: calls the tool an action describes, in code, read-only check included (ADR-019).   From support/tools/direct_call.py call_directly
    tool_wait_limit.py                         TOOL_WAIT_SECONDS = 60, the one constant the executor and the tool caller share.   From action_executor.py and tool_caller.py (two copies, a test kept them equal)
    wait_budget_holder.py                      WaitBudgetHolder: the wait budget of one message behind a lock (the domain budget is immutable), shared by the threads of the message.   From ports/outbound/tool_wait_budget.py
    context_tool_activity.py                   ContextToolActivity(ToolActivityPort): the ContextVars; watch_attempt(), wait_budget(seconds).   From ports/outbound/tool_failures.py, tool_wait_budget.py (D8)
  metrics/                                 L3  one message's records
    message_metrics.py                         MessageMetrics: the lock, the RequestRecords and ToolCallRecords of ONE message, the totals (uses operations/metrics).   From runtime/step/metrics.py
    call_log_line.py                           CallLogLine: the INFO line "LLM call" (names, counts, cost, duration; never text).   From metrics.py _record
    usage_report.py                            UsageReport: builds the CallDetails and hands a record to the UsageReporterPort; a failure never breaks a call.   From metrics.py
    reported_texts.py                          ReportedTexts: the input and output text of a call for the usage report, cut at 100,000 characters.   From runner.py _input_text/_output_text
    price_list_loader.py                       PriceListLoader: reads config/gemini_models.json and other_models.json through ResourcePort into a PriceList.   From infrastructure/outbound/usage/prices.py load_prices
  llm_call/                                L4  one call to a model, with its retries
    current_date_text.py                       The text of the current date and time ("Monday, 2026-09-21, 14:03 (UTC+02:00)") from ClockPort.   From support/clock.py
    system_prompt_builder.py                   SystemPromptBuilder: reads the generic prompt and capabilities through ResourcePort and calls operations/prompting.   From runtime/step/system_prompt.py
    request_builder.py                         RequestBuilder: the one place a Request is built (D10).   From runner.py _build_payload and clarification.py
    model_chooser.py                           ModelChooser: the ordered models of a step for a profile (operations/models + the step's default).   From runtime/step/model_selection.py ModelResolver
    retry_wait.py                              RetryWait: waits before the next try (operations/failure seconds_to_wait + ClockPort.sleep).   From failure.py wait_before_retry
    retrying_caller.py                         RetryingCaller: tries one model up to max_attempts, not again when it cannot get better or the daily quota is gone.   From runner.py send (loop)
    fallback_caller.py                         FallbackCaller: the next models of the list, once each, only after a lack of capacity (ADR-014).   From runner.py _fall_back
    call_recorder.py                           CallRecorder: after an answer, the record (profile, flow, step, model, tokens, cost, duration) into MessageMetrics.   From runner.py _track
    model_caller.py                            ModelCaller: send(request, step, model, fallbacks): retries, then fallback, then AgentFailure; times the whole.   From runner.py send
    step_caller.py                             StepCaller: the call of ONE step (`call_step`), of one action (`call_action`) or of a prompt the runtime runs itself (`call`): models, request, send.   From runner.py run_phase and run_action
    schemas/
      schema_loader.py                         SchemaLoader: a file of schema/response/ through ResourcePort, each call a copy.   From support/llm/schemas.py load_schema_file
      answer_schema.py                         AnswerSchema: the schema of a whole answer from pieces ($defs moved to the root).   From schemas.py object_schema
      actions_schema.py                        ActionsSchema: the actions schema with the servers a step may name.   From schemas.py actions_schema
  steps/                                   L5  what a step does when it runs
    model_input_text.py                        ModelInputText: how what a step knows becomes what a model reads (text as it is, anything else as the JSON of its `to_dict()`, Q13-4 A).   New
    runnable_step.py                           RunnableStep: name, run(state), pause condition, retry flag (what a flow runs).   From runtime/step/spec.py Step
    step_builder.py                            StepBuilder: a domain Step -> its RunnableStep (llm or code).   From runtime/step/build.py
    llm_step.py                                LlmStep: reads the state, asks through StepCaller, writes the answer back.   From runtime/step/declared.py step_function, phase_spec_from
    plain_input.py                             PlainInput: what a step reads from the state as a dictionary (StepRead: key, field, optional).   From declared.py _plain_input, parse_reads
    plain_apply.py                             PlainApply: writes the fields a step declares from the answer.   From declared.py _plain_apply
    named_functions.py                         NamedFunctions: name -> function for `input`, `apply`, `extra` (the table the assembly checks names against).   From functions.py INPUTS/APPLIES/EXTRAS
    inputs/
      message_with_history.py                  triage and motion planner.   From functions.py
      planner_input.py                         project manager.   From functions.py
      selector_input.py                        tool selector (read-only tools only).   From functions.py
      safety_input.py                          safety gate.   From functions.py
      exchange_text.py                         emotion reader.   From functions.py
    applies/
      load_from_response.py                    triage.   From functions.py
      motion_plan_result.py                    motion planner.   From functions.py
      emotion_result.py                        emotion reader.   From functions.py
    extras/
      worker_extra.py                          what the worker is told besides its action.   From functions.py
      operator_extra.py                        what the MCP operator is told besides its action.   From functions.py
    runtime_prompts/                       the two prompts the runtime runs itself (operations/assembly/runtime_steps.py)
      answer_checker_prompt.py                 AnswerCheckerPrompt: constants, schema and input of the answer check (it was a PhaseSpec).   From library/common/answer_checker.py
      clarification_prompt.py                  ClarificationPrompt: constants of the clarification (system prompt, temperature, limits).   From library/common/user_clarification.py
    code/                                  the steps that are plain code
      code_step_context.py                     CodeStepContext: everything a code step may need, given by the flow builder (caller, servers and tools of its scope, activity, metrics, settings, declarations, random port, limits).   New
      code_steps.py                            CodeSteps: function name -> factory (action_executor, tool_caller, motion_validator, gesture_builder).   From registry.py + build.py
      action_executor.py                       ActionExecutor: the loop in dependency order.   From library/special/action_executor.py
      action_readiness.py                      ActionReadiness: which actions are ready, which ids they need.   From action_executor.py _inputs_of/_is_ready
      action_scheduler.py                      ActionScheduler: ready actions together (not the MCP ones) or one by one.   From action_executor.py _settle_all
      action_results.py                        ActionResults: outputs and failures by action id; succeed and fail.   From action_executor.py _succeed/_fail
      worker_action.py                         WorkerAction: an action that is not a tool call.   From action_executor.py _run_worker
      mcp_action.py                            McpAction: confirmation block, the cap per message, the direct call or the operator.   From action_executor.py _run_mcp
      operator_attempts.py                     OperatorAttempts: asks the operator again while it gives nothing and the failure is not final.   From action_executor.py _run_mcp loop
      tool_result_cleaner.py                   ToolResultCleaner: the data engineer cleans a tool answer unless it already has the contract shape.   From action_executor.py _normalize
      action_asker.py                          ActionAsker: one call for one action, (output, error).   From action_executor.py _ask
      tool_caller.py                           ToolCaller: the fast flow's one read-only call in code (ADR-019).   From library/fast/tool_caller.py
      motion_validator.py                      MotionValidator: refuses a sequence with a sentence (operations/movement).   From library/movement/motion_validator.py
      gesture_builder.py                       GestureBuilder: random movements shaped by the emotion, checked by the same refusal rule.   From library/expression/gesture_builder.py
  flow_run/                                L6  running a flow
    built_flow.py                              BuiltFlow: a Flow declaration with its RunnableSteps.   New (was Flow.build_steps)
    flow_builder.py                            FlowBuilder: builds a BuiltFlow with the tools and models of one profile.   From pipeline.py __init__ and flow.py FlowContext
    flow_runner.py                             FlowRunner: runs the steps from an index, asks the user when a step says so, builds the result.   From runtime/flow/pipeline.py run/_run_from
    step_attempts.py                           StepAttempts: runs a step again while it says retry or error, up to max_attempts.   From pipeline.py _run_step
    pause_maker.py                             PauseMaker: makes the PausedRun (kind, question, items) when a step must ask.   From pipeline.py _run_from
    resume_handler.py                          ResumeHandler: what to do with the verdict on an answer (stop, declined, answered, confirmed, not an answer).   From pipeline.py _resume
    clarifier.py                               Clarifier: turns the missing inputs into one question for the user.   From runtime/flow/pause/clarification.py
    answer_checker.py                          AnswerChecker: one call that says what the next message is (uses `Check.fitted_to`).   From runtime/flow/pause/answer_check.py
  assembly/                                L6  from files to an AgentConfiguration, at start
    config_loader.py                           ConfigLoader: reads every kind of file through ConfigSourcePort into a ConfigSnapshot.   From assembly/config_snapshot.py build_snapshot
    schema_version_check.py                    SchemaVersionCheck: a file has an integer schema_version of a supported one.   From config_snapshot.py _version_problem
    objects_builder.py                         ObjectsBuilder: each file into its domain object (`from_dict`); the error of one file goes to the report and disables only what uses it.   From assemble.py (the key checks are now the objects' own)
    prompt_reader.py                           PromptReader: the text of each step's prompt and of each profile's overrides, through ConfigSourcePort.   From assemble.py _prompt_overrides/_prompt_text, step_prompts
    file_existence_check.py                    FileExistenceCheck: every schema/response/ file a step names exists and has the key it takes (the prompt files are read by `PromptReader`).   From assemble.py _check_runnable, _check_pieces, _schema_file
    known_names.py                             KnownNames: the functions an LLM step names and the code step a `kind: code` declaration names must be in the tables of the application.   From assemble.py (functions, registry)
    config_objects.py                          ConfigObjects: the steps, flows, model sets and profiles that could be built, by name.   New
    dependent_problems.py                      DependentProblems: a file with a problem disables the flows and profiles that use it.   From assemble.py (`the flow X cannot be used`)
    assembly_result.py                         AssemblyResult: the configuration, the hash of each profile, the prompt overrides, the MCP servers; `default_usable()`.   New
    profile_hash_book.py                       ProfileHashBook: the hash of each profile, computed once at start (`Profile.compute_hash`).   From assemble.py _profile_hash
    agent_assembler.py                         AgentAssembler: runs the loader, the builder, the checks of operations/assembly and returns an AgentConfiguration with its AssemblyReport.   From assemble.py _Assembly.run
  profile_run/                             L7  one profile for one message
    profile_runner.py                          ProfileRunner: the flow of the profile, the state it starts with, the pause it resumes; returns a FlowResult.   From runtime/profile/runner.py
    state_inputs.py                            StateInputs: puts the checked `inputs` (and the profile's `initial_state`) in the state; a gesture without speech length gets it from the reply.   From runner.py _apply_inputs
  service/                                 L8  what the HTTP layer calls
    session_service.py                         SessionService(SessionInboundPort): start, end, message, available.   From service/session_service.py
    session_registry.py                        SessionRegistry: the sessions in memory, behind a lock.   From SessionService.sessions
    message_service.py                         MessageService: one message: profile, pause, inputs, run, remember, answer.   From session_service.py message_received + service/message_flow_service.py
    profile_gate.py                            ProfileGate: which profile a request may run (domain `decide_access`), the reason only to the log.   From session_service.py _profile + runtime/profile/access.py
    pause_gate.py                              PauseGate: what a message does to the waiting question (`Session.resolve_pause`).   From session_service.py _question
    inputs_reader.py                           InputsReader: the `inputs` as checked values (`InputNeeds.accepted`, `Response.from_sections`); the error never repeats a value.   From runtime/profile/inputs.py
    failure_answers.py                         FailureAnswers: the answer DTO of a failure or a refusal (apology for the user, reason for the log).   From session_service.py _failed/_refused
  inspection/                              L8  for scripts and tables, never on the path of a message
    effective_models.py                        EffectiveModels: the model of each step and where the choice comes from, for a profile.   From model_selection.py effective_models
    profile_servers.py                         ProfileServers: the MCP servers a profile or one of its steps may use.   From runner.py servers_of
```

120 files in 14 packages (counted from the tree above; `mappers/outbound/movement_mapper.py` went to the domain as `Movement.from_model_item`, T-10.20). `README.md` of each package is not planned (the one-line responsibilities are in `docs/architecture/application.md`, made by the script of Q13-6).

`(*) ToolAnswer` is a request to the domain (R4, section 7). Until it exists the port keeps the old dictionary `{"result": text, "is_error": bool}`.

### How a message travels (the picture to check the tree against)

`SessionService.message_received` -> `MessageService` (`SessionRegistry`, `ProfileGate`, `PauseGate`, `InputsReader`) -> `ProfileRunner` (`StateInputs`, `FlowBuilder`) -> `FlowRunner` (`StepAttempts`, `PauseMaker`, `ResumeHandler`, `Clarifier`, `AnswerChecker`) -> `RunnableStep` -> `LlmStep` or a code step -> `StepCaller` -> `RequestBuilder`, `ModelChooser`, `ModelCaller` (`RetryingCaller`, `FallbackCaller`, `CallRecorder`) -> `LLMOutboundPort`. A tool call goes `ActionExecutor` -> `McpAction` -> `DirectToolCall` or `OperatorAttempts` -> `McpToolsPort`.

---

## 4. What `infrastructure/` and `composition_root/` are forced to have

Same folders as before where nothing forces a change. Only the new or changed files are described; the rest is ported as it is (T-10.12 to T-10.14 read each file first).

```
infrastructure/
  inbound/http/
    http_address.py              parse_http_addr (`HTTP_ADDR`).   From address.py
    envelope.py                  success() and failure(): the envelope action / status / status_code / message / data / timestamp.   From responses.py
    session_routes.py            POST /session/start, /message, /end.   From fastapi.py
    health_routes.py             GET /health, /available.   From fastapi.py
    message_answer.py            message_data(result): the data of /session/message with the fields of a profile request only when they apply.   From fastapi.py message_data
    correlation_id.py            reads the correlation id of the request from shared_logging and puts it in the request DTO (D13).   New
  outbound/
    config/
      file_resources.py          FileResources(ResourcePort): files by a path from the project root; refuses a path outside it.   From config/environment.py
      environment_settings.py    EnvironmentSettings(SettingsPort).   From config/environment.py
      file_config_source.py      FileConfigSource(ConfigSourcePort): profiles/, flows/, step_defs/, model_sets/, mcps/, config/state_fields.json, prompts; `_` folders skipped; a bad file goes to `Loaded.errors`.   From config/file_source.py (+ the MCP files, see below)
    clock/system_clock.py        SystemClock(ClockPort).   New
    ids/uuid_ids.py              UuidIds(IdsPort): `uuid4().hex` for the pause id, `str(uuid4())` for the session id (as before).   New
    random/system_random.py      SystemRandom(RandomPort).   New
    llm/
      vercel/                    adapter.py, messages.py, models.py, options.py, tool_adapter.py: `ask(request, tools)`; the answer is read with `Response.from_model_json` (through `dtos/outbound/llm.py`).   From llm/vercel/* (the tools come from the `tools` argument, D7)
      shared/providers/          availability.py, config.py, routes.py: the provider keys.   As before
      shared/tools/              handlers.py, resolver.py, spec.py: a domain `Tool` -> a tool spec whose handler calls the `McpToolsPort` of the call. The old "server descriptor with scope" is gone.   From llm/shared/tools/*
      shared/schemas/            anthropic_schema.py + anthropic_schema_rules.py (implements `ProviderSchemaRulesPort`).   From llm/shared/schemas/anthropic_schema.py
    mcp/
      server.py, config/ (loader.py: the `${NAME}` placeholders and the server left out when its URL is unset; it uses `SettingsPort` now), connection/ (client_manager.py, call_result.py, limits.py), catalog/ (tool_catalog.py, availability.py), execution/ (tool_executor.py, masking.py), jobs/ (protocol.py, registry.py, settings.py, follow_up.py, protocols/{common,dynamics_v1,dynamics_pending}.py).   As before, except: the executor takes a `ToolActivityPort` in its constructor instead of calling `report_tool_call` functions; a tool definition the domain rejects is skipped and logged by name (Q13-9).
    usage/langfuse.py            LangfuseUsageReporter(UsageReporterPort); keys read here, it is an adapter.   As before (`prices.py` is dropped: `metrics/price_list_loader.py`)
composition_root/
  main.py                        the entry point: `uvicorn.run("composition_root.main:app", ...)`; the name and the path stay (Dockerfile, k8s).   From main.py
  paths.py                       PROJECT_ROOT and `.env` loading. **No `os.chdir`** (every path goes through `FileResources(root)`).   From main.py
  outbound_adapters.py           builds the clock, ids, random, resources, settings, config source, MCP executor, LLM adapter, usage reporter, schema rules.   From main.py steps 0 and 1
  application_services.py        builds ConfigLoader -> AgentAssembler -> AgentConfiguration, ContextToolActivity, PriceList, SessionService.   From main.py step 2
  inbound_adapters.py            builds the FastAPI app, the routes and the tracing middleware.   From main.py steps 3 and 4
  startup_report.py              logs the problems and the disabled profiles, and decides whether the service starts (Q13-2).   From main.py
  create_app.py                  CreateApp(): calls the four builders above in order.   From main.py CreateApp
  (environment.py is dropped: nothing is installed in module globals, D2)
```

**What `ConfigSourcePort` needs:** one more method, `load_mcp_servers()`, giving the `mcps/*.json` files as `Loaded` (raw data after the placeholders are expanded: expanding them reads variables, so it is the adapter's work). The assembly turns them into `McpServer` objects and lists their `allowed_tools` for `check_tool_names` (old: `load_tool_snapshot()` of `mcp/config/loader.py` passed as `mcp_servers=` to `assemble`).

**What the MCP adapter needs from the application:** `ToolActivityPort` (constructor) and the scope of each call (argument of `call_tool`, as before). **What the LLM adapter needs:** the `tools` argument of `ask` (D7).

---

## 5. Table old -> new: every file of `old/application` (66 files)

| Old file | New place |
|---|---|
| `assembly/assemble.py` | `assembly/agent_assembler.py`, `objects_builder.py`, `prompt_reader.py`, `file_existence_check.py`, `provider_schema_check.py`, `known_names.py`, `profile_hash_book.py`; the checks over objects are already `domain/operations/assembly`; the key checks of each file are the objects' own (`from_dict`). `PROFILE_KEYS`, `SETTING_KEYS`, ... dropped: the domain objects hold them. |
| `assembly/config_snapshot.py` | `assembly/config_loader.py`, `assembly/schema_version_check.py`; the data class is `domain` `ConfigSnapshot` |
| `assembly/flow_file.py` | dropped: `Flow.from_dict` (domain) |
| `dtos/inbound/base_request.py` | `dtos/inbound/base_request_dto.py`, `base_response_dto.py` |
| `dtos/inbound/message.py` | **dropped** (D6): `TextRequestDTO`/`TextResponseDTO` copy fields; the other classes are unused |
| `dtos/inbound/session.py` | `dtos/inbound/{start_session_request,start_session_response,end_session_request,end_session_response,message_received_request,message_received_response}_dto.py` |
| `dtos/outbound/{config,llm,tools,usage}.py` | `dtos/outbound/{config,llm,tools,usage}.py` (new names of the domain classes) |
| `mappers/inbound/message_mapper.py` | `mappers/inbound/message_response_mapper.py`; `text_request_of` dropped (D6) |
| `mappers/outbound/response_mapper.py` | **dropped**: `Response.from_model_json` (domain, T-09.4). *Not read; check in T-10.3 that nothing it did is missing.* |
| `ports/inbound/message_flow_ports.py` | dropped (D5) |
| `ports/inbound/session.py` | `ports/inbound/session_port.py` |
| `ports/outbound/config_ports.py` | `ports/outbound/config_source_port.py` |
| `ports/outbound/environment_ports.py` | `ports/outbound/resource_port.py`, `settings_port.py` |
| `ports/outbound/llm_ports.py` | `ports/outbound/llm_port.py` |
| `ports/outbound/mcp_ports.py` | `ports/outbound/mcp_tools_port.py` |
| `ports/outbound/tool_failures.py` | domain `ToolFailures` (data) + `ports/inbound/tool_activity_port.py` + `tools/context_tool_activity.py` |
| `ports/outbound/tool_wait_budget.py` | domain `ToolWaitBudget` (data) + the same three files |
| `ports/outbound/usage_ports.py` | `ports/outbound/usage_reporter_port.py` |
| `runtime/flow/conditions.py` | dropped: domain `PauseConditionName.holds` |
| `runtime/flow/flow.py` | dropped: domain `Flow`; `FlowContext` is `flow_run/flow_builder.py`'s arguments; `jump_after` is dropped (no flow file uses it and the domain `Flow` has none) |
| `runtime/flow/hooks.py` | dropped: domain `HookName`, `flow/helpers/result_builders.py`, `flow/helpers/new_state.py` |
| `runtime/flow/pause/answer_check.py` | `flow_run/answer_checker.py`; `Check` and `_fit` are domain (`Check.from_model`, `fitted_to`) |
| `runtime/flow/pause/clarification.py` | `flow_run/clarifier.py` (the request is built by `RequestBuilder`); the list of items asked is request R1 |
| `runtime/flow/pipeline.py` | `flow_run/{flow_runner,flow_builder,step_attempts,pause_maker,resume_handler}.py`, `tools/tool_scopes.py` |
| `runtime/profile/access.py` | dropped: domain `decide_access`, `TokenHash.matches`; the log line is `service/profile_gate.py` |
| `runtime/profile/assembled.py` | dropped: domain `AgentConfiguration`, `Profile` |
| `runtime/profile/inputs.py` | `service/inputs_reader.py` (rules are domain `InputNeeds.accepted`) |
| `runtime/profile/runner.py` | `profile_run/profile_runner.py`, `profile_run/state_inputs.py`, `inspection/profile_servers.py` |
| `runtime/state/{expression_state,flow_state,motion_state,paused_run}.py` | dropped: domain `flow/entities/*` |
| `runtime/state/history.py` | dropped: domain `session` (`History`, `Session.messages`), `FlowResult.as_response` |
| `runtime/state/response_json.py` | dropped: `Response.to_dict` already gives the sections without the usage, the text and the raw answer |
| `runtime/step/build.py` | `steps/step_builder.py` |
| `runtime/step/catalog.py` | dropped (D9): the steps are in `AgentConfiguration.steps` |
| `runtime/step/declared.py` | `steps/llm_step.py`, `plain_input.py`, `plain_apply.py`; `load_declarations`, `repository_declarations`, `declaration_module` dropped (the assembly loads, D2) |
| `runtime/step/functions.py` | `steps/named_functions.py`, `steps/inputs/*`, `steps/applies/*`, `steps/extras/*`, `mappers/outbound/movement_mapper.py` |
| `runtime/step/library/common/answer_checker.py` | `steps/runtime_prompts/answer_checker_prompt.py` |
| `runtime/step/library/common/user_clarification.py` | `steps/runtime_prompts/clarification_prompt.py` |
| `runtime/step/library/expression/gesture_builder.py` | `steps/code/gesture_builder.py` (it no longer imports the motion validator's constants: it uses `operations/movement` and `MovementLimits`) |
| `runtime/step/library/fast/tool_caller.py` | `steps/code/tool_caller.py`, `messages/tool_caller_messages.py` |
| `runtime/step/library/movement/motion_validator.py` | `steps/code/motion_validator.py` (the rule and its sentences are `operations/movement`) |
| `runtime/step/library/special/action_executor.py` | `steps/code/{action_executor,action_readiness,action_scheduler,action_results,worker_action,mcp_action,operator_attempts,tool_result_cleaner,action_asker}.py`, `messages/action_messages.py`, `settings/tool_settings.py` |
| `runtime/step/metrics.py` | `metrics/{message_metrics,call_log_line,usage_report}.py`; `TokenCount`, `RequestRecord`, `total_by`, `duration_by`, `message_cost` are domain; `summary()` dropped unless a script uses it (T-10.15) |
| `runtime/step/model_selection.py` | `llm_call/model_chooser.py`, `inspection/effective_models.py`; `check_model_set` is `ModelSet.from_file` + `operations/assembly`; `STEP_NAMES`, `ALL_STEP_NAMES`, `DEFAULT_MODEL_SET` dropped |
| `runtime/step/registry.py` | dropped (D2, D9) |
| `runtime/step/runner.py` | `llm_call/{step_caller,request_builder,model_caller,retrying_caller,fallback_caller,call_recorder,call_defaults}.py`, `metrics/reported_texts.py` |
| `runtime/step/spec.py` | `steps/runnable_step.py`; `PhaseSpec` and `ActionPhaseSpec` dropped |
| `runtime/step/system_prompt.py` | `llm_call/system_prompt_builder.py`, `llm_call/current_date_text.py`; `LoadSystemPrompt`, `prompt_file_of`, `build_system_prompt(phase)` dropped (phase numbers) |
| `service/message_flow_service.py` | dropped (D5): `service/message_service.py` |
| `service/session_service.py` | `service/{session_service,session_registry,message_service,profile_gate,pause_gate,failure_answers}.py`, `messages/refusal_messages.py` |
| `service/user_session.py` | dropped: domain `Session` |
| `support/clock.py` | `ports/outbound/clock_port.py` + `llm_call/current_date_text.py` |
| `support/environment.py` | dropped (D2) |
| `support/expression_settings.py` | `settings/speech_settings.py`, `ports/outbound/random_port.py`; `speech_seconds` is domain `SpeechRate.seconds_for` |
| `support/llm/failure.py` | `settings/retry_settings.py`, `settings/tool_settings.py`, `llm_call/retry_wait.py`; the rest is `domain/operations/failure` |
| `support/llm/prompt_overrides.py` | dropped: domain `PromptOverride` |
| `support/llm/schemas.py` | `llm_call/schemas/{schema_loader,answer_schema,actions_schema}.py`; `SchemaRef` is domain; `load_schema(name)`, `_SCHEMA_FILES`, `property_schema` dropped if nothing uses them (a grep in T-10.5) |
| `support/tools/action_tree.py` | dropped: domain `Action` (`in_execution_order`, `subaction_list`, `type_name`, `block_mcp_calls`) |
| `support/tools/direct_call.py` | `tools/direct_tool_call.py`; `direct_call_of` and `has_contract_shape` are domain (`DirectCall.of_action`, `mcp/helpers/contract_shape.py`) |
| `support/tools/mcp_servers.py` | `tools/tool_servers.py` |
| `support/tools/scoped_tools.py` | `tools/scoped_tools.py`, `tools/tool_scopes.py` |

Every file has a new place or a reason; there is no row left out (66 of 66).

---

## 6. Tests: the 67 files of `old/tests` and the guard tests

New folders (the same shape as `tests/domain/`): `tests/application/<package>/` for each package, `tests/infrastructure/`, `tests/composition_root/`, `tests/scripts/`. Shared fakes in `tests/support/fakes/` (a scripted `LLMOutboundPort`, a fake `McpToolsPort`, `FakeClock` with no real sleep, `FakeIds`, `FakeSettings`, `FakeResources`, a recording `UsageReporterPort`); they replace the old `step_specs.py`, `flow_files.py` and the `_clock` patching.

| Old file | New home |
|---|---|
| `test_agent_behavior.py` | `tests/application/engine/flow/test_agent_behavior.py` |
| `test_anthropic_schema.py` | `tests/infrastructure/outbound/llm/test_anthropic_schema.py` |
| `test_assemble.py` | `tests/application/assembly/` (`test_agent_assembler.py`, `test_file_existence_check.py`, `test_provider_schema_check.py`, strict mode); `test_check_agent.py` to `tests/scripts/` |
| `test_budget_table.py` | `tests/scripts/test_budget_table.py` |
| `test_clean_architecture.py` | `tests/test_clean_architecture.py` (outer layers) + `tests/application/test_layers.py` |
| `test_config_source.py` | `tests/infrastructure/outbound/config/test_file_config_source.py`, `tests/application/gateways/files/test_config_loader.py` |
| `test_cost_estimate.py` | `tests/scripts/test_cost_estimate.py` |
| `test_direct_call.py` | `tests/application/gateways/tools/test_direct_tool_call.py`, `steps/code/test_mcp_action.py` |
| `test_duration_ms.py` | `tests/application/engine/llm/test_model_caller.py` (timing) |
| `test_expression.py` | `tests/application/engine/steps/code/test_gesture_builder.py`, `steps/applies/test_emotion_result.py`, `settings/test_speech_settings.py`, `profile_run/test_gesture_profile.py` |
| `test_failures.py` | `tests/application/gateways/model/test_retrying_caller.py`, `settings/test_retry_settings.py`, `service/test_failure_answers.py` |
| `test_fallback.py` | `tests/application/gateways/model/test_fallback_caller.py` |
| `test_fast_flow.py` | `tests/application/engine/flow/test_fast_flow.py` |
| `test_fast_module_is_generic.py` | `tests/application/engine/steps/code/test_tool_caller_is_generic.py` |
| `test_fast_triage_profile.py` | `tests/application/engine/profile/test_fast_triage_profile.py` |
| `test_flow_golden.py` | `tests/session_runtime/golden/test_flow_golden.py` (new golden file, regenerated on purpose, section 8 C) |
| `test_flow_objects.py` | `tests/application/engine/flow/test_flow_runner.py` |
| `test_flows.py` | ported in T-09 (`tests/domain/flow/test_flow.py`) |
| `test_history.py` | ported in T-09 |
| `test_http_addr.py` | `tests/infrastructure/inbound/http/test_http_address.py`, `tests/composition_root/test_main.py` |
| `test_llm_layout.py` | `tests/infrastructure/outbound/llm/test_layout.py` |
| `test_mcp_availability.py` | `tests/infrastructure/outbound/mcp/test_availability.py` |
| `test_mcp_call_cap.py` | `tests/application/engine/steps/code/test_mcp_action.py`, `settings/test_tool_settings.py` |
| `test_mcp_config.py` | `tests/infrastructure/outbound/mcp/test_server_loader.py` |
| `test_mcp_dynamics_flow.py` | `tests/application/engine/flow/test_dynamics_flow.py` |
| `test_mcp_job_follow_up.py` | `tests/infrastructure/outbound/mcp/jobs/test_follow_up.py` |
| `test_mcp_job_protocol.py` | `tests/infrastructure/outbound/mcp/jobs/test_protocol.py` |
| `test_mcp_job_protocols.py` | `tests/infrastructure/outbound/mcp/jobs/test_protocols.py` |
| `test_mcp_masking.py` | `tests/infrastructure/outbound/mcp/test_masking.py` |
| `test_mcp_server_and_results.py` | `tests/infrastructure/outbound/mcp/test_server_and_results.py` |
| `test_mcp_sse_integration.py` | `tests/infrastructure/outbound/mcp/test_sse_integration.py` |
| `test_mcp_step_retry.py` | `tests/application/engine/steps/code/test_operator_attempts.py` |
| `test_mcp_streamable_http_integration.py` | `tests/infrastructure/outbound/mcp/test_streamable_http_integration.py` |
| `test_metrics_and_hash.py` | `tests/application/engine/metrics/test_message_metrics.py`, `test_call_log_line.py`, `assembly/test_profile_hash_book.py` |
| `test_model_config.py` | `tests/application/engine/llm/test_model_chooser.py`, `inspection/test_effective_models.py`, `tests/scripts/test_model_tables.py` |
| `test_motion_flow.py` | `tests/application/engine/steps/code/test_motion_validator.py`, `flow_run/test_motion_flow.py`, `service/test_message_service.py` |
| `test_orchestration_layout.py` | replaced by `tests/application/test_layers.py` |
| `test_parallel_actions.py` | `tests/application/engine/steps/code/test_action_scheduler.py` |
| `test_phase_structure.py` | dropped with the registry (D9); replaced by `tests/application/engine/steps/test_code_steps.py`: every `kind: code` declaration has a factory and every factory a declaration |
| `test_plug_and_play.py` | `tests/application/engine/profile/test_new_profile.py` |
| `test_profile_api.py` | `tests/application/service/test_message_service.py`, `test_pause_gate.py`, `test_profile_gate.py`, `test_inputs_reader.py`, `tests/infrastructure/inbound/http/test_session_routes.py` |
| `test_profile_own_steps.py` | `tests/application/engine/profile/test_own_steps.py` |
| `test_profile_tools.py` | `tests/application/gateways/tools/test_tool_scopes.py`, `profile_run/test_profile_tools.py` |
| `test_profiles.py` | `tests/application/engine/profile/test_every_profile.py` |
| `test_profiles_mock.py` | `tests/application/engine/profile/test_every_profile.py` |
| `test_prompt_overrides.py` | `tests/application/engine/llm/test_system_prompt_builder.py` |
| `test_read_only_tools.py` | `tests/application/engine/steps/code/test_tool_caller.py`, `tools/test_direct_tool_call.py` |
| `test_resume.py` | `tests/application/engine/flow/test_resume_handler.py`, `test_answer_checker.py` |
| `test_router.py` | dropped: the router has been gone since T-05.7 |
| `test_schema_tree.py` | `tests/scripts/test_split_schemas.py` |
| `test_session_fastapi.py` | `tests/infrastructure/inbound/http/test_session_routes.py`, `test_health_routes.py` |
| `test_step_declarations.py` | `tests/application/engine/steps/test_step_builder.py`, `assembly/test_objects_builder.py` |
| `test_strip_markup.py` | ported in T-09 |
| `test_tool_parameters_as_text.py` | `tests/infrastructure/outbound/llm/test_tool_adapter.py` |
| `test_tool_scoping.py` | `tests/application/gateways/tools/test_scoped_tools.py`, `tests/infrastructure/outbound/mcp/test_tool_executor.py` |
| `test_tracing.py` | `tests/infrastructure/inbound/http/test_tracing.py` |
| `test_units.py` | `tests/application/mappers/`, `tests/infrastructure/outbound/llm/test_routes.py` |
| `test_usage_report.py` | `tests/application/gateways/usage/test_usage_report.py`, `test_price_list_loader.py`, `tests/infrastructure/outbound/usage/test_langfuse.py` |
| `brain_chain.py` (helper) | `tests/application/support/brain_chain.py` |
| `budget_table.py`, `cost_estimate.py`, `model_table.py`, `profile_tables.py` (helpers) | `scripts/tables/` (they build `docs/models/*.md`) |
| `conftest.py` (helper) | one `conftest.py` per folder that builds the fakes; no global `install_environment` any more |
| `flow_files.py`, `step_specs.py` (helpers) | dropped (`Flow.from_dict`, `Step.from_dict`) |
| `flow_trace.py` (helper) | `tests/session_runtime/golden/flow_trace.py` |

All 67 files appear (58 tests, 9 helpers).

### The guard tests the layout needs

| Test | Fails when |
|---|---|
| `tests/application/test_layers.py` | a package imports one it may not (the table of section 2, kept in `layout_rules.py`), or the table holds a cycle |
| `tests/application/test_shape.py` | a folder lacks `__init__.py`, a file has two public classes (except the re-export files and the two name tables), a file name is on the generic list (`utils`, `helpers`, `common`, `base`, `manager`), a package of the table is missing |
| `tests/application/test_ports.py` | a class of `ports/` is not an ABC with only abstract methods, or a port file has module-level state or a function |
| `tests/application/test_purity.py` | `application/` imports `os`, `sys`, `time`, `datetime`, `uuid`, `random` (but `ports/outbound/random_port.py`), `pathlib`, a network or process module, `infrastructure`, `composition_root`, `old`, `ai_sdk`, `mcp`, `langfuse`, `fastapi` (`pydantic` only in `dtos/inbound`), or calls `open`, `print`, `input`, `exec`, `eval` |
| `tests/application/test_logging.py` | a log call has a message that is not a constant text, or a keyword name outside the allow-list (constraint 5) |
| `tests/application/test_dtos_outbound.py` | a file of `dtos/outbound` holds anything but `from domain... import` and `__all__` |
| `tests/test_clean_architecture.py` | `infrastructure` imports `domain` or `application` other than `ports` and `dtos`; `application` imports `infrastructure`; `domain` imports `application` |
| `tests/composition_root/test_wiring.py` | the app cannot be built with fakes for every outbound port, or a port has no adapter |

---

## 7. Requests to the domain (nothing was added; `domain/` is untouched)

| # | What | Why | Object |
|---|---|---|---|
| R1 | `FlowState.items_to_ask() -> List[str]` (the questions of `next_step`, then what each action needs, then the blocking reason or recommended action) | it is a rule over ONE object (`FlowState`) that sits today in `Clarifier.required_inputs` (`old/application/runtime/flow/pause/clarification.py`); constraint 6 says it is a method. Until then it lives in `flow_run/clarifier.py` | `FlowState` |
| R2 | `FlowState.take_inputs(values)` (and the `speech_seconds` rule for `ExpressionFlowState`) | `ProfileRunner._apply_inputs` does `setattr` on any name; a method can refuse a name that is not a field. **Optional**: the task list gives `application` a `StateInputs` for it | `FlowState` |
| R3 | `Movement.from_model_item(item)` (a degrees value that is not a number becomes NaN, an arm or direction that is not text becomes empty, so the validator can refuse it in words) | a rule over ONE object; `movement_from` in `old/application/runtime/step/functions.py` | `Movement` |
| R4 | `ToolAnswer` value object (`text`, `is_error`) | `McpToolsPort.call_tool` returns a dictionary `{"result"/"error", "is_error"}` (`old/application/ports/outbound/mcp_ports.py`); a typed answer removes the key strings from three files | `mcp` |
| R5 | `Request` defaults: `Request.for_step(...)` or a documented `DEFAULT_TEMPERATURE`/`DEFAULT_MAX_TOKENS` | today two constants in `runner.py`; they are what a request is made of | `llm/request` |
| R6 | Confirm `Response.to_dict` is exactly `response_to_json` of the old code (sections only, no usage, no text, no raw), including `mcp_routing` | it is read in `domain/base_objects/llm/response/response.py` lines 37-58 and looks the same; T-10.11 proves it with the old golden of `output` | `Response` |

None blocks the start; R1, R3 and R4 are cheap and best done before T-10.3.

---

## 8. Where the old design looks wrong or accidental (each one is a change of behaviour or a fix; marked)

**A. Fixes that change what the service does (listed so you can refuse them; decided in Q13):**

| # | Old behaviour | Proposed | Q13 |
|---|---|---|---|
| A1 | **`settings` of a profile (`history_turns`, `max_mcp_calls_per_message`) and `initial_state` are checked and then never applied.** `assemble.py` validates `SETTING_KEYS` and counts `initial_state` as "available" in the data-flow check, but `SessionService` reads only `AI_AGENT_HISTORY_TURNS` and `max_mcp_calls()` only the variable, and `ProfileRunner` never reads `initial_state` (grep of `old/`, outside the tests: only `assemble.py` and `session_service.py`/`main.py`). No profile uses them, so nothing changes today. | apply them: the profile's number wins over the variable; `initial_state` goes into the state (`StateInputs`) | 7 |
| A2 | A blank `message` or `username` was accepted; the stricter domain refuses a `HistoryEntry`/`Username`, and the old `classify()` would turn the `InvalidValue` into `error_code` `BAD_ANSWER`, which is wrong for a bad request. | a new `error_code` for a request the domain refuses, and the model is not called for a blank message | 3 |
| A3 | **What the models are told is the Python `repr` of the domain classes**: the golden file shows `{'user_goal': UserGoal(summary=Summary(value='goal summary'), ...), 'task_category': TaskCategory(domain=Domain(value=<Domains.SYSTEM: 'system'>)...` (`old/tests/golden/flow_golden.json`, `runner.py` `user_message={"action": action, ...}.__str__()`). It was never designed: it is what `str(dict)` gave. The new objects have another `repr`. | write the text explicitly from `to_dict()` | 4 |
| A4 | An unknown model answer that the domain now rejects was retried like any `ValueError` (`classify` -> `bad_answer`, `worth_retrying` true) and then failed with an apology; there was no rule about it. | keep that, and decide whether the fallback models also try (Q13-1) | 1 |

**B. Fixes that change nothing the client sees:**

| # | Old | New |
|---|---|---|
| B1 | `SessionService.sessions` is a plain dict used by FastAPI's thread pool | `SessionRegistry` with a lock |
| B2 | `PhaseRunner` is "the only place that builds a payload"; `Clarifier` builds another | `RequestBuilder` (D10) |
| B3 | `os.chdir(PROJECT_ROOT)` so relative paths work (`main.py`); `prices.py`, the MCP loader and `file_source.py` open files directly | `FileResources(root)` everywhere; no `chdir` |
| B4 | Two copies of `MAX_TOOL_WAIT_SECONDS = 60` kept equal by a test | one constant |
| B5 | `gesture_builder` imports the motion validator's constants | both use `MovementLimits` and `operations/movement` |
| B6 | `ports/` was said to hold only abstract classes and held `ContextVar` code | D8 |
| B7 | The correlation id was read inside the service | D13 |
| B8 | `jump_after` of a flow, `known_flows` of `assemble`, `Agent` with no agent (a branch of `SessionService` that runs without profiles, used only by tests) | dropped: the domain has no jump, every flow is a file and the service always has an `AgentConfiguration` |

**C. The golden file changes on purpose** (T-10.16): the text the steps send changes with A3, the `flow` field and the metrics keep their names. Nothing else should differ; the diff is read before it is regenerated.

---

## 9. Open points (not decided by T-09; the questions are in Q13)

1. **What the service does when the stricter domain rejects a model answer or a file** (T-09.12 left it open). A model answer: the retry/fail/fallback rule. A file: disable what uses it, refuse to start, or both depending on which. A request field: the error code. See Q13-1, 2 and 3. My proposal keeps what the old code did for the first two (retry, then an apology; disable only the profile that uses a bad file) and adds one stop: **the service does not start when `default` is unusable**.
2. **How the steps' messages are written now that the `repr` changed** (A3). The old text was the `repr` of dataclasses; the new one must be written explicitly. Q13-4 asks JSON or the old Python look, and the first real run (T-10.18) compares before and after with the tools of T-06.2 (`run_profile.py --label before|after`), which costs money, so Q13-8 asks how far to go.
3. **A `docs/architecture/domain.md`-style description of the application.** `domain.md` was made "from the real files by a script that is not in the repository" (T-09.12). If the script is not committed the document will drift. Q13-6 asks to commit one script that makes the tree of `domain.md` and of the new `docs/architecture/application.md`, and a test that fails when they differ.
4. **What happens to `old/`** (delete when T-10.16 passes, or after the first real run): Q13-5.
5. **Branch and pull request:** one PR for T-10, as for T-09 (decision 16 of T-09.1), or one per layer: Q13-10.
6. **A tool definition that the stricter `Tool` rejects** (blank name, parameters that are not an object): skip the tool, skip the server for the message, or fail: Q13-9.

---

## 10. The epic

See [T-10_application-layer.md](T-10_application-layer.md): 19 tasks, no task file written yet.
