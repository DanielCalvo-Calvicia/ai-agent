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

Generated by `python scripts/describe_layers.py --write` from the files (the sentence is the first of the docstring of each file); `tests/scripts/test_describe_layers.py` fails when it drifts. Do not edit between the markers.

<!-- layers:begin application -->
```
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
```
<!-- layers:end application -->
