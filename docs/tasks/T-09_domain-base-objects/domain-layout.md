# The domain layout (T-09)

**Built on 2026-11-16 and 2026-11-17 (T-09.1 to T-09.9); this file is the plan, kept with the differences each task found, and [docs/architecture/domain.md](../../architecture/domain.md) is the description of what exists.** It was written from scratch with `old/` as the reference ([Q12](../../setup/questionnaires/Q12_domain-base-objects.md), [T-09.1](T-09.1_decisions.md)). This was the target of epic [T-09](T-09_domain-base-objects.md); [ADR-020](../../decisions/ADR-020-domain-base-objects.md) gives the reasons. Do not read it as the present layout: where a task file says it differs (and it says so in its *Result*), the task file is right, and `domain.md` is read from the real files.

## Rules

> **2026-11-17, after T-09.12:** `entities/` is optional (only `value_objects/` must exist, even empty): where this file says both always exist, read "`value_objects/` always, `entities/` when the object has entities". Also: where this plan lists a file under `helpers/` that works on one object (`state_loading`, `state_confirmation`, `state_pause_rules`, `state_prompt_text`, `state_reply`, `state_casts`, `pause_conditions`, `from_model_json`, `action_tree`, `confirmation_block`, `direct_call_of`, `check_model_set`, `speech_seconds`, `check_inputs`, `check_waiting_run`, `compute_profile_hash`, `token_check`, `apply_override`, `history_messages`, `resolve_pause`, `run_response`, `email_check`), that function is now a method of the object (see ADR-020, last bullet of *What was built*). `domain.md` lists what exists.

- One file, one reason to change. Constants, errors, rules and data never share a file.
- A base object is `domain/base_objects/<object>/`: its **root file is named after the folder** (`profile/profile.py`), plus `value_objects/` and `entities/` (both always; an empty one holds only its `__init__.py`) and, when it has them, `helpers/` (pure functions of that object) and `errors/`. Every object of `llm/response/` and of `llm/request/` follows the same shape (`<object>/<object>.py` + `value_objects/`), the single-value ones too.
- `operations/` holds the pure rules that need more than one base object.
- The domain has no I/O, no variable, no logging, no sleep.
- Package names use underscores. Each object's `__init__.py` re-exports its root class.

## Layers and allowed imports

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

| Object | May import |
|---|---|
| `_shared` | nothing |
| `llm/_shared`, `prompt`, `movement`, `user` | `_shared` |
| `llm/request`, `llm/response` | `llm/_shared`, `_shared` |
| `model_set` | `llm/_shared`, `_shared` |
| `mcp` | `llm` (all), `_shared` |
| `step` | `prompt`, `model_set`, `mcp`, `llm/_shared`, `_shared` |
| `flow` | `step`, `mcp`, `model_set`, `movement`, `llm`, `_shared` |
| `profile` | `flow`, `step`, `prompt`, `model_set`, `mcp`, `_shared` |
| `agent_configuration` | `profile`, `flow`, `step`, `prompt`, `model_set`, `_shared` |
| `session` | `user`, `profile`, `flow`, `mcp`, `llm`, `movement`, `_shared` |
| `operations` | any base object. Nothing imports `operations` |

## The tree

```
domain/
├── base_objects/
│   │
│   ├── _shared/                                              # L0: imports nothing
│   │   ├── value_objects/
│   │   │   ├── loaded.py                                     # Loaded: files one source could read (name -> dict) and why the others failed
│   │   │   ├── config_snapshot.py                            # ConfigSnapshot: every config file at start-up, as raw dicts
│   │   │   ├── value_enum.py                                 # ValueEnum: base of the enums that are the values of a schema property (of(): the member or InvalidValue)
│   │   │   ├── non_blank_text.py                             # NonBlankText: base of the value objects that are one text, never blank
│   │   │   ├── flag.py                                       # Flag: base of the value objects that are one true-or-false (a real bool)
│   │   │   ├── sha256_hex.py                                 # Sha256Hex: base of the hash values (TokenHash, ProfileHash): 64 lower-case hex characters
│   │   │   └── text_list.py                                  # TextList: base of the value objects that are a list of non-blank texts
│   │   ├── entities/
│   │   └── errors/
│   │       ├── domain_error.py                               # DomainError: base of every domain exception
│   │       ├── invalid_value.py                              # InvalidValue: a value object was given a value it does not accept (also a ValueError)
│   │       └── config_error.py                               # ConfigError: a configuration file is wrong (names file and problem)
│   │
│   ├── user/                                                 # L1: imports _shared
│   │   ├── user.py                                           # User: who is talking to the robot (username, optional email)
│   │   ├── value_objects/
│   │   │   ├── username.py                                   # Username: required, not blank
│   │   │   └── email.py                                      # Email: optional; personal data, never logged
│   │   ├── entities/
│   │   └── helpers/
│   │       └── email_check.py                                # is a string a plausible email address
│   │
│   ├── llm/
│   │   │
│   │   ├── _shared/                                          # L1: imports _shared
│   │   │   ├── intent/                                       # schema: intent {primary, secondary, confidence}
│   │   │   │   ├── intent.py                                 # Intent: what the user is trying to do (request and response both carry it)
│   │   │   │   └── value_objects/
│   │   │   │       ├── primary_intent.py                     # intent.primary, enum: information_request, task_execution, content_generation,
│   │   │   │       │                                         #   decision_support, clarification_request, system_operation
│   │   │   │       ├── secondary_intents.py                  # intent.secondary: list of strings
│   │   │   │       └── confidence.py                         # intent.confidence: number from 0 to 1 (the schema's minimum and maximum)
│   │   │   ├── value_objects/
│   │   │   │   ├── selected_model.py                         # SelectedModel: provider + model id
│   │   │   │   ├── supported_model.py                        # SupportedModel: the union of every provider's known ids
│   │   │   │   ├── known_models.py                           # OpenAIModels, GoogleModels, AnthropicModels...: the ids the code knows
│   │   │   │   ├── provider.py                               # Provider: google, anthropic, openai, ollama...
│   │   │   │   ├── token_count.py                            # TokenCount: input, output, total
│   │   │   │   ├── call_details.py                           # CallDetails: model, step, profile, flow, duration of one call
│   │   │   │   ├── request_record.py                         # RequestRecord: one metrics record per LLM call
│   │   │   │   └── cost.py                                   # CostUsd
│   │   │   └── entities/
│   │   │       └── tokens_usage.py                           # TokensUsage: what a response says it used
│   │   │
│   │   ├── request/                                          # L2: imports llm/_shared
│   │   │   ├── request.py                                    # Request (Payload in old/): intent, model, system prompt, message, sampling, format, tools
│   │   │   ├── message/
│   │   │   │   ├── message.py                                # Message: one chat message
│   │   │   │   └── value_objects/
│   │   │   │       ├── role.py                               # Role: system, user, assistant, tool
│   │   │   │       └── content.py                            # Content: the text of the message
│   │   │   ├── tool/
│   │   │   │   ├── tool.py                                   # ToolDefinition: what the model is told about a tool (to_openai_dict)
│   │   │   │   └── value_objects/
│   │   │   │       ├── tool_name.py                          # name of the tool
│   │   │   │       ├── tool_description.py                   # description shown to the model
│   │   │   │       ├── tool_parameters.py                    # JSON schema of the tool's parameters
│   │   │   │       └── read_only.py                          # the server says the tool changes nothing (MCP readOnlyHint)
│   │   │   ├── reasoning/
│   │   │   │   ├── reasoning.py                              # ReasoningConfig: reasoning settings of a call
│   │   │   │   └── value_objects/
│   │   │   │       └── reasoning_effort.py                   # ReasoningEffort: low, medium, high
│   │   │   ├── response_format/
│   │   │   │   ├── response_format.py                        # ResponseFormat: a structured answer, a name and a JSON schema (a call with none answers in plain text)
│   │   │   │   └── value_objects/
│   │   │   │       ├── schema_name.py                        # the name the provider shows for the schema
│   │   │   │       └── json_schema.py                        # the schema a structured answer must follow
│   │   │   ├── temperature/
│   │   │   │   ├── temperature.py                             # Temperature: 0 to 1
│   │   │   │   └── value_objects/                          # empty (Q12-6): only its __init__.py
│   │   │   ├── top_p/
│   │   │   │   ├── top_p.py                                   # TopP: 0 to 1
│   │   │   │   └── value_objects/                          # empty (Q12-6): only its __init__.py
│   │   │   └── max_tokens/
│   │   │       ├── max_tokens.py                              # MaxTokens: a whole number of one or more
│   │   │       └── value_objects/                          # empty (Q12-6): only its __init__.py
│   │   │
│   │   └── response/                                         # L2: imports llm/_shared
│   │       ├── response.py                                   # Response: the root; one field per schema property below, in schema order
│   │       ├── helpers/
│   │       │   ├── from_model_json.py                        # build a Response from the model's JSON (pure part of response_mapper)
│   │       │   └── strip_markup.py                           # removes tags a model leaks into spoken text
│   │       │
│   │       ├── user_goal/                                    # schema: user_goal {summary, expected_outcome}
│   │       │   ├── user_goal.py                              # UserGoal: what the user wants and the reply to give
│   │       │   └── value_objects/
│   │       │       ├── summary.py                            # user_goal.summary: the goal in one line
│   │       │       └── expected_outcome.py                   # user_goal.expected_outcome: the final text said to the user
│   │       │
│   │       ├── task_category/                                # schema: task_category {domain, type, complexity}
│   │       │   ├── task_category.py                          # TaskCategory: how the triage classifies the request
│   │       │   └── value_objects/
│   │       │       ├── task_domain.py                        # .domain, enum: software, data, writing, design, research, operations,
│   │       │       │                                         #   communication, system, movement
│   │       │       ├── task_type.py                          # .type, enum: analysis, design, generation, modification, validation,
│   │       │       │                                         #   classification, orchestration
│   │       │       └── task_complexity.py                    # .complexity, enum: low, medium, high
│   │       │
│   │       ├── action/                                       # schema: $defs/action; actions is a list of them
│   │       │   ├── action.py                                 # Action: one thing the plan does; holds `subactions` (a list of Action)
│   │       │   └── value_objects/
│   │       │       ├── action_id.py                          # .id: string
│   │       │       ├── action_description.py                 # .description: what the action does, in words
│   │       │       ├── action_type.py                        # .action_type, enum: analysis, generation, transformation, decision,
│   │       │       │                                         #   retrieval, clarification, mcp_tool_call (+ MCP_ACTION_TYPE, the one copy)
│   │       │       ├── dependencies.py                       # .dependencies: the action ids this action waits for
│   │       │       ├── required_inputs.py                    # .required_inputs: inputs needed before it can run
│   │       │       ├── mcp_context.py                        # .mcp_context: the server, tool and parameters of a tool call
│   │       │       ├── mcp_server_id.py                      # .mcp_context.server_id
│   │       │       ├── mcp_tool_name.py                      # .mcp_context.tool_name
│   │       │       ├── mcp_parameters.py                     # .mcp_context.parameters: object
│   │       │       ├── action_output.py                      # .output: what the action produced
│   │       │       └── action_error.py                       # .error: what went wrong in the action
│   │       │
│   │       ├── missing_information/                          # schema: missing_information[] {field, why_needed, blocking}
│   │       │   ├── missing_information.py                    # MissingInformation: ONE item (Response holds the list)
│   │       │   └── value_objects/
│   │       │       ├── missing_field.py                      # .field: the name of the missing field
│   │       │       ├── why_needed.py                         # .why_needed: why it is needed
│   │       │       └── blocking.py                           # .blocking: boolean, does it block the plan
│   │       │
│   │       ├── constraints/                                  # schema: constraints {format, language, tone, length}
│   │       │   ├── constraints.py                            # Constraints: what the user asked of the answer
│   │       │   └── value_objects/
│   │       │       ├── output_format.py                      # .format, enum: json, markdown, plain_text, code, table
│   │       │       ├── language.py                           # .language: string
│   │       │       ├── tone.py                               # .tone, enum: formal, neutral, casual, technical
│   │       │       └── length.py                             # .length, enum: short, medium, long
│   │       │
│   │       ├── safety_and_validation/                        # schema: safety_and_validation {sensitive, requires_confirmation}
│   │       │   ├── safety_and_validation.py                  # SafetyAndValidation: safety verdict of the plan
│   │       │   └── value_objects/
│   │       │       ├── sensitive.py                          # .sensitive: boolean, touches sensitive data
│   │       │       └── requires_confirmation.py              # .requires_confirmation: boolean, the user must agree first
│   │       │
│   │       ├── next_step/                                    # schema: next_step (the schema folder is called next_steps)
│   │       │   ├── next_step.py                              # NextStep: the control flow of the run
│   │       │   └── value_objects/
│   │       │       ├── ready_to_execute.py                   # .ready_to_execute: boolean
│   │       │       ├── next_step_status.py                   # .status, enum: proceed, awaiting_user_input, awaiting_confirmation,
│   │       │       │                                         #   retry, error, complete
│   │       │       ├── recommended_action.py                 # .recommended_action: what to do next, in words
│   │       │       ├── blocking_reason.py                    # .blocking_reason: why the run cannot go on
│   │       │       ├── requested_user_input.py               # .requested_user_input: list of what to ask the user
│   │       │       └── retry_action_id.py                    # .retry_action_id: the action to run again
│   │       │
│   │       └── mcp_routing/                                  # schema: mcp_routing {required_servers}
│   │           ├── mcp_routing.py                            # MCPRouting: which servers the request needs
│   │           └── value_objects/
│   │               └── required_servers.py                   # .required_servers: list, enum items: filesystem, system_internal
│   │
│   ├── prompt/                                               # L1: imports _shared
│   │   ├── prompt.py                                         # Prompt: the text of a step's prompt and where it came from
│   │   ├── value_objects/
│   │   │   ├── prompt_ref.py                                 # PromptRef: a file under prompts/ or inline text (from_dict / to_dict)
│   │   │   ├── prompt_override.py                            # PromptOverride: append or replace, per profile and step
│   │   │   └── schema_ref.py                                 # SchemaRef: which response schema a step uses
│   │   ├── entities/
│   │   └── helpers/
│   │       └── apply_override.py                             # prompt + override -> prompt (generic rules stay in front)
│   │
│   ├── movement/                                             # L1: imports _shared
│   │   ├── movement.py                                       # Movement: arm, direction, degrees
│   │   ├── value_objects/
│   │   │   ├── arm.py                                        # ARMS: the arms that exist
│   │   │   ├── direction.py                                  # DIRECTIONS: the directions an arm can go
│   │   │   ├── emotion.py                                    # Emotion: the eight emotions the emotion reader may name; DEFAULT_EMOTION (calm)
│   │   │   ├── intensity.py                                  # Intensity: 1 to 5; DEFAULT_INTENSITY (3)
│   │   │   ├── movement_limits.py                            # MAX_MOVEMENTS, MAX_DEGREES_PER_MOVEMENT, MAX_TOTAL_ROTATION
│   │   │   └── speech_rate.py                                # DEFAULT_CHARS_PER_SECOND
│   │   ├── entities/
│   │   │   └── gesture.py                                    # Gesture: movements plus pause_seconds between them
│   │   └── helpers/
│   │       └── speech_seconds.py                             # speech_seconds(reply, chars_per_second)
│   │
│   ├── model_set/                                            # L3: imports llm/_shared
│   │   ├── model_set.py                                      # ModelSet: `default` and one ordered FallbackList per step name (read from a file of model_sets/)
│   │   ├── value_objects/
│   │   │   ├── fallback_list.py                              # FallbackList: the ordered, non-empty list of one step (first answers, rest are fallback)
│   │   │   ├── model_choice.py                               # ModelChoice: how a flow or step names its models: a list of ids or the name of a model set
│   │   │   ├── model_price.py                                # price per million input / output tokens
│   │   │   └── model_set_name.py                             # ModelSetName + DEFAULT_MODEL_SET ("proven")
│   │   ├── entities/
│   │   │   └── price_list.py                                 # PriceList: prices of every model the service knows
│   │   └── helpers/
│   │       └── check_model_set.py                            # a file of model_sets/ gives its ModelSet, or a ConfigError that names the file (not: which keys are steps)
│   │
│   ├── mcp/                                                  # L3: imports llm, _shared
│   │   ├── mcp.py                                            # McpServer: transport, url or command, allowed tools, job settings (a server of mcps/*.json)
│   │   ├── value_objects/
│   │   │   ├── server_name.py                                # ServerName: the key of a server in its file
│   │   │   ├── transport.py                                  # Transport: sse | streamable_http | stdio
│   │   │   ├── job_settings.py                               # JobSettings: protocol name, read tool, cancel tool, recall tools (ADR-018)
│   │   │   ├── tool_scope.py                                 # ToolScope: the tools one step may use
│   │   │   ├── tool_limit.py                                 # ToolLimit: a `tools` limit of a profile, flow or step (the one copy); from_value refuses what is not an object; to_dict
│   │   │   ├── tool_outcome.py                               # ToolOutcome: how a tool call ended (12 values)
│   │   │   ├── tool_call_record.py                           # ToolCallRecord: name, outcome, duration, tries (never arguments or answers)
│   │   │   ├── tool_wait_budget.py                           # ToolWaitBudget: the time a message may spend waiting for tools (immutable)
│   │   │   └── direct_call.py                                # DirectCall: a tool called in code, with no model
│   │   ├── entities/
│   │   │   └── tool_failures.py                              # ToolFailures: what a step learned about its calls (the context variable is the application's)
│   │   └── helpers/
│   │       ├── action_tree.py                                # subactions_of, action_type_of, in_execution_order (uses llm Action)
│   │       ├── action_outputs.py                             # with_outputs: merge dependency and sub-action outputs into inputs
│   │       ├── confirmation_block.py                         # mark_mcp_actions_blocked + BLOCKED_BY_CONFIRMATION
│   │       ├── direct_call_of.py                             # direct_call_of(action): the call code can make for an action, or None
│   │       ├── read_only_check.py                            # read_only_refusal: why the fast path does not run a tool (ADR-019)
│   │       └── contract_shape.py                             # has_contract_shape(text): an answer that starts with the `key: value` lines of the contract
│   │
│   ├── step/                                                 # L4: imports prompt, model_set, mcp, llm/_shared
│   │   ├── step.py                                               # Step: DECLARATION of one step_defs/<name>.json (kind rules, reads, writes, prompt, models, answer pieces). Runs nothing
│   │   ├── value_objects/
│   │   │   ├── step_name.py                                      # StepName (not an enum: a step is a file)
│   │   │   ├── step_id.py                                        # StepId: the legacy number of a step (whole, 1 or more)
│   │   │   ├── step_kind.py                                      # StepKind: llm | llm_per_action | code
│   │   │   ├── step_group.py                                     # StepGroup: the six groups of steps, with rank and is_text
│   │   │   ├── state_field.py                                    # StateField: the NAME of a FlowState field (a test keeps config/state_fields.json equal to them)
│   │   │   ├── step_read.py                                      # StepRead: key, field, optional
│   │   │   ├── function_name.py                                  # FunctionName: a function of the runtime, by name
│   │   │   ├── step_functions.py                                 # StepFunctions: input / apply / extra function names
│   │   │   ├── format_name.py                                    # FormatName: the response format of a step
│   │   │   ├── answer_piece.py                                   # AnswerPiece: one part of schema/response/ and the MCP servers it may use
│   │   │   └── answer_pieces.py                                  # AnswerPieces: pieces + required, or one schema file
│   │   └── entities/                                             # (empty: a step has no identity beyond its name)
│   │
│   ├── flow/                                                 # L5: imports step, mcp, model_set, movement, llm
│   │   ├── flow.py                                               # Flow: DECLARATION of one flows/<name>.json: ordered StepRefs, hook names, tool limits, models, result_from. Runs nothing
│   │   ├── value_objects/
│   │   │   ├── flow_name.py                                      # FlowName (not an enum: a flow is a file)
│   │   │   ├── step_ref.py                                       # StepRef: a flow entry (step, pause_if, retry_on_status as a bool, tools)
│   │   │   ├── pause_condition_name.py                           # the names a `pause_if` may use (needs_user_input)
│   │   │   ├── hook_name.py                                      # HookName: user_clarification, answer_checker
│   │   │   ├── pause_kind.py                                     # INPUT (asked for information) and CONFIRMATION (asked for a yes or no)
│   │   │   ├── check_verdict.py                                  # CheckVerdict: answered, confirmed, declined, not_answered, stop
│   │   │   └── answer_check.py                                   # Check: did the user's answer settle the question (from_model, fitted_to(kind), FALLBACK_MESSAGE)
│   │   ├── entities/
│   │   │   ├── flow_state.py                                     # FlowState: DATA ONLY. message, one field per Response part, history, answers
│   │   │   ├── motion_flow_state.py                              # MotionFlowState(FlowState): adds the movements
│   │   │   ├── expression_flow_state.py                          # ExpressionFlowState(FlowState): adds the emotion and the gesture
│   │   │   ├── paused_run.py                                     # PausedRun: state, step index, kind, question, requested items, flow
│   │   │   └── flow_result.py                                    # FlowResult: reply, paused run, movements, flow, ended_early, gesture
│   │   └── helpers/
│   │       ├── state_loading.py                                  # load_from(response), as_response(), take_over(other_state)
│   │       ├── state_confirmation.py                             # confirm(): clears confirmation, sets next_step to "proceed"
│   │       ├── state_pause_rules.py                              # needs_user_input, needs_confirmation, requires_confirmation, next_step_says_retry
│   │       ├── state_prompt_text.py                              # message_with_history, history_as_dicts, answers_as_dicts, add_answer
│   │       ├── state_reply.py                                    # final_text: the speakable reply written by the last step
│   │       ├── state_casts.py                                    # as_motion, as_expression (TypeError for a state of the wrong kind)
│   │       ├── pause_conditions.py                               # CONDITIONS, should_pause: pause_condition_name -> predicate over FlowState
│   │       ├── result_builders.py                                # RESULT_BUILDERS by step name: reply, nothing, movements, gesture
│   │       └── new_state.py                                      # STATE_OF_STEP, state_class_for, new_state: which state class a flow starts with
│   │
│   ├── profile/                                              # L6: imports flow, step, prompt, model_set, mcp
│   │   ├── profile.py                                            # Profile: DECLARATION of one profiles/<name>.json: a flow name OR its own steps (an anonymous Flow named like the profile), ModelChoice, ToolLimit, inputs, overrides. Runs nothing
│   │   ├── value_objects/
│   │   │   ├── profile_name.py                               # ProfileName (lower case, digits, `_`) + DEFAULT_PROFILE ("default": needs no token)
│   │   │   ├── token_hash.py                                 # TokenHash (Sha256Hex) + NO_HASH, the placeholder of 64 zeros
│   │   │   ├── profile_hash.py                               # ProfileHash (Sha256Hex): the hash of what a profile is made of, without its token hash
│   │   │   ├── access_reason.py                              # unknown_or_disabled_profile, no_token, wrong_token (for the log only)
│   │   │   ├── access_decision.py                            # AccessDecision: granted, or refused with an AccessReason
│   │   │   ├── input_needs.py                                # InputNeeds: requires / accepts, the state fields a request must or may carry
│   │   │   ├── default_return.py                             # DefaultReturn: text | full
│   │   │   ├── profile_settings.py                           # ProfileSettings: history_turns, max_mcp_calls_per_message (checked, not applied yet)
│   │   │   ├── step_override.py                              # StepOverride: `overrides.<step>`: models, tools, prompt_replace, prompt_append (PromptRef)
│   │   │   ├── flow_override.py                              # FlowOverride: `flows.<flow>`: models, tools, models of single steps
│   │   │   └── tested_on.py                                  # TestedOn: the day of the last real run, YYYY-MM-DD (a note, not hashed)
│   │   ├── entities/                                         # (empty: a profile has no identity beyond its name)
│   │   ├── helpers/
│   │   │   ├── token_check.py                                # hash_token, token_matches: constant-time (hmac.compare_digest), a placeholder matches nobody
│   │   │   ├── decide_access.py                              # decide_access(name, profile or None, token) -> AccessDecision
│   │   │   ├── check_inputs.py                               # accepted_inputs (missing / unknown), check_plain_input, the lists of structured, plain and internal inputs
│   │   │   ├── check_waiting_run.py                          # a waiting run is resumed only by a profile that runs the same flow (ProfileMismatch)
│   │   │   └── compute_profile_hash.py                       # compute_profile_hash(profile, flow files, model set files, prompt texts): the old algorithm, byte for byte
│   │   └── errors/
│   │       ├── inputs_error.py                               # InputsError (code MISSING_INPUT | INVALID_INPUT): a request's inputs are missing or invalid
│   │       └── profile_mismatch.py                           # ProfileMismatch: the waiting run's flow is not the one of the profile asked
│   │
│   ├── session/                                              # L7: imports user, profile, flow, mcp, llm, movement
│   │   ├── session.py                                        # Session: the aggregate. session_id, user, name, history, pause; start(), remember(), wait_for(), stop_waiting()
│   │   ├── value_objects/
│   │   │   ├── session_id.py                                 # SessionId
│   │   │   ├── session_name.py                               # SessionName: the chat's name; blank means None; groups messages in the cost tracker
│   │   │   ├── history_entry.py                              # HistoryEntry: one request (message, reply, optional Response); holds the user's words
│   │   │   ├── history_limit.py                              # HistoryLimit: turns kept (the value of AI_AGENT_HISTORY_TURNS, read in application)
│   │   │   ├── pause_id.py                                   # PauseId: the id of a waiting question; the answer must carry it (made by the application)
│   │   │   ├── pause_refusal.py                              # PauseRefusal: pause_not_found | profile_mismatch
│   │   │   └── pause_resolution.py                           # PauseResolution: paused run to resume or None, discarded flag, refusal or None
│   │   ├── entities/
│   │   │   ├── history.py                                    # History: ordered HistoryEntries; remember(...) keeps the last HistoryLimit turns
│   │   │   ├── pause.py                                      # Pause: PausedRun + PauseId + the ProfileName that asked
│   │   │   └── session_metrics.py                            # SessionMetrics: the RequestRecords and ToolCallRecords of the calls made while a session runs (data only; roll-ups are operations/metrics)
│   │   ├── helpers/
│   │   │   ├── history_messages.py                           # messages_of: HistoryEntries -> Messages (user, then reply when there is one)
│   │   │   ├── run_response.py                               # response_of(FlowResult): the Response of a run, None when it has no user_goal
│   │   │   └── resolve_pause.py                              # the rule of SessionService._question: id match, profile match, discard
│   │   └── errors/
│   │       └── session_not_found.py                          # SessionNotFound: the id is unknown (API: SESSION_NOT_FOUND)
│   │
│   └── agent_configuration/                                                # L7: imports profile, flow, step, prompt, model_set
│       ├── agent_configuration.py                                          # AgentConfiguration: read-only registry (profiles, flows, steps, model sets, step prompts by name) + the AssemblyReport; profile(), flow_of(), step(), prompt_of()
│       ├── value_objects/
│       │   ├── problem_kind.py                               # ProblemKind: profiles, flows, step_defs, model_sets, state_fields
│       │   └── problem_key.py                                # ProblemKey: "<kind>/<name>" ("profiles/special", "flows/fast")
│       ├── entities/
│       │   └── assembly_report.py                            # AssemblyReport: problems per ProblemKey; disabled() profiles and why; all_problems()
│       └── errors/
│           └── unknown_profile.py                            # UnknownProfile: a missing or disabled profile (INVALID_PROFILE)
│
└── operations/                                               # L8: may import any base object; nothing imports operations
    ├── assembly/
    │   ├── check_step_names.py                               # flows list declared steps (none per-action); model set keys are steps with a model; steps read and write fields of the catalog; flow and step tools exist -> AssemblyReport
    │   ├── check_profile_references.py                       # a profile's flow, model sets, overrides, flow changes, inputs, initial state and tools exist and fit; its data flow -> AssemblyReport
    │   ├── check_data_flow.py                                # every step reads only what an earlier step, an input or the initial state gives; the result step writes user_goal
    │   ├── check_tool_names.py                               # the names in one `tools` limit are servers and tools of mcps/
    │   ├── runtime_steps.py                                  # RUNTIME_PROMPT_STEPS: answer_checker, user_clarification (have models, are not step_defs, prompts cannot change)
    │   └── raise_on_errors.py                                # strict mode: the first problem of an AssemblyReport becomes a ConfigError
    ├── models/
    │   └── resolve_models.py                                 # most specific wins: flow step > override > flow > models > step default; the whole list is replaced
    ├── prompting/
    │   └── build_system_prompt.py                            # generic rules + capabilities + date + step text (with the override) -> the SYSTEM Message
    ├── gesture/
    │   ├── build_gesture.py                                  # emotion + intensity + ideas + speech seconds + rng + limits -> Gesture (every arm back where it started)
    │   └── gesture_seconds.py                                # movement_seconds, gesture_seconds
    ├── movement/
    │   ├── refuse_movements.py                               # refusal_for(movements, limits): a sentence to say, or None
    │   └── refusal_texts.py                                  # the sentences of every refusal
    ├── failure/
    │   ├── failure_kind.py                                   # FailureKind: connection, timeout, rate_limit, auth, not_found, bad_request, bad_answer, reported_error, unknown
    │   ├── classify_failure.py                               # classify_failure(error) -> FailureKind
    │   ├── retry_rules.py                                    # worth_retrying, capacity_problem, daily_quota_used_up, seconds_to_wait
    │   ├── apology.py                                        # STEP_ACTIVITIES by step name, EXPLANATIONS, apology(kind, step), explanation_of, UNKNOWN_SESSION_APOLOGY
    │   └── agent_failure.py                                  # AgentFailure (kind, step, cause) and apology_for_unexpected
    └── metrics/
        ├── cost_of_call.py                                   # billed_output_tokens, cost_of_call(ModelPrice, tokens) -> CostUsd or None
        ├── total_by.py                                       # total_by, duration_by over RequestRecords by profile | flow | step | model | client
        └── message_cost.py                                   # message_cost(records): the sum of the calls that have a price
```

## What stays in `application/` (not domain)

`PhaseRunner`, `Pipeline`, `ProfileRunner`, `AnswerChecker`, `Clarifier`, `ToolCaller`, `ActionExecutor`, `ScopedTools`, `ModelResolver` (reads the config source), the readers of variables (`max_attempts()`, `retry_wait_seconds()`, `AI_AGENT_HISTORY_TURNS`), `wait_before_retry`, the step registry and every step's `run(state)` wrapper, `clock.py`, the sessions store and the id generators, `SessionService`, the ports, the DTOs and the mappers.
