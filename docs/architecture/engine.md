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
                packed_assembly.py           What assembling the packs gives (ADR-025): the assembly of each pack on its own, with the names local to it, the declaration of each pack, and ever...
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
                    message_end.py           How ONE message ended: its outcome, its final reply and every call it made, so a reporter can close the run of the message with the totals.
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
        pack/
            pack.py                          The DECLARATION of a pack (a folder of `packs/`, or a package): its name, the environment variables it needs and the names of its profiles.
            value_objects/
                local_profile_name.py        The name of a profile inside its pack (`chat` in `default-chat`): lower-case letters, digits and `_`, starting with a letter or a digit.
                pack_listing.py              The packs a source found and why it could not use the others: the declaration of each good pack by its name, and for each folder or rule that faile...
                pack_name.py                 The name of a pack, the folder of `packs/` it lives in: lower-case letters, digits and `_`, starting with a letter or a digit.
                required_env.py              The names of the environment variables a pack needs (`requires_env` of its `pack.json`), never their values.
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
                profile_name.py              The public name of a profile, what a client sends in `profile` and the name of its file: lower-case letters, digits, `_` and `-`, starting with a l...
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
        pack_assembler.py                    Assembles every pack on its own (ADR-025), with the same checks as the assembly of the whole agent: its files are read through its own source and i...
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
        pack_catalog_view.py                 The catalog of snapshots as ONE pack sees it: `current()` answers the version of the snapshot and the assembly of that pack.
        pack_snapshot_view.py                What the definitions service of ONE pack reads of the current snapshot: its version and the assembly of that pack (its names are local to it).
        packed_definitions_service.py        The definitions door when the agent is made of packs (ADR-025): the pack is part of the address of a definition.
        reload_outcome.py                    What a reload came to: its status, the version that is current after it, what changed (when it swapped), why it was refused (the names of the files...
        reload_status.py                     How a reload ended: `SWAPPED` (a new snapshot is current), `UNCHANGED` (the files gave the same agent: nothing swapped) or `REFUSED` (the files can...
        helpers/
            dependents_of.py
    dtos/
        inbound/
            configuration/
                configuration_description_dto.py  What the engine says about its current configuration: the version, the fingerprint of the files it was read from and the names of what can run, plu...
                configuration_snapshot_dto.py  One configuration of the agent as the runtime reads it to serve a message: its version, the fingerprint of the files it came from, the configuratio...
                mcp_server_description_dto.py  What the engine says about an MCP server it can use: its name, how it is reached (`transport`), **the host name only** (no path, no query, no user...
                pack_configuration_dto.py    The configuration of ONE pack as the runtime reads it to serve a message to one of its profiles (ADR-025): the profiles, flows, steps and model set...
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
            packs.py                         What an adapter that finds the packs exchanges with the application.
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
            pack_source_port.py              The packs the agent is made of (ADR-025): each one is a self-contained folder with the layout of `resources/`, read through its own `ConfigSourcePo...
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
            installed_pack_finder.py         Finds the packs installed as pip packages (ADR-025, T-15.10): every entry point of the group `ai_agent.packs` is one pack.
            pack_config_source.py            Finds the packs in a folder (`packs/`, or the one `AI_AGENT_PACKS_DIR` names): every subfolder is a pack whose name is the folder's, with the layou...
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
            telemetry_langfuse.py            Reports the runs, the model calls and the tool calls of every message through the telemetry library; it never raises.
```
<!-- layers:end engine -->
