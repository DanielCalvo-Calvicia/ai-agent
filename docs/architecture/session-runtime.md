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
                    agent_response.py        schema: user_goal.agent_response.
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
            dashboard/
                dashboard_view_dto.py        One view of the dashboard: its name, whether it exists (`found`: false for a view or an entry that is not there, with the reason in `message`) and...
            end_session/
                end_session_request_dto.py
                end_session_response_dto.py
            message/
                message_received_request_dto.py
                message_received_response_dto.py
            start_session/
                start_session_request_dto.py
                start_session_response_dto.py
            trace/
                trace_event_dto.py           One event of the trace of a message, as the client reads it: the message, its place in the order (`sequence`, 1, 2, 3 for a message), the milliseco...
                trace_events_dto.py          The events of a message after a sequence number: whether the message is kept at all (`found`), whether it has ended, the last sequence number it ha...
                trace_forgotten_dto.py       How many messages a deletion forgot.
                trace_list_dto.py            The kept messages, newest first.
                trace_summary_dto.py         One kept message in a list: its id, the session and the profile, when it began, whether it is `running` or `ended`, and how many events it has.
        outbound/
            configuration/
                configuration_overview_dto.py  The state of the configuration of the agent as the runtime holds it for the dashboard: the current version, when it was loaded, the files' fingerpr...
                configuration_snapshot_dto.py  One configuration of the agent as the runtime holds it to serve a message: its version, the configuration (profiles, flows, steps, model sets and p...
                mcp_server_summary_dto.py    An MCP server as the dashboard shows it: its name, how it is reached, **the host name only**, which of its tools may be used (None: every tool it l...
                pack_configuration_dto.py    The configuration of ONE pack as the runtime holds it (ADR-025): the profiles, flows, steps and model sets of that pack with their names local to i...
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
                configuration_overview_mapper.py  The state of the configuration of the engine as the runtime holds it for the dashboard.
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
            dashboard_reader_port.py         What the client calls to read what the service is configured with and has running (the dashboard routes, only when the dashboard switch is on): one...
            session_port.py                  What the HTTP layer calls: the three operations of a session and whether the service can attempt a message.
            trace_reader_port.py             What the client calls to read the traces (the trace routes, only when the traces switch is on): the kept messages, the events of one after a sequen...
        outbound/
            activity_port.py                 What the runtime tells whoever counts what the service has been doing, for the dashboard (ADR-023): a session began or ended and a message finished...
            activity_store_port.py           What the dashboard reads of what the service has been doing: the counters of each session that is open and the usage totals since start.
            clock_port.py                    Time, and the wait, as the runtime needs them.
            configuration_overview_port.py   What the runtime asks the engine about the state of its configuration, for the dashboard: when it was loaded, which versions are kept and how many...
            configuration_port.py            What the runtime asks the engine for the configuration of the agent: the current snapshot, and a way to keep one while a run or a pause refers to it.
            definitions_port.py              What the runtime asks of the engine to change what the agent is made of while it runs: add or replace a definition, remove one, read one, list a kind.
            ids_port.py                      Makes the ids the runtime hands out, so a test can know them.
            message_trace_port.py            The trace of ONE message, as the code that runs it sees it: it says whether anybody records (`active`: build an event's data only when it is true)...
            model_call_observer_port.py      What the code that asks a model tells whoever watches the call (the trace, ADR-023): a try that failed and will be repeated, and a fallback model t...
            model_port.py                    What the runtime asks of the engine to call a model: ONE call to ONE named model.
            open_sessions_port.py            What the dashboard asks of whoever holds the sessions: which ones are open, as plain data (the id, the user name and the name of the session, wheth...
            prices_port.py                   What the models the service knows cost (USD per 1M tokens), as the runtime reads them for the metrics of a message: read again on every message, be...
            random_port.py                   Where the randomness of the runtime comes from (the arm gestures).
            resource_port.py                 The files that ship with the project that the runtime reads (the system prompt files), by a path relative to the project root written with `/`.
            settings_port.py                 The settings the runtime reads.
            tools_port.py                    What the runtime asks of the engine about tools: which tools each server offers and a way to call one inside a scope.
            trace_port.py                    Where the trace of a message begins (ADR-023): the runtime asks for the trace of one message and writes its events into it.
            trace_store_port.py              What the runtime reads back of the traces it kept: the messages, the events of one of them after a sequence number, a wait for new events and the d...
            usage_port.py                    What the runtime hands to the engine to record usage: one LLM call and one tool call of a message.
    runtime/
        configuration/
            configuration_admin_service.py   The admin door of the runtime: it forwards each request to the engine (the definitions and the reload) and gives the answer with the error code the...
        dashboard/
            dashboard_service.py             What the dashboard shows (ADR-023, T-13.6): everything the service is configured with and has running, read-only and as plain JSON-ready data, one...
            helpers/
                declaration_views.py
                mcp_views.py
                model_views.py
                prompt_views.py
                schema_views.py
                system_views.py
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
            registry_sessions.py             The sessions that are open as the dashboard may see them: it reads the registry and gives plain data (the id, the user name, the name of the sessio...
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
        trace/
            flow_trace.py                    The trace of ONE message as the code that runs it uses it: the step and the attempt that are running (so an event of a model call or a tool call kn...
            redacting_message_trace.py       The trace of one message with the secrets taken out of every event before it reaches the store (so a secret is never stored).
            redacting_trace.py               The trace with the secrets taken out: every message it begins redacts its events (`redact_data`) before the store keeps them.
            silent_message_trace.py          The trace of a message when nobody records: it is never active and keeps nothing.
            trace_event_type.py              The closed list of the types of event of the trace of a message (PR-007 section 2.5).
            trace_reader_service.py          What the client reads of the traces: it asks the store and gives the answers as the client's own plain data.
            tracing_model_observer.py        Writes into the trace what happens inside ONE model call: a try that failed and will be repeated, and a fallback model that was tried.
            tracing_tools.py                 The tools port of a step with its calls written into the trace: the tool, its arguments and, when it ends, its full answer, how it ended, how many...
            helpers/
                diff_state.py
                message_events.py
                plain_state.py
                redact_data.py
    selector/
        configuration_selector.py            Gives a message what it needs from a configuration snapshot of the engine: which profile it may run (`ProfileGate`) and the runner of that profile'...
        flow_builder.py                      Builds, for ONE message, the runner of the flow a profile runs: the models of the profile for each step, the tools each step may use (every level t...
        profile_gate.py                      Which profile a request may run: the one it names, or `default` when it names none (no token needed), if its token is right (`decide_access` of the...
        state_inputs.py                      What a new run starts with besides the user's message: the fields the profile fills itself (`initial_state` of its file, Q13-7 A: it was checked an...
        step_builder.py                      A domain `Step` turned into what a flow runs.
        tool_scopes.py                       The tools a step of a flow may use for one profile (PR-005 section 5, T-05.13): those that EVERY level that is set allows.
        helpers/
            pack_view.py
session_runtime/infrastructure/
    inbound/
        client_link/
            client_link_handler.py           Declares the doors of the session runtime the client calls: the session door, the admin door only when the admin routes are on, the trace door only...
            helpers/
                require_type.py              Refuses a call to a door of the session runtime that was not given the request object of its operation.
            routes/
                configuration_admin_adapter.py  The door the client calls to change the definitions of the agent while it runs.
                dashboard_adapter.py         The door the client calls to read the dashboard views (only when the dashboard switch is on).
                session_adapter.py           The door the client calls to start a session, end it, send it a message and know whether the service can attempt one.
                trace_adapter.py             The door the client calls to read the traces (only when the traces switch is on).
    outbound/
        dashboard/
            memory_activity.py               What the service has been doing, in memory and lost on restart, for the dashboard (ADR-023): per open session when it began, how many messages, whi...
        engine_link/
            clock_adapter.py                 The runtime's clock, asked of the engine's platform door.
            configuration_adapter.py         The runtime's configuration port, answered by the engine's configuration door: it asks and maps the snapshot.
            configuration_overview_adapter.py  The runtime's overview port, answered by the engine's configuration door: it asks the description and maps it.
            definitions_adapter.py           The runtime's definitions port, answered by the engine's definitions door: it maps the call and the answer and holds no other logic.
            ids_adapter.py                   The ids of the runtime, asked of the engine's platform door.
            model_adapter.py                 The runtime's model port, answered by the engine's model door: it maps the request, makes the one call and maps the answer.
            pack_resource_adapter.py         The project files as ONE pack sees them (ADR-025): every path is read from the folder of the pack, through the engine's platform door, so a step of...
            prices_adapter.py                The prices of the models, asked of the engine's platform door on every call.
            random_adapter.py                The randomness of the runtime, asked of the engine's platform door.
            resource_adapter.py              The project files the runtime reads, asked of the engine's platform door.
            settings_adapter.py              The settings of the runtime, asked of the engine's platform door and given as the runtime's own plain data, read again on every call.
            tools_adapter.py                 The runtime's tools port, answered by the engine's tools door: it maps the call (with the limits of its scope), calls the door and maps the answer.
            usage_adapter.py                 The runtime's usage port, answered by the engine's usage door.
        trace/
            memory_message_trace.py          The trace of one message kept in memory: every event goes into its record.
            memory_trace_store.py            The traces of the last messages, in memory and lost on restart (ADR-023): at most `max_messages` messages (the oldest is dropped) and at most `max_...
            no_trace.py                      The trace when the traces switch is off: no store, no lock, no copy of any data.
            trace_record.py                  The kept events of ONE message and its bounds.
            helpers/
                cut_data.py
```
<!-- layers:end session_runtime -->
