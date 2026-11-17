# The domain layer (`domain/`)

**Built in epic T-09 (2026-11-16 to 2026-11-17), [ADR-020](../decisions/ADR-020-domain-base-objects.md).** The domain is written from scratch; the previous one is in `old/domain/` (read, never edited or imported). **Nothing runs yet:** `application/`, `infrastructure/` and `composition_root/` are written again in a later epic, so the rest of the documents (`architecture.md`, `api.md`...) still describe the code in `old/`. This file describes what exists: **218 modules under `domain/`, 1972 tests under `tests/domain/`.**

The plan it was built from, with the decisions and the differences found on the way, is [domain-layout.md](../tasks/T-09_domain-base-objects/domain-layout.md) and the task files of the epic.

## Rules

- One file, one reason to change. Constants, errors, rules and data never share a file; one public class per file (the only exception is the catalog of known models).
- A base object is `domain/base_objects/<object>/`: its **root file is named after the folder** (`profile/profile.py`), plus `value_objects/` and `entities/` (both always; an empty one holds only its `__init__.py`) and, when it has them, `helpers/` (pure functions of that object) and `errors/`. The objects of `llm/` follow the same shape (`<object>/<object>.py` plus `value_objects/`).
- **The domain is data and pure rules.** `Flow`, `Step` and `Profile` are *declarations*: they hold names, lists and limits and run nothing. No file, variable, logging, clock or sleep in the domain; a rule that needs randomness takes the generator as an argument.
- An object may have `to_dict` and `from_dict` for its own fields; reading the JSON files stays outside.
- A rule that needs more than one object goes to `operations/`; a class that mixed responsibilities is split by responsibility.
- **The data folders are a contract** (`config/`, `flows/`, `profiles/`, `step_defs/`, `model_sets/`, `mcps/`, `schema/`): their format does not change, and the tests load every real file into its typed object and write it back exactly as it is.
- **The value objects check sensible values**, not only the schema (a primary intent is one of the schema's six, an email has the shape `name@domain`, a token count is not negative, a profile name is lower case...). The rules that are stricter than the old code are listed in each task file of T-09 and in [T-09.12](../tasks/T-09_domain-base-objects/T-09.12_verification.md).
- Personal data and the user's words live in `User`, `Username`, `Email`, `HistoryEntry`, `Session` and `Pause`: no log line, metric or span holds them ([security.md](../security/security.md)).

## Layers

Dependencies go one way. The table is read from `tests/domain/layout_rules.py` when this file is made, and the test that checks it (`tests/domain/test_layers.py`) fails on any import it does not allow.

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

What a model answers, with one value object per property of `schema/response/general/full.schema.json` (a test checks it): `Response`, `Intent` parts, `UserGoal`, `TaskCategory`, `Action`, `NextStep`, `MissingInformation`, `Constraints`, `SafetyAndValidation`, `McpRouting`; `helpers/` builds a `Response` from a model's JSON (`from_model_json`) and strips stray markup.

### `prompt`

A prompt as data: `Prompt`, `PromptRef` (a file under `prompts/` or inline text), `PromptOverride` (replace and append, per profile and step), `SchemaRef`, and `apply_override`.

### `movement`

The arms: `Movement`, `Arm`, `Direction`, `Emotion`, `Intensity`, `MovementLimits`, `SpeechRate`, `Gesture` and `speech_seconds`. A `Movement` does not check itself on purpose: the rule that refuses a bad one is `operations/movement`, and it must see the bad value to answer in words.

### `user`

Who talks to the robot: `User`, `Username`, `Email` (and its shape check). Personal data.

### `model_set`

Which models answer which step: `ModelSet` (a `default` and one ordered `FallbackList` per step), `ModelChoice` (a list or a set name, as a flow or profile writes it), `ModelPrice`, `PriceList`, `ModelSetName`.

### `mcp`

The tools: `McpServer` (all three transports and the job protocol as a name), `ToolLimit` and `ToolScope` (what a level allows and what a step may use), `ToolCallRecord`, `ToolWaitBudget`, `ToolFailures`, `DirectCall` and the helpers of the fast tool path.

### `step`

A `Step` is the declaration of one `step_defs/<name>.json`: kind (`llm`, `llm_per_action`, `code`), reads and writes, prompt, default models, intent, answer pieces. It runs nothing.

### `flow`

A `Flow` is the declaration of one `flows/<name>.json` (ordered `StepRef`s, hooks, `result_from`, tool limits, models). `FlowState` and its two subclasses are data only; each rule that used to be a method (load, confirm, pause rules, prompt text, reply, result, which state a flow starts with) is a function in `helpers/`. Also `PausedRun`, `FlowResult` and `Check` (the verdict on an answer to a question).

### `profile`

A `Profile` is the declaration of one `profiles/<name>.json`: a flow name or its own steps, models, tools, inputs, default return, step and flow changes. Around it: the token and profile hashes, `decide_access` (constant time), the checks of a request's inputs, `compute_profile_hash` (the old algorithm, byte for byte).

### `agent_configuration`

`AgentConfiguration` is the read-only registry of the configured service (profiles, flows, steps, model sets, step prompts) with an `AssemblyReport` of the problems found at start; `UnknownProfile` is its error.

### `session`

`Session` (user, `History`, `Pause`) and the rule that says what a message does to a waiting question, `resolve_pause`; `SessionMetrics` holds the records of a run. No id is made here: the application makes them.

## `operations/`

Each folder is one purpose; a function there is pure, takes its settings as arguments and imports no other `operations/` folder.

- **`assembly/`**: The checks that need more than one object (flows and steps, profiles and everything they name, data flow, tool names). They return an `AssemblyReport` and raise nothing; `raise_on_errors` is the strict mode.
- **`models/`**: `resolve_models`: flow step, then override, then flow, then profile, then the step's default; the whole list is replaced.
- **`prompting/`**: `build_system_prompt`: generic rules, capabilities, date, then the step's text with the profile's override.
- **`gesture/`**: `build_gesture`: random movements shaped by an emotion, about as long as the speech, every arm back where it started. The random generator is an argument.
- **`movement/`**: `refusal_for`: the limits applied to a sequence, a sentence to say or nothing.
- **`failure/`**: Classify an error, decide whether to retry, how long to wait, and the apology the user hears (a template, never the text of the error).
- **`metrics/`**: The cost of a call and the totals of a message by profile, flow, step, model or client.

## The tree

Read from the files on the day this document was made (the sentence is the first of the docstring of each file).

```
domain/
  base_objects/
      _shared/
          errors/
              config_error.py                    A file of the configuration cannot be used.
              domain_error.py                    The base of every exception the domain raises.
              invalid_value.py                   A value object was given a value it does not accept.
          value_objects/
              config_snapshot.py                 Everything the agent is made of, read once at start: one dictionary per kind of file, as the files are (raw on purpose).
              flag.py                            The base of the value objects that are one true-or-false (`Sensitive`, `Blocking`, `ReadyToExecute`...).
              loaded.py                          What one source gave for one kind of file: the files that could be read, and why the others could not.
              non_blank_text.py                  The base of the value objects that are one text that is never blank (`Summary`, `ActionId`, `ToolName`...).
              sha256_hex.py                      The base of the value objects that are a SHA-256 written in hex: exactly 64 characters, each one of `0-9a-f` (lower case).
              text_list.py                       The base of the value objects that are a list of texts (`Dependencies`, `RequiredInputs`, `RequiredServers`...).
              value_enum.py                      The base of the enums that are the fixed values of a schema property (`status`, `tone`, `action_type`...).
      agent_configuration/
          agent_configuration.py             Everything the configured service is made of, assembled once at start and then only read: the profiles that are fine, the flow files, the step decl...
          entities/
              assembly_report.py                 What was wrong when the agent was assembled: every problem found, by the file it is about (`ProblemKey`).
          errors/
              unknown_profile.py                 No profile of that name is configured, or it was disabled because of a problem.
          value_objects/
              problem_key.py                     What a problem of the configuration is about: a kind of file and the name of the file, written `<kind>/<name>` (`profiles/special`, `flows/fast`).
              problem_kind.py                    The kinds of file the configuration of the agent is made of; a problem is always about one of them.
      flow/
          flow.py                            The DECLARATION of a flow (a `flows/<name>.json`): the steps it runs in order, the rules of each place, the hooks for a run that asks the user, the...
          entities/
              expression_flow_state.py           The state of the expression flow: the exchange (`message` is what the user said, `reply` what the robot answers), the emotion found in it and the m...
              flow_result.py                     What a flow returns for a message: the reply for the user, the run that is still waiting for them (if any) and, for the movement and expression flo...
              flow_state.py                      What the steps of a flow read and write while ONE message travels through it.
              motion_flow_state.py               The state of the movement flow: everything of the shared state (the triage of `identification` filled it), plus the movement sequence.
              paused_run.py                      Everything needed to continue where a flow stopped to ask the user, without planning again: the state, the step that left the flow waiting, what wa...
          helpers/
              new_state.py                       The class of the state of a flow that runs these steps: the one of the first step that needs its own, else the shared one.
              pause_conditions.py                Whether the flow must stop after the step that just wrote `state` and ask the user, by the named condition of its `pause_if`.
              result_builders.py                 The final text the last writer left: conversation, special and fast.
              state_casts.py                     The movement flow's state.
              state_confirmation.py              The user agreed: nothing needs confirmation any more and the flow can go on.
              state_loading.py                   Takes every structured part of a step's response (the triage starts the state this way).
              state_pause_rules.py               True when next_step signals the flow must pause for the user (`awaiting_user_input` or `awaiting_confirmation`).
              state_prompt_text.py               The earlier turns as the steps are told them: `{"role", "content"}`, oldest first.
              state_reply.py                     The reply for the user: the expected outcome the last step wrote, with no stray markup (it is spoken aloud).
          value_objects/
              answer_check.py                    The verdict on a reply to a question the assistant asked: what it is, the answer it holds (for `answered`) and what to say when it is not one.
              check_verdict.py                   What the next message of the user is, when a run is waiting for an answer: the answer, a yes, a no, something that is not an answer, or a request t...
              flow_name.py                       The name of a flow: the name of its `flows/<name>.json` and the `flow` field of an answer (`identification`, `conversation`, `special`, `movement`,...
              hook_name.py                       The fixed list of names a flow file may use for what is not a step: `on_pause` (turn the missing inputs into a question) and `on_resume` (decide wh...
              pause_condition_name.py            The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a developer adds one here and in `pause_conditions`; a flow cannot in...
              pause_kind.py                      What a run that stopped asked the user: for information (`input`), or for a yes or a no before it runs something (`confirmation`).
              step_ref.py                        One entry of the `steps` of a flow file: which step runs at this place, and the rules of the place.
      llm/
          _shared/
              entities/
                  tokens_usage.py                    The tokens a provider says a response used: what was sent, what came back and the total.
              intent/
                  intent.py                          schema: intent.
                  value_objects/
                      confidence.py                      schema: intent.confidence.
                      primary_intent.py                  schema: intent.primary.
                      secondary_intents.py               schema: intent.secondary.
              value_objects/
                  call_details.py                    What went in and out of one LLM call, and what the user asked in the message it belongs to.
                  cost.py                            An amount in US dollars: a finite number, zero or more.
                  known_models.py                    The model ids the code knows, one enum per provider (the one file of the domain that holds several classes: test_shape).
                  provider.py                        The providers whose models the code knows.
                  request_record.py                  Immutable snapshot of a single LLM call: who asked, which step and model, the tokens, the cost.
                  selected_model.py                  One selected LLM model: immutable, comparable by value, hashable and aware of its provider.
                  supported_model.py                 The registry of supported providers and their model enums, by provider name.
                  token_count.py                     Accumulated token counts plus a request counter.
          request/
              request.py                         What is sent to a model in one LLM call (it was `Payload`): the model, the messages, the sampling, the format of the answer, the tools.
              max_tokens/
                  max_tokens.py                      The most tokens a model may write in an answer: a whole number of one or more (the old code also let a zero through, which no provider accepts).
              message/
                  message.py                         One chat message: who says it and what.
                  value_objects/
                      content.py                         The text of a message: not blank.
                      role.py                            Who says a message: the system (the rules), the user, the assistant (the model) or a tool (an answer of a tool).
              reasoning/
                  reasoning.py                       How much a model that can think is asked to think.
                  value_objects/
                      reasoning_effort.py                How hard a model that can think is asked to think.
              response_format/
                  response_format.py                 A structured answer: the model must answer with a JSON object that follows this schema.
                  value_objects/
                      json_schema.py                     The JSON schema a structured answer must follow: an object, kept as it was given.
                      schema_name.py                     The name the provider shows for the schema of a structured answer: not blank.
              temperature/
                  temperature.py                     How random a model's answer is: a number from 0 to 1 (both included), as the code already limited it.
              tool/
                  tool.py                            What the model is told about a tool: its name, what it does, the JSON schema of its arguments, and whether the server says it changes nothing.
                  value_objects/
                      read_only.py                       True when the server says the tool changes nothing (the MCP `readOnlyHint`).
                      tool_description.py                What a tool does, as shown to the model.
                      tool_name.py                       The name of a tool, as its server knows it: not blank.
                      tool_parameters.py                 The JSON schema of the arguments of a tool: an object (the server's own, kept as it came).
              top_p/
                  top_p.py                           The share of the likeliest words a model may choose from: a number from 0 to 1 (both included).
          response/
              response.py                        What one LLM call answered, one field per property of the schema (`schema/response/general/full.schema.json`).
              action/
                  action.py                          schema: $defs/action.
                  value_objects/
                      action_description.py              schema: action.description.
                      action_error.py                    schema: action.error.
                      action_id.py                       schema: action.id.
                      action_output.py                   schema: action.output.
                      action_type.py                     schema: action.action_type.
                      dependencies.py                    schema: action.dependencies.
                      mcp_context.py                     schema: action.mcp_context.
                      mcp_parameters.py                  schema: action.mcp_context.parameters.
                      mcp_server_id.py                   schema: action.mcp_context.server_id.
                      mcp_tool_name.py                   schema: action.mcp_context.tool_name.
                      required_inputs.py                 schema: action.required_inputs.
              constraints/
                  constraints.py                     schema: constraints.
                  value_objects/
                      language.py                        schema: constraints.language.
                      length.py                          schema: constraints.length.
                      output_format.py                   schema: constraints.format.
                      tone.py                            schema: constraints.tone.
              helpers/
                  from_model_json.py                 The tokens a provider reported.
                  strip_markup.py                    The text without stray tags, and without the blanks they leave.
              mcp_routing/
                  mcp_routing.py                     schema: mcp_routing.
                  value_objects/
                      required_servers.py                schema: mcp_routing.required_servers.
              missing_information/
                  missing_information.py             schema: missing_information[].
                  value_objects/
                      blocking.py                        schema: missing_information[].blocking.
                      missing_field.py                   schema: missing_information[].field.
                      why_needed.py                      schema: missing_information[].why_needed.
              next_step/
                  next_step.py                       schema: next_step.
                  value_objects/
                      blocking_reason.py                 schema: next_step.blocking_reason.
                      next_step_status.py                schema: next_step.status.
                      ready_to_execute.py                schema: next_step.ready_to_execute.
                      recommended_action.py              schema: next_step.recommended_action.
                      requested_user_input.py            schema: next_step.requested_user_input.
                      retry_action_id.py                 schema: next_step.retry_action_id.
              safety_and_validation/
                  safety_and_validation.py           schema: safety_and_validation.
                  value_objects/
                      requires_confirmation.py           schema: safety_and_validation.requires_confirmation.
                      sensitive.py                       schema: safety_and_validation.sensitive.
              task_category/
                  task_category.py                   schema: task_category.
                  value_objects/
                      task_complexity.py                 schema: task_category.complexity.
                      task_domain.py                     schema: task_category.domain.
                      task_type.py                       schema: task_category.type.
              user_goal/
                  user_goal.py                       schema: user_goal.
                  value_objects/
                      expected_outcome.py                schema: user_goal.expected_outcome.
                      summary.py                         schema: user_goal.summary.
      mcp/
          mcp.py                             An MCP server of `mcps/*.json`: how to reach it, which of its tools may be used, and how its jobs are followed (ADR-011, ADR-018).
          entities/
              tool_failures.py                   What one attempt of a step learned about its tool calls: did one end in a failure that asking again cannot fix, and which calls were made.
          helpers/
              action_outputs.py                  `base` plus the results of the actions this one needs (and of its subactions, when it has any).
              action_tree.py                     The subactions of an action as a flat list, in the order they were read; empty when it has none.
              confirmation_block.py              Marks every MCP tool-call action in the tree as failed with the confirmation-blocked message, subactions first.
              contract_shape.py                  Whether an answer already starts with the `key: value` lines of the tool contract, so no model has to clean it.
              direct_call_of.py                  The call code can make for this action, or None when a model has to run it: an action that is not a tool call, that needs the result of another act...
              read_only_check.py                 Why the fast path does not run a tool, or None when it may (ADR-019, T-08.4).
          value_objects/
              direct_call.py                     The call an action describes: the tool and its arguments, as the plan wrote them.
              job_settings.py                    How a server's job answers are followed (ADR-018): the protocol that finds the jobs in an answer, the tool that reads a job and the one that cancel...
              server_name.py                     The name of an MCP server: the key it has in its file of `mcps/`, and the name a profile and a plan use for it.
              tool_call_record.py                One tool call, as the metrics and the usage report see it: the tool, how it ended, how long it took and how many tries.
              tool_limit.py                      Which tools ONE level allows (a profile, a flow, a step: PR-005 section 5, T-05.13): whole servers and/or single tools.
              tool_outcome.py                    How a tool call ended.
              tool_scope.py                      The limits that apply to a step, one per level that is set.
              tool_wait_budget.py                How long the tool calls of one message may wait in total (the sum of their durations), and how much of it is spent.
              transport.py                       How an MCP server is reached: over the network by `sse` or `streamable_http` (they need a url), or as a program by `stdio` (it needs a command).
      model_set/
          model_set.py                       A named table of which models answer which step: `default` for the steps that say nothing, and one ordered list per step.
          entities/
              price_list.py                      The price of every model the service knows, by model id.
          helpers/
              check_model_set.py                 The model set of a file of `model_sets/`, or a ConfigError that names the file and says what is wrong with it: a list that is not a list or is empt...
          value_objects/
              fallback_list.py                   The models a step may use, in order: the first answers, the next ones replace it when it is out of capacity (ADR-014).
              model_choice.py                    What one level of a profile or a flow says about models (its `models`): an ordered list of model ids, or the name of a model set.
              model_price.py                     What a model costs, in US dollars per million tokens: one price for what is sent and one for what is written.
              model_set_name.py                  The name of a model set, as the file `model_sets/<name>.json` and a profile call it: not blank.
      movement/
          movement.py                        One arm movement of a sequence: which arm, how many degrees, and in which direction.
          entities/
              gesture.py                         The arm movements that go with a spoken reply, in order, each with the pause before it (`pause_seconds`).
          helpers/
              speech_seconds.py                  How long the robot takes to say `reply`, from its length (blanks at the ends do not count).
          value_objects/
              arm.py                             The arms the robot has.
              direction.py                       The two ways an arm turns.
              emotion.py                         The emotion a gesture expresses: the eight values of `schema/response/expression/emotion.schema.json`.
              intensity.py                       How strong an emotion is: a whole number from 1 (barely there) to 5 (very strong), the enum of `schema/response/expression/intensity.schema.json`.
              movement_limits.py                 How much the robot may be asked to move in one go.
              speech_rate.py                     How fast the robot talks, in characters per second: a finite number above zero.
      profile/
          profile.py                         The DECLARATION of a profile (a `profiles/<name>.json`): what a client asks for.
          errors/
              inputs_error.py                    The `inputs` of a request are missing or invalid.
              profile_mismatch.py                The run waiting for the user belongs to another flow than the one of the profile asked (the API answers PROFILE_MISMATCH).
          helpers/
              check_inputs.py                    The inputs of a request that the profile takes, without the internal ones.
              check_waiting_run.py               A run that asked the user a question is resumed by the next message of a profile that runs THE SAME flow (`dynamics` and `default` share one, so ei...
              compute_profile_hash.py            The SHA-256 of the canonical JSON of what the profile is made of, the same algorithm as the old `AssembledProfile.profile_hash`: - its own file wit...
              decide_access.py                   May a request that asked for `name` with `token` run `profile`? `profile` is what the registry has under that name: None for an unknown or a disabl...
              token_check.py                     The SHA-256, in hex, of the token a client sent.
          value_objects/
              access_decision.py                 Whether a request may run the profile it asked for: allowed (no reason), or refused with the reason that goes to the log.
              access_reason.py                   Why a request was refused a profile.
              default_return.py                  What the answer of a profile carries when the request does not say `return`: only the text to say (`text`, the default), or the whole `Response` of...
              flow_override.py                   What a profile changes about ONE flow (`flows.<flow>`): the models of the whole flow, the tools it may use, and the models of single steps of it (`...
              input_needs.py                     The fields of the state a client may hand to a profile in `inputs` (what an earlier profile already found, when the client chains them).
              profile_hash.py                    The SHA-256 of what a profile is made of (its file without the token hash and the `tested` note, the flow it runs, the model set it names and the t...
              profile_name.py                    The public name of a profile, what a client sends in `profile` and the name of its file: lower-case letters, digits and `_`, starting with a letter...
              profile_settings.py                The numbers a profile may set for itself: how many turns of history it keeps and how many MCP calls one message may make (`0` is no limit).
              step_override.py                   What a profile changes about ONE step in every flow it runs (`overrides.<step>`): its models, the tools it may use, and its prompt.
              tested_on.py                       The day of the last real run of a profile (`tested`, written as `YYYY-MM-DD` by `scripts/run_profile.py`).
              token_hash.py                      The SHA-256 of the token a client must send to use a profile (`token_sha256` of the file).
      prompt/
          prompt.py                          The text of a step's prompt and, when it is known, where it came from (a file under prompts/ or text written in a profile).
          helpers/
              apply_override.py                  The step's part of the system prompt with the override applied: replace first, then append.
          value_objects/
              prompt_override.py                 What a profile may do to the prompt of one step: replace the step's prompt text, add text after it, or both.
              prompt_ref.py                      Where a prompt text comes from: a file under prompts/ (`file`) or text written in the profile itself (`text`), never both.
              schema_ref.py                      A schema property a step uses: the file (relative to schema/response/) and the top-level key inside it.
      session/
          session.py                         One started session: who it belongs to, the last requests it remembers and, when a run stopped to ask the user something, the question it waits for.
          entities/
              history.py                         What a session remembers: one HistoryEntry per request, oldest first.
              pause.py                           A question a session is waiting an answer to: the run that stopped, the id of the question and the profile that asked it.
              session_metrics.py                 The records of the calls made while a session runs, in order: one RequestRecord per LLM call and one ToolCallRecord per MCP tool call.
          errors/
              session_not_found.py               No started session has that id (the service was restarted, or the id is wrong).
          helpers/
              history_messages.py                The remembered exchanges as the steps read them, oldest first: the message of the user, then the reply when there is one (a blank reply is not a me...
              resolve_pause.py                   What a message does to the question that is waiting (the rule of the old `SessionService._question`).
              run_response.py                    The structured Response a run ends with, or None when it has no `user_goal` (a run of plain code: the movement of a profile that got no classificat...
          value_objects/
              history_entry.py                   What a session remembers of ONE request: the words of the user, the reply that was sent and, when the run had one, the structured Response.
              history_limit.py                   How many REQUESTS a session remembers (not messages: a request with no reply is still one).
              pause_id.py                        The id of a question the service is waiting an answer to: the answer must carry it back, so a late or foreign answer is not taken for the right one.
              pause_refusal.py                   Why a message that carries a `pause_id` cannot answer the waiting question.
              pause_resolution.py                What a message does to the question that is waiting: it answers it (`run` is the run to resume), it throws it away (`discarded`), it is refused (`r...
              session_id.py                      The id of a started session, as the client holds it.
              session_name.py                    The name of the chat a session belongs to: it groups the messages of one chat in the cost tracker.
      step/
          step.py                            The DECLARATION of a step (a `step_defs/<name>.json`): what it is called, what runs it, what it reads from the state and writes back, and, for the...
          value_objects/
              answer_piece.py                    One part of the answer of an LLM step: the name it has in the answer and the property of `schema/response/` it is (a file and a key in it).
              answer_pieces.py                   What a step's answer is made of (`answer` of its declaration): pieces of `schema/response/` (and which of them are `required`), or one whole `schem...
              format_name.py                     The name of the format of a step's answer (`format_name`): the name the provider shows for the schema, and the one the scripted tests key on.
              function_name.py                   The NAME of a function the runtime provides: a code step's own function (`function`) or one of the slots of an LLM step (`functions`).
              state_field.py                     The NAME of a field of the state a flow carries (`message`, `actions`, `next_step`...): what a step reads and writes.
              step_functions.py                  The functions an LLM step names when a plain list of fields is not enough (`functions` of its declaration): `input` builds what the model is told,...
              step_group.py                      The family a step belongs to (`group` of its declaration): the flow it was written for, or `common` for what two flows share.
              step_id.py                         The number of a step (`legacy_id` of its declaration, the old phase number): a label that stays next to the name in failures and metrics.
              step_kind.py                       What runs a step: one call to a model (`llm`), one call to a model for each planned action (`llm_per_action`), or plain code with no model and no p...
              step_name.py                       The name of a step: the name of its `step_defs/<name>.json`, the one the flows, the profiles, the metrics and the model sets use.
              step_read.py                       One field a step reads: the state field, the key the model is told it under, and whether it may be missing (no step before has to write it).
      user/
          user.py                            Who is talking to the robot: a username and, when the client gave one, an email address.
          helpers/
              email_check.py                     Whether `text` has the shape of an email address: one "@", something before it and something after it, no blanks.
          value_objects/
              email.py                           The email address of a user, when the client gave one.
              username.py                        The name a user starts a session with.
  operations/
      assembly/
          check_data_flow.py                 The problems of the data flow of the flow a profile runs: every step reads only what is there when it runs, and the step the result comes from writ...
          check_profile_references.py        What a profile needs to work, checked against the flows, steps, model sets and tools it names.
          check_step_names.py                The checks that an object cannot make alone because it must know the steps (the objects of a lower layer do not): - **flows**: each step a flow lis...
          check_tool_names.py                The problems of the names in ONE `tools` limit (of a profile, a flow, a step or an override): an unknown server, an unknown tool, a bare tool name...
          raise_on_errors.py                 Strict mode (the tests, `scripts/check_agent.py`): the first problem of the report stops everything.
          runtime_steps.py                   RUNTIME_PROMPT_STEPS: the two prompts the runtime runs itself (they have models, no step file)
      failure/
          agent_failure.py                   A step could not be completed.
          apology.py                         The kind of a category given as a member or as text; anything that is not a kind is `unknown` (an apology must never fail).
          classify_failure.py                The category of an error, from what it is and, for HTTP errors, its status code.
          failure_kind.py                    The categories of what can go wrong in a message.
          retry_rules.py                     The provider is out of capacity or unreachable for now (429, any 5xx, a timeout, no connection): another model may answer.
      gesture/
          build_gesture.py                   The shape of the randomness of one emotion (ranges, not recipes).
          gesture_seconds.py                 movement_seconds and gesture_seconds: how long the motor and a gesture take
      metrics/
          cost_of_call.py                    The tokens billed as output: the answered ones plus the hidden thinking.
          message_cost.py                    The cost in US dollars of the calls that have a price; None when no call has one (not zero: unknown).
          total_by.py                        The tokens of the records grouped by any of RECORD_KEYS (`total_by(records, "profile", "model")`).
      models/
          resolve_models.py                  The places a profile may name models for a step, from the most specific to the least.
      movement/
          refusal_texts.py                   the sentences of every refusal of a movement sequence
          refuse_movements.py                Why the sequence cannot be done (a sentence to say), or None when every movement and the whole sequence are fine.
      prompting/
          build_system_prompt.py             The SYSTEM message of a step: the generic rules that apply to every step, what the robot can and cannot do, the current date and time, and then the...
```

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

The runtime that builds and runs the declarations (`PhaseRunner`, `Pipeline`, `ProfileRunner`, `AnswerChecker`, `ToolCaller`...), the readers of variables and files, the sleeps and retries of a call, the sessions store and the id generators, the service, the ports, the DTOs, the mappers, the adapters. They are the `application/` and `infrastructure/` redesign that follows (not planned yet).
