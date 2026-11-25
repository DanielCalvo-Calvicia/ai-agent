# The domain layer (`domain/`)

**Built in epic T-09 (2026-11-16 to 2026-11-17), [ADR-020](../decisions/ADR-020-domain-base-objects.md).** The domain is written from scratch; the previous one is in `old/domain/` (read, never edited or imported). The service runs on it since epic T-10 ([application.md](application.md), [architecture.md](architecture.md)). This file describes what exists: **197 modules under `domain/`, 1992 tests under `tests/domain/`** (T-10.20 added `ToolAnswer`, `FlowState.items_to_ask` and `take_inputs`, `Movement.from_model_item`, `Request.for_step`).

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

Generated by `python scripts/describe_layers.py --write` from the files (the sentence is the first of the docstring of each file); `tests/scripts/test_describe_layers.py` fails when it drifts. Do not edit between the markers.

<!-- layers:begin domain -->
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
```
<!-- layers:end domain -->

## The guard tests

`python -m pytest tests/domain` runs everything (about 10 s). Four tests keep the layout true and run on the real `domain/`:

| Test | Fails when |
|---|---|
| `test_layers.py` | an object imports one it is not allowed to, or `operations` is imported by an object |
| `test_shape.py` | a folder lacks `__init__.py` or a required section, a root file is not named after its folder, a file has two public classes, a name is on the list of generic names |
| `test_schema.py` | `llm/response` and `llm/_shared/intent` do not have exactly one value object per property of `full.schema.json` |
| `test_purity.py` | the domain imports `os`, `time`, `logging`, `random` (except `build_gesture`), a network or process module, or calls `open`, `print`, `input`, `exec`, `eval` |

Each object has its own tests under `tests/domain/<object>/`; the data-folder contract tests are in them.

## Not here

The runtime that builds and runs the declarations (`FlowRunner`, `ProfileRunner`, `StepCaller`, `AnswerChecker`, the tool caller...), the readers of variables and files, the sleeps and retries of a call, the session registry and the id generators, the service, the ports, the DTOs, the mappers and the adapters are `application/`, `infrastructure/` and `composition_root/` (epic T-10): [application.md](application.md).
