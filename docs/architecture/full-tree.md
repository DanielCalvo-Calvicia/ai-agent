# Full tree of `domain/` and `application/` (a snapshot of 2026-11-23, before the three modules)

**This is a snapshot of the layout of epic T-11, kept as history: the folders it names (`domain/`, `application/`) were moved to `engine/`, `session_runtime/` and `client_connection/` in epic T-12. The current trees are generated in [engine.md](engine.md), [session-runtime.md](session-runtime.md) and [client-connection.md](client-connection.md).**

**Generated on 2026-11-23** from the files by a script (the sentence after WHAT is the docstring of the file; DEFINES lists its public classes and functions; USED BY is every production file that imports it, worked out from the imports of `application/`, `domain/`, `infrastructure/`, `composition_root/` and `scripts/`; TESTS counts the test files that import it). Nothing is edited by hand: when the code changes, this file is generated again. The short trees with one sentence per file are in [domain.md](domain.md) and [application.md](application.md).

Reading a line: `file.py   # WHAT: what it is  DEFINES: ...  USED BY: unit (files)  TESTS: n`. A file used by `nothing in production code` is used only by tests or by a table of names written as strings.

```
domain/                                                         # [301 files] the domain: value objects, entities and pure rules; no I/O, variable, logging or clock
    __init__.py                                                 # The domain layer: data and pure rules, no I/O (ADR-020, epic T-09). The layout is
                                                                #   docs/tasks/T-09_domain-base-objects/domain-layout.md.
    base_objects/                                               # [258 files] the objects of the domain, one folder per object, in layers that import one way
        __init__.py                                             # The base objects of the domain, one folder each, in layers (the table of allowed
                                                                #   imports is tests/architecture/domain_guard/layout_rules.py).
        _shared/                                                # [14 files]
            __init__.py                                         # What every base object may use: the errors of the domain and the plain data of the
                                                                #   configuration. Imports nothing (layer 0).
            entities/                                           # [1 file]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
            errors/                                             # [4 files]
                __init__.py                                     # Package marker of `errors/` (empty): makes the folder importable; holds no code.
                config_error.py                                 # WHAT: A file of the configuration cannot be used. The message names the file. It is a
                                                                #   ValueError too, as it was in the code before the domain was rewritten, so a caller
                                                                #   that catches ValueError still works.  DEFINES: class ConfigError.  USED BY:
                                                                #   application/dtos (config); application/engine/flow (pause_maker, resume_handler);
                                                                #   application/engine/llm (step_caller); application/engine/profile (state_inputs);
                                                                #   application/engine/steps (gesture_builder, code_steps, named_functions, step_builder);
                                                                #   application/gateways/files (prompt_reader); domain/base_objects/agent_configuration
                                                                #   (agent_configuration); +3 more places.  TESTS: 16 test file(s) import it. SIZE: 14
                                                                #   lines.
                domain_error.py                                 # WHAT: The base of every exception the domain raises. Catch it to catch them all; the
                                                                #   subclasses say what went wrong.  DEFINES: class DomainError.  USED BY:
                                                                #   domain/base_objects/_shared (config_error, invalid_value);
                                                                #   domain/base_objects/agent_configuration (unknown_profile); domain/base_objects/profile
                                                                #   (inputs_error, profile_mismatch); domain/base_objects/session (session_not_found).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 7 lines.
                invalid_value.py                                # WHAT: A value object was given a value it does not accept. The message says which
                                                                #   value and why. It is a ValueError too, so a caller that catches ValueError (as the
                                                                #   code did before the domain was rewritten) still works.  DEFINES: class InvalidValue.
                                                                #   USED BY: application/engine/profile (profile_gate, state_inputs);
                                                                #   application/engine/session (session_service); application/gateways/files
                                                                #   (config_loader); domain/base_objects/_shared (flag, non_blank_text, sha256_hex,
                                                                #   text_list, +1); domain/base_objects/agent_configuration (agent_configuration,
                                                                #   assembly_report, problem_key); domain/base_objects/flow (flow_state, flow, step_ref);
                                                                #   domain/base_objects/llm (tokens_usage, intent, confidence, secondary_intents, +15); +9
                                                                #   more places.  TESTS: 34 test file(s) import it. SIZE: 14 lines.
            value_objects/                                      # [8 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                config_snapshot.py                              # WHAT: Everything the agent is made of, read once at start: one dictionary per kind of
                                                                #   file, as the files are (raw on purpose). The data only. Reading the files through a
                                                                #   source, the prompts and the check of `schema_version` are the work of the application
                                                                #   that builds the snapshot.  DEFINES: class ConfigSnapshot (has_errors, first_error).
                                                                #   USED BY: application/dtos (config); domain/operations/assembly (profile_hash_book).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 32 lines.
                flag.py                                         # WHAT: The base of the value objects that are one true-or-false (`Sensitive`,
                                                                #   `Blocking`, `ReadyToExecute`...). Only a real bool is accepted: a text, a number or
                                                                #   nothing is refused, so a model that answers "yes" is not read as true.  DEFINES: class
                                                                #   Flag.  USED BY: domain/base_objects/llm (blocking, ready_to_execute,
                                                                #   requires_confirmation, sensitive).  TESTS: 0 test file(s) import it. SIZE: 24 lines.
                loaded.py                                       # WHAT: What one source gave for one kind of file: the files that could be read, and why
                                                                #   the others could not.  DEFINES: class Loaded.  USED BY: application/dtos (config).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 12 lines.
                non_blank_text.py                               # WHAT: The base of the value objects that are one text that is never blank (`Summary`,
                                                                #   `ActionId`, `ToolName`...). A subclass is a one-line class that names itself in
                                                                #   `label`, so the message of a refusal says which value was wrong.  DEFINES: class
                                                                #   NonBlankText.  USED BY: domain/base_objects/flow (flow_name); domain/base_objects/llm
                                                                #   (action_description, action_error, action_id, action_output, +10);
                                                                #   domain/base_objects/mcp (server_name); domain/base_objects/model_set (model_set_name);
                                                                #   domain/base_objects/profile (profile_name); domain/base_objects/session (pause_id,
                                                                #   session_id, session_name); domain/base_objects/step (answer_piece, format_name,
                                                                #   function_name, state_field, +1).  TESTS: 0 test file(s) import it. SIZE: 26 lines.
                sha256_hex.py                                   # WHAT: The base of the value objects that are a SHA-256 written in hex: exactly 64
                                                                #   characters, each one of `0-9a-f` (lower case). `TokenHash` (the hash of the token of a
                                                                #   profile) and `ProfileHash` (the hash of what a profile is made of) are one-line
                                                                #   subclasses that name themselves in `label`. The hash is only checked for its shape
                                                                #   here; computing it is a rule of the object that owns it.  DEFINES: class Sha256Hex.
                                                                #   USED BY: domain/base_objects/profile (profile_hash, token_hash).  TESTS: 2 test
                                                                #   file(s) import it. SIZE: 25 lines.
                text_list.py                                    # WHAT: The base of the value objects that are a list of texts (`Dependencies`,
                                                                #   `RequiredInputs`, `RequiredServers`...). Immutable: the list is a tuple, and "adding"
                                                                #   gives a new object. A text in it is never blank. A subclass names itself in `label`
                                                                #   and says in `min_items` how many texts it needs (0 when it may be empty).  DEFINES:
                                                                #   class TextList (with_item).  USED BY: domain/base_objects/llm (dependencies,
                                                                #   required_inputs, required_servers, requested_user_input).  TESTS: 0 test file(s)
                                                                #   import it. SIZE: 46 lines.
                value_enum.py                                   # WHAT: The base of the enums that are the fixed values of a schema property (`status`,
                                                                #   `tone`, `action_type`...). A member is a text, so it compares equal to its value
                                                                #   (`NextStepStatus.RETRY == "retry"`). `of` is the way in from plain text: it gives the
                                                                #   member or an InvalidValue that names the valid values, so an answer outside the schema
                                                                #   says what was wrong.  DEFINES: class ValueEnum (of).  USED BY:
                                                                #   domain/base_objects/agent_configuration (problem_kind); domain/base_objects/flow
                                                                #   (check_verdict, hook_name, pause_condition_name, pause_kind); domain/base_objects/llm
                                                                #   (primary_intent, role, reasoning_effort, action_type, +7); domain/base_objects/mcp
                                                                #   (tool_outcome, transport); domain/base_objects/movement (emotion);
                                                                #   domain/base_objects/profile (access_reason, default_return);
                                                                #   domain/base_objects/session (pause_refusal); +2 more places.  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 26 lines.
        agent_configuration/                                    # [10 files]
            __init__.py                                         # Package file of `agent_configuration/` It re-exports: AgentConfiguration.
            agent_configuration.py                              # WHAT: Everything the configured service is made of, assembled once at start and then
                                                                #   only read: the profiles that are fine, the flow files, the step declarations, the
                                                                #   model sets, the text of each step's prompt, and the report of what was wrong with the
                                                                #   rest. Each map is keyed by the name of what it holds.  DEFINES: class
                                                                #   AgentConfiguration (profile, flow_of, step, prompt_of, disabled, ...).  USED BY:
                                                                #   application/engine/assembly (agent_assembler, assembly_result);
                                                                #   application/engine/flow (flow_builder); application/engine/profile (profile_gate,
                                                                #   profile_runner); application/engine/session (message_service); scripts/run_profile.
                                                                #   TESTS: 1 test file(s) import it. SIZE: 86 lines.
            entities/                                           # [2 files]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
                assembly_report.py                              # WHAT: What was wrong when the agent was assembled: every problem found, by the file it
                                                                #   is about (`ProblemKey`). A profile with a problem is DISABLED and logged and the
                                                                #   others keep serving; strict callers (the tests, `check_agent.py`) stop on the first
                                                                #   problem instead (`operations/assembly/raise_on_errors`). It is a value: adding a
                                                                #   problem gives a new report.  DEFINES: class AssemblyReport (with_problem, merged_with,
                                                                #   has_problems, problems_of, disabled, ...).  USED BY: application/engine/assembly
                                                                #   (agent_assembler, build_config_objects, check_known_names); application/gateways/files
                                                                #   (file_existence_check, prompt_reader); domain/base_objects/agent_configuration
                                                                #   (agent_configuration); domain/operations/assembly (check_profile_references,
                                                                #   check_step_names, dependent_problems, raise_on_errors).  TESTS: 3 test file(s) import
                                                                #   it. SIZE: 75 lines.
            errors/                                             # [2 files]
                __init__.py                                     # Package marker of `errors/` (empty): makes the folder importable; holds no code.
                unknown_profile.py                              # WHAT: No profile of that name is configured, or it was disabled because of a problem.
                                                                #   The HTTP layer answers INVALID_PROFILE, the same as for a wrong token, so a client
                                                                #   cannot tell them apart.  DEFINES: class UnknownProfile.  USED BY:
                                                                #   domain/base_objects/agent_configuration (agent_configuration).  TESTS: 2 test file(s)
                                                                #   import it. SIZE: 18 lines.
            value_objects/                                      # [4 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                config_objects.py                               # WHAT: The files of the configuration as domain objects, by name: the ones that could
                                                                #   be built. The others are in the report of the build.  DEFINES: class ConfigObjects.
                                                                #   USED BY: application/engine/assembly (build_config_objects).  TESTS: 0 test file(s)
                                                                #   import it. SIZE: 19 lines.
                problem_key.py                                  # WHAT: What a problem of the configuration is about: a kind of file and the name of the
                                                                #   file, written `<kind>/<name>` (`profiles/special`, `flows/fast`). A problem with a
                                                                #   `profiles/` key disables that profile; the others keep serving.  DEFINES: class
                                                                #   ProblemKey (value, of, is_profile).  USED BY: application/engine/assembly
                                                                #   (agent_assembler, build_config_objects, check_known_names); application/gateways/files
                                                                #   (file_existence_check, prompt_reader); domain/base_objects/agent_configuration
                                                                #   (assembly_report); domain/operations/assembly (check_profile_references,
                                                                #   check_step_names, dependent_problems).  TESTS: 6 test file(s) import it. SIZE: 46
                                                                #   lines.
                problem_kind.py                                 # WHAT: The kinds of file the configuration of the agent is made of; a problem is always
                                                                #   about one of them.  DEFINES: class ProblemKind.  USED BY: application/engine/assembly
                                                                #   (agent_assembler, build_config_objects, check_known_names); application/gateways/files
                                                                #   (file_existence_check, prompt_reader); domain/base_objects/agent_configuration
                                                                #   (problem_key); domain/operations/assembly (check_profile_references, check_step_names,
                                                                #   dependent_problems).  TESTS: 1 test file(s) import it. SIZE: 17 lines.
        flow/                                                   # [21 files]
            __init__.py                                         # Package file of `flow/` It re-exports: Flow.
            flow.py                                             # WHAT: The DECLARATION of a flow (a `flows/<name>.json`): the steps it runs in order,
                                                                #   the rules of each place, the hooks for a run that asks the user, the step its result
                                                                #   comes from, and the limits it puts on tools and models. It runs nothing: building the
                                                                #   steps and running them is the application's.  DEFINES: class Flow (step_names,
                                                                #   can_ask, from_dict, to_dict).  USED BY: application/engine/assembly
                                                                #   (build_config_objects); application/engine/flow (built_flow, pause_maker,
                                                                #   resume_handler); application/gateways/tools (tool_scopes);
                                                                #   domain/base_objects/agent_configuration (agent_configuration, config_objects);
                                                                #   domain/base_objects/profile (profile); domain/operations/assembly (check_data_flow,
                                                                #   check_profile_references, check_step_names, dependent_problems).  TESTS: 6 test
                                                                #   file(s) import it. SIZE: 127 lines.
            entities/                                           # [7 files]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
                action_results.py                               # WHAT: What the actions of one run have settled so far: the output of each that worked
                                                                #   and why each that did not work failed, by action id. The ready actions that run
                                                                #   together write different keys, so no lock is needed. It was the two dictionaries and
                                                                #   `_succeed` and `_fail` of the old executor.  DEFINES: class ActionResults (settled,
                                                                #   succeed, fail, keep_output).  USED BY: application/engine/steps (action_executor,
                                                                #   tool_caller, tool_result_cleaner).  TESTS: 2 test file(s) import it. SIZE: 39 lines.
                expression_flow_state.py                        # WHAT: The state of the expression flow: the exchange (`message` is what the user said,
                                                                #   `reply` what the robot answers), the emotion found in it and the movements built from
                                                                #   it.  DEFINES: class ExpressionFlowState (cast).  USED BY: application/engine/profile
                                                                #   (state_inputs); application/engine/steps (gesture_builder, named_functions);
                                                                #   domain/base_objects/flow (new_state, result_builders); domain/operations/flow
                                                                #   (emotion_result).  TESTS: 11 test file(s) import it. SIZE: 35 lines.
                flow_result.py                                  # WHAT: What a flow returns for a message: the reply for the user, the run that is still
                                                                #   waiting for them (if any) and, for the movement and expression flows, the movements to
                                                                #   run. The runner that ran the flow sets `flow` and `state`.  DEFINES: class FlowResult
                                                                #   (as_response).  USED BY: application/engine/flow (built_flow, flow_runner,
                                                                #   pause_maker, resume_handler); application/engine/profile (profile_runner);
                                                                #   application/mappers (message_response_mapper); domain/base_objects/flow
                                                                #   (result_builders).  TESTS: 5 test file(s) import it. SIZE: 34 lines.
                flow_state.py                                   # WHAT: What the steps of a flow read and write while ONE message travels through it,
                                                                #   with the rules that belong to it alone: take the parts of a response, give them back
                                                                #   as one, confirm, ask whether the flow must pause, build the text of the prompt, the
                                                                #   reply.  DEFINES: class FlowState (load_from, as_response, take_over, needs_user_input,
                                                                #   needs_confirmation, ...).  USED BY: application/engine/flow (built_flow, clarifier,
                                                                #   flow_runner, pause_maker, +2); application/engine/profile (state_inputs);
                                                                #   application/engine/steps (action_executor, gesture_builder, code_steps, mcp_action,
                                                                #   +4); domain/base_objects/flow (expression_flow_state, flow_result, motion_flow_state,
                                                                #   paused_run, +4); domain/operations/flow (emotion_result, load_from_response,
                                                                #   motion_plan_result, plain_apply, +1).  TESTS: 26 test file(s) import it. SIZE: 177
                                                                #   lines.
                motion_flow_state.py                            # WHAT: The state of the movement flow: everything of the shared state (the triage of
                                                                #   `identification` filled it), plus the movement sequence.  DEFINES: class
                                                                #   MotionFlowState (cast).  USED BY: application/engine/profile (state_inputs);
                                                                #   application/engine/steps (motion_validator); domain/base_objects/flow (new_state,
                                                                #   result_builders); domain/operations/flow (motion_plan_result).  TESTS: 9 test file(s)
                                                                #   import it. SIZE: 27 lines.
                paused_run.py                                   # WHAT: Everything needed to continue where a flow stopped to ask the user, without
                                                                #   planning again: the state, the step that left the flow waiting, what was asked and the
                                                                #   flow that asked (the next message resumes that one). It holds the user's words: never
                                                                #   logged.  DEFINES: class PausedRun.  USED BY: application/engine/flow (answer_checker,
                                                                #   flow_runner, pause_maker, resume_handler); application/engine/profile
                                                                #   (profile_runner); application/engine/steps (answer_checker_prompt);
                                                                #   domain/base_objects/flow (flow_result); domain/base_objects/session (pause, session,
                                                                #   pause_resolution).  TESTS: 7 test file(s) import it. SIZE: 24 lines.
            helpers/                                            # [3 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                new_state.py                                    # WHAT: The class of the state of a flow that runs these steps: the one of the first
                                                                #   step that needs its own, else the shared one.  DEFINES: def state_class_for(); def
                                                                #   new_state().  USED BY: application/engine/flow (built_flow).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 26 lines.
                result_builders.py                              # WHAT: The final text the last writer left: conversation, special and fast.  DEFINES:
                                                                #   def reply_of_the_state(); def nothing_to_say(); def movements_of_the_state(); def
                                                                #   gesture_of_the_state(); def result_builder().  USED BY: application/engine/flow
                                                                #   (built_flow).  TESTS: 1 test file(s) import it. SIZE: 52 lines.
            value_objects/                                      # [9 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                answer_check.py                                 # WHAT: The verdict on a reply to a question the assistant asked: what it is, the answer
                                                                #   it holds (for `answered`) and what to say when it is not one. The user's words may be
                                                                #   in it: never logged.  DEFINES: class Check (from_model, fitted_to).  USED BY:
                                                                #   application/engine/flow (answer_checker).  TESTS: 2 test file(s) import it. SIZE: 48
                                                                #   lines.
                check_verdict.py                                # WHAT: What the next message of the user is, when a run is waiting for an answer: the
                                                                #   answer, a yes, a no, something that is not an answer, or a request to stop.  DEFINES:
                                                                #   class CheckVerdict.  USED BY: application/engine/flow (resume_handler);
                                                                #   application/engine/steps (answer_checker_prompt); domain/base_objects/flow
                                                                #   (answer_check).  TESTS: 3 test file(s) import it. SIZE: 15 lines.
                flow_name.py                                    # WHAT: The name of a flow: the name of its `flows/<name>.json` and the `flow` field of
                                                                #   an answer (`identification`, `conversation`, `special`, `movement`, `expression`,
                                                                #   `fast` today). A flow is a file, so a new name is a new file, not a change of the
                                                                #   domain: it is not an enum.  DEFINES: class FlowName.  USED BY:
                                                                #   domain/base_objects/flow (flow); domain/base_objects/profile (profile).  TESTS: 2 test
                                                                #   file(s) import it. SIZE: 11 lines.
                hook_name.py                                    # WHAT: The fixed list of names a flow file may use for what is not a step: `on_pause`
                                                                #   (turn the missing inputs into a question) and `on_resume` (decide whether the next
                                                                #   message answers it). A flow carries them only when one of its steps can ask the user.
                                                                #   DEFINES: class HookName.  USED BY: application/engine/flow (pause_maker,
                                                                #   resume_handler); domain/base_objects/flow (flow).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 12 lines.
                pause_condition_name.py                         # WHAT: The fixed list of named conditions a flow file may use in `pause_if` (Q07-2): a
                                                                #   developer adds one here and in `holds`; a flow cannot invent one. A condition reads
                                                                #   the state a step just wrote and says whether the flow must stop and ask the user.
                                                                #   DEFINES: class PauseConditionName (holds).  USED BY: domain/base_objects/flow
                                                                #   (runnable_step, step_ref).  TESTS: 4 test file(s) import it. SIZE: 17 lines.
                pause_kind.py                                   # WHAT: What a run that stopped asked the user: for information (`input`), or for a yes
                                                                #   or a no before it runs something (`confirmation`).  DEFINES: class PauseKind.  USED
                                                                #   BY: application/engine/flow (pause_maker); domain/base_objects/flow (paused_run,
                                                                #   answer_check).  TESTS: 12 test file(s) import it. SIZE: 10 lines.
                runnable_step.py                                # WHAT: One position of a flow, ready to run: what it is called, the function that does
                                                                #   its work on the shared state, the condition after which the flow stops to ask the user
                                                                #   (`pause_if`) and whether a step whose answer says `retry` or `error` runs again
                                                                #   (`retry_on_status`). Both rules come from the place the step has in the flow file
                                                                #   (`StepRef`).  DEFINES: class RunnableStep (should_pause).  USED BY:
                                                                #   application/engine/flow (built_flow, step_attempts); application/engine/steps
                                                                #   (step_builder).  TESTS: 4 test file(s) import it. SIZE: 25 lines.
                step_ref.py                                     # WHAT: One entry of the `steps` of a flow file: which step runs at this place, and the
                                                                #   rules of the place. `pause_if` names the condition after which the flow stops and asks
                                                                #   the user; `retry_on_status` runs the step again while its `next_step` says `retry` or
                                                                #   `error`; `tools` limits the tools the step may use here (the narrowest level wins).
                                                                #   DEFINES: class StepRef (from_entry, to_entry).  USED BY: application/engine/steps
                                                                #   (step_builder); domain/base_objects/flow (flow); domain/base_objects/profile
                                                                #   (profile).  TESTS: 4 test file(s) import it. SIZE: 64 lines.
        llm/                                                    # [111 files]
            __init__.py                                         # The LLM call: `_shared` (what both sides use), `request` (what is sent) and `response`
                                                                #   (what comes back). Only a container.
            _shared/                                            # [18 files]
                __init__.py                                     # What the request and the response of an LLM call both use: the model, the intent, the
                                                                #   usage of tokens (layer 1, imports _shared).
                entities/                                       # [2 files]
                    __init__.py                                 # Package marker of `entities/` (empty): makes the folder importable; holds no code.
                    tokens_usage.py                             # WHAT: The tokens a provider says a response used: what was sent, what came back and
                                                                #   the total. Whole numbers, zero or more.  DEFINES: class TokensUsage (from_usage).
                                                                #   USED BY: application/dtos (llm); domain/base_objects/llm (response).  TESTS: 3 test
                                                                #   file(s) import it. SIZE: 26 lines.
                intent/                                         # [6 files]
                    __init__.py                                 # Package file of `intent/` It re-exports: Intent.
                    intent.py                                   # WHAT: schema: intent. What the user is trying to do. The request and the response both
                                                                #   carry it, so it lives in llm/_shared.  DEFINES: class Intent (of, from_dict, to_dict,
                                                                #   is_high_confidence).  USED BY: application/engine/llm (request_builder, step_caller);
                                                                #   application/engine/steps (answer_checker_prompt); domain/base_objects/flow
                                                                #   (flow_state); domain/base_objects/llm (request, response); domain/base_objects/step
                                                                #   (step); domain/operations/prompting (clarification_prompt).  TESTS: 10 test file(s)
                                                                #   import it. SIZE: 57 lines.
                    value_objects/                              # [4 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        confidence.py                           # WHAT: schema: intent.confidence. How sure the model is, a number from 0 to 1 (both
                                                                #   included). The range is the schema's own (`minimum: 0`, `maximum: 1`) and the one the
                                                                #   code already had.  DEFINES: class Confidence (is_at_least).  USED BY:
                                                                #   domain/base_objects/llm (intent).  TESTS: 2 test file(s) import it. SIZE: 33 lines.
                        primary_intent.py                       # WHAT: schema: intent.primary. What the user is mainly trying to do: the six values of
                                                                #   the schema, no others.  DEFINES: class PrimaryIntent.  USED BY:
                                                                #   domain/base_objects/llm (intent).  TESTS: 3 test file(s) import it. SIZE: 14 lines.
                        secondary_intents.py                    # WHAT: schema: intent.secondary. Other things the user may be after: a list of texts,
                                                                #   empty when there are none.  DEFINES: class SecondaryIntents.  USED BY:
                                                                #   domain/base_objects/llm (intent).  TESTS: 1 test file(s) import it. SIZE: 24 lines.
                value_objects/                                  # [9 files]
                    __init__.py                                 # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                    call_details.py                             # WHAT: What went in and out of one LLM call, and what the user asked in the message it
                                                                #   belongs to. Holds the user's words and the texts of the call: it goes to the trace and
                                                                #   nowhere else, never to a log line.  DEFINES: class CallDetails.  USED BY:
                                                                #   application/dtos (usage).  TESTS: 1 test file(s) import it. SIZE: 23 lines.
                    cost.py                                     # WHAT: An amount in US dollars: a finite number, zero or more. A model with no price
                                                                #   has no CostUsd (None), not a zero.  DEFINES: class CostUsd.  USED BY:
                                                                #   application/engine/metrics (message_metrics); domain/base_objects/llm
                                                                #   (request_record); domain/operations/metrics (cost_of_call, message_cost).  TESTS: 5
                                                                #   test file(s) import it. SIZE: 23 lines.
                    known_models.py                             # WHAT: The model ids the code knows, one enum per provider (the one file of the domain
                                                                #   that holds several classes: test_shape). Copied from
                                                                #   `old/domain/value_objects/llm_request/model_catalog.py` (T-09.3). Prices are not here:
                                                                #   they are in `config/*.json`.  DEFINES: class OpenAIModels; class GoogleModels; class
                                                                #   AnthropicModels; class MistralModels; class GroqModels; class CohereModels.  USED BY:
                                                                #   application/engine/steps (answer_checker_prompt); domain/base_objects/llm
                                                                #   (supported_model); domain/operations/prompting (clarification_prompt).  TESTS: 11 test
                                                                #   file(s) import it. SIZE: 119 lines.
                    provider.py                                 # WHAT: The providers whose models the code knows. The value is the name
                                                                #   `SelectedModel.provider` has always given (upper case).  DEFINES: class Provider.
                                                                #   USED BY: domain/base_objects/llm (selected_model).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 15 lines.
                    request_record.py                           # WHAT: Immutable snapshot of a single LLM call: who asked, which step and model, the
                                                                #   tokens, the cost. No record holds a token of a client, an `inputs` value, a tool
                                                                #   argument or a tool answer.  DEFINES: class RequestRecord (to_dict).  USED BY:
                                                                #   application/dtos (usage); domain/base_objects/session (session_metrics);
                                                                #   domain/operations/metrics (message_cost, total_by).  TESTS: 5 test file(s) import it.
                                                                #   SIZE: 50 lines.
                    selected_model.py                           # WHAT: One selected LLM model: immutable, comparable by value, hashable and aware of
                                                                #   its provider.  DEFINES: class SelectedModel (id, provider, is_openai, is_google,
                                                                #   is_anthropic, ...); def get_selected_model().  USED BY: application/dtos (llm);
                                                                #   domain/base_objects/llm (request); domain/base_objects/model_set (fallback_list).
                                                                #   TESTS: 11 test file(s) import it. SIZE: 72 lines.
                    supported_model.py                          # WHAT: The registry of supported providers and their model enums, by provider name.
                                                                #   DEFINES: class ModelIdList.  USED BY: domain/base_objects/llm (selected_model).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 39 lines.
                    token_count.py                              # WHAT: Accumulated token counts plus a request counter.  DEFINES: class TokenCount
                                                                #   (add, to_dict).  USED BY: application/engine/metrics (message_metrics);
                                                                #   domain/operations/metrics (total_by).  TESTS: 1 test file(s) import it. SIZE: 28
                                                                #   lines.
            request/                                            # [32 files]
                __init__.py                                     # Package file of `request/` It re-exports: Request.
                request.py                                      # WHAT: What is sent to a model in one LLM call (it was `Payload`): the model, the
                                                                #   messages, the sampling, the format of the answer, the tools. It is the data of the
                                                                #   call only: how it is sent to each provider is the adapter's business.  DEFINES: class
                                                                #   Request (for_step, to_dict).  USED BY: application/dtos (llm).  TESTS: 2 test file(s)
                                                                #   import it. SIZE: 95 lines.
                max_tokens/                                     # [3 files]
                    __init__.py                                 # Package file of `max_tokens/` It re-exports: MaxTokens.
                    max_tokens.py                               # WHAT: The most tokens a model may write in an answer: a whole number of one or more
                                                                #   (the old code also let a zero through, which no provider accepts).  DEFINES: class
                                                                #   MaxTokens.  USED BY: application/engine/llm (request_builder); domain/base_objects/llm
                                                                #   (request).  TESTS: 1 test file(s) import it. SIZE: 16 lines.
                    value_objects/                              # [1 file]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                message/                                        # [5 files]
                    __init__.py                                 # Package file of `message/` It re-exports: Message.
                    message.py                                  # WHAT: One chat message: who says it and what. The text is never blank.  DEFINES: class
                                                                #   Message (of, to_dict).  USED BY: application/dtos (llm); application/engine/flow
                                                                #   (built_flow, flow_runner, resume_handler); application/engine/profile
                                                                #   (profile_runner); domain/base_objects/flow (flow_state, new_state);
                                                                #   domain/base_objects/llm (request).  TESTS: 0 test file(s) import it. SIZE: 29 lines.
                    value_objects/                              # [3 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        content.py                              # WHAT: The text of a message: not blank. It holds the user's words and the texts of the
                                                                #   call, so it is never logged.  DEFINES: class Content.  USED BY:
                                                                #   domain/base_objects/llm (message).  TESTS: 1 test file(s) import it. SIZE: 16 lines.
                        role.py                                 # WHAT: Who says a message: the system (the rules), the user, the assistant (the model)
                                                                #   or a tool (an answer of a tool).  DEFINES: class Role.  USED BY: application/dtos
                                                                #   (llm); domain/base_objects/llm (message); domain/base_objects/session (history_entry);
                                                                #   domain/operations/prompting (build_system_prompt).  TESTS: 3 test file(s) import it.
                                                                #   SIZE: 13 lines.
                reasoning/                                      # [4 files]
                    __init__.py                                 # Package file of `reasoning/` It re-exports: ReasoningConfig.
                    reasoning.py                                # WHAT: How much a model that can think is asked to think. Only the effort today.
                                                                #   DEFINES: class ReasoningConfig (of, to_dict).  USED BY: domain/base_objects/llm
                                                                #   (request).  TESTS: 0 test file(s) import it. SIZE: 20 lines.
                    value_objects/                              # [2 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        reasoning_effort.py                     # WHAT: How hard a model that can think is asked to think.  DEFINES: class
                                                                #   ReasoningEffort.  USED BY: domain/base_objects/llm (reasoning).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 11 lines.
                response_format/                                # [5 files]
                    __init__.py                                 # Package file of `response_format/` It re-exports: ResponseFormat.
                    response_format.py                          # WHAT: A structured answer: the model must answer with a JSON object that follows this
                                                                #   schema. A call with no ResponseFormat answers in plain text.  DEFINES: class
                                                                #   ResponseFormat (of, to_dict).  USED BY: application/engine/llm (request_builder,
                                                                #   step_caller); application/engine/steps (answer_checker_prompt);
                                                                #   domain/base_objects/llm (request).  TESTS: 4 test file(s) import it. SIZE: 32 lines.
                    value_objects/                              # [3 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        json_schema.py                          # WHAT: The JSON schema a structured answer must follow: an object, kept as it was
                                                                #   given. Whether it is a correct schema is the provider's to say.  DEFINES: class
                                                                #   JsonSchema.  USED BY: domain/base_objects/llm (response_format).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 22 lines.
                        schema_name.py                          # WHAT: The name the provider shows for the schema of a structured answer: not blank.
                                                                #   DEFINES: class SchemaName.  USED BY: domain/base_objects/llm (response_format).
                                                                #   TESTS: 0 test file(s) import it. SIZE: 16 lines.
                temperature/                                    # [3 files]
                    __init__.py                                 # Package file of `temperature/` It re-exports: Temperature.
                    temperature.py                              # WHAT: How random a model's answer is: a number from 0 to 1 (both included), as the
                                                                #   code already limited it.  DEFINES: class Temperature.  USED BY: application/engine/llm
                                                                #   (request_builder); domain/base_objects/llm (request).  TESTS: 1 test file(s) import
                                                                #   it. SIZE: 22 lines.
                    value_objects/                              # [1 file]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                tool/                                           # [7 files]
                    __init__.py                                 # Package file of `tool/` It re-exports: ToolDefinition.
                    tool.py                                     # WHAT: What the model is told about a tool: its name, what it does, the JSON schema of
                                                                #   its arguments, and whether the server says it changes nothing.  DEFINES: class
                                                                #   ToolDefinition (of, to_openai_dict).  USED BY: application/dtos (llm, tools);
                                                                #   domain/base_objects/llm (request); domain/base_objects/mcp (read_only_check).  TESTS:
                                                                #   4 test file(s) import it. SIZE: 46 lines.
                    value_objects/                              # [5 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        read_only.py                            # WHAT: True when the server says the tool changes nothing (the MCP `readOnlyHint`). A
                                                                #   tool that says nothing is not read-only.  DEFINES: class ReadOnly.  USED BY:
                                                                #   domain/base_objects/llm (tool).  TESTS: 1 test file(s) import it. SIZE: 16 lines.
                        tool_description.py                     # WHAT: What a tool does, as shown to the model. It may be empty: some servers describe
                                                                #   none of their tools.  DEFINES: class ToolDescription.  USED BY:
                                                                #   domain/base_objects/llm (tool).  TESTS: 0 test file(s) import it. SIZE: 16 lines.
                        tool_name.py                            # WHAT: The name of a tool, as its server knows it: not blank.  DEFINES: class ToolName.
                                                                #   USED BY: domain/base_objects/llm (tool); domain/base_objects/mcp (direct_call).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 16 lines.
                        tool_parameters.py                      # WHAT: The JSON schema of the arguments of a tool: an object (the server's own, kept as
                                                                #   it came).  DEFINES: class ToolParameters.  USED BY: domain/base_objects/llm (tool).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 22 lines.
                top_p/                                          # [3 files]
                    __init__.py                                 # Package file of `top_p/` It re-exports: TopP.
                    top_p.py                                    # WHAT: The share of the likeliest words a model may choose from: a number from 0 to 1
                                                                #   (both included). 1 means no limit.  DEFINES: class TopP.  USED BY:
                                                                #   domain/base_objects/llm (request).  TESTS: 1 test file(s) import it. SIZE: 22 lines.
                    value_objects/                              # [1 file]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
            response/                                           # [60 files]
                __init__.py                                     # Package file of `response/` It re-exports: Response.
                response.py                                     # WHAT: What one LLM call answered, one field per property of the schema
                                                                #   (`schema/response/general/full.schema.json`). A field is None when the step did not
                                                                #   ask for that part of the answer: each step answers with a few of them. `text` is the
                                                                #   answer of a call with no structure, `raw` the JSON object the model answered (for the
                                                                #   steps whose answer has no type of its own). The user's words may be in it: it is never
                                                                #   logged.  DEFINES: class Response (to_dict, from_model_json, from_sections).  USED BY:
                                                                #   application/dtos (llm); application/engine/profile (state_inputs);
                                                                #   domain/base_objects/flow (flow_result, flow_state); domain/base_objects/session
                                                                #   (history, session, history_entry); domain/operations/flow (emotion_result,
                                                                #   load_from_response, motion_plan_result, plain_apply); domain/operations/inputs
                                                                #   (inputs_reader).  TESTS: 4 test file(s) import it. SIZE: 150 lines.
                action/                                         # [14 files]
                    __init__.py                                 # Package file of `action/` It re-exports: Action.
                    action.py                                   # WHAT: schema: $defs/action. One thing the plan does. An entity: two actions are the
                                                                #   same when their `id` is the same. It changes while the plan runs (`output`, `error`),
                                                                #   so it is not frozen. `subactions` are kept by id, at most MAX_SUBACTIONS.  DEFINES:
                                                                #   class Action (of, from_dict, to_dict, mark_success, mark_failed, ...).  USED BY:
                                                                #   application/engine/steps (action_asker, action_executor, mcp_action,
                                                                #   operator_attempts, +2); domain/base_objects/flow (action_results, flow_state);
                                                                #   domain/base_objects/llm (response); domain/base_objects/mcp (direct_call).  TESTS: 6
                                                                #   test file(s) import it. SIZE: 242 lines.
                    value_objects/                              # [12 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        action_description.py                   # WHAT: schema: action.description. What the action accomplishes, in words: not blank.
                                                                #   DEFINES: class ActionDescription.  USED BY: domain/base_objects/llm (action).  TESTS:
                                                                #   1 test file(s) import it. SIZE: 9 lines.
                        action_error.py                         # WHAT: schema: action.error. What went wrong when the action failed: not blank.
                                                                #   DEFINES: class ActionError.  USED BY: domain/base_objects/llm (action).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 9 lines.
                        action_id.py                            # WHAT: schema: action.id. The identifier of an action, used for dependencies and
                                                                #   retries: not blank (that it is unique in a plan is the plan's rule).  DEFINES: class
                                                                #   ActionId.  USED BY: domain/base_objects/llm (action).  TESTS: 1 test file(s) import
                                                                #   it. SIZE: 9 lines.
                        action_output.py                        # WHAT: schema: action.output. What the action produced, when it worked: not blank. It
                                                                #   may hold a tool's answer, so it is never logged.  DEFINES: class ActionOutput.  USED
                                                                #   BY: domain/base_objects/flow (action_results); domain/base_objects/llm (action).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 9 lines.
                        action_type.py                          # WHAT: schema: action.action_type. The category that tells the executor how to run an
                                                                #   action: the seven values of the schema, no others.  DEFINES: class ActionType.  USED
                                                                #   BY: application/engine/steps (action_executor, tool_caller); domain/base_objects/llm
                                                                #   (action); domain/base_objects/mcp (direct_call).  TESTS: 3 test file(s) import it.
                                                                #   SIZE: 18 lines.
                        dependencies.py                         # WHAT: schema: action.dependencies. The ids of the actions this one waits for; may be
                                                                #   empty. A text is never blank.  DEFINES: class Dependencies (with_dependency).  USED
                                                                #   BY: domain/base_objects/llm (action).  TESTS: 2 test file(s) import it. SIZE: 13
                                                                #   lines.
                        mcp_context.py                          # WHAT: schema: action.mcp_context. The tool a tool-call action calls: the server, the
                                                                #   tool and its arguments. All three are required here (an action that lacks one has no
                                                                #   McpContext at all), and the names have no blanks at their ends.  DEFINES: class
                                                                #   McpContext (of, to_dict).  USED BY: domain/base_objects/llm (action).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 39 lines.
                        mcp_parameters.py                       # WHAT: schema: action.mcp_context.parameters. The arguments of a tool call: an object
                                                                #   with at least one argument. Never logged (the arguments may hold a customer's data).
                                                                #   DEFINES: class McpParameters (arguments_of).  USED BY: domain/base_objects/llm
                                                                #   (action, mcp_context).  TESTS: 1 test file(s) import it. SIZE: 41 lines.
                        mcp_server_id.py                        # WHAT: schema: action.mcp_context.server_id. The name of the MCP server that offers the
                                                                #   tool: not blank. Which names are valid is the configuration's (mcps/*.json), not the
                                                                #   domain's, so it is not an enum.  DEFINES: class McpServerId.  USED BY:
                                                                #   domain/base_objects/llm (mcp_context).  TESTS: 1 test file(s) import it. SIZE: 10
                                                                #   lines.
                        mcp_tool_name.py                        # WHAT: schema: action.mcp_context.tool_name. The tool to call on the server: not blank.
                                                                #   DEFINES: class McpToolName.  USED BY: domain/base_objects/llm (mcp_context).  TESTS: 1
                                                                #   test file(s) import it. SIZE: 9 lines.
                        required_inputs.py                      # WHAT: schema: action.required_inputs. What the action needs from the user and does not
                                                                #   have: at least one item (an action with none has no RequiredInputs).  DEFINES: class
                                                                #   RequiredInputs (with_input).  USED BY: domain/base_objects/llm (action).  TESTS: 1
                                                                #   test file(s) import it. SIZE: 14 lines.
                constraints/                                    # [7 files]
                    __init__.py                                 # Package file of `constraints/` It re-exports: Constraints.
                    constraints.py                              # WHAT: schema: constraints. What the user asked of the answer: its format, language,
                                                                #   tone and length. All four, as the schema requires. (The old code let an empty text
                                                                #   through for each, a language out of five and the tone `informal`; the schema says
                                                                #   otherwise, and no step asks for this part today.)  DEFINES: class Constraints (of,
                                                                #   from_dict, to_dict).  USED BY: domain/base_objects/flow (flow_state);
                                                                #   domain/base_objects/llm (response).  TESTS: 1 test file(s) import it. SIZE: 49 lines.
                    value_objects/                              # [5 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        language.py                             # WHAT: schema: constraints.language. The language of the reply, as the model wrote it
                                                                #   (free text, not blank): the schema does not list languages.  DEFINES: class Language.
                                                                #   USED BY: domain/base_objects/llm (constraints).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 9 lines.
                        length.py                               # WHAT: schema: constraints.length. How long the reply is expected to be.  DEFINES:
                                                                #   class Length.  USED BY: domain/base_objects/llm (constraints).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 11 lines.
                        output_format.py                        # WHAT: schema: constraints.format. The structure the final output must have.  DEFINES:
                                                                #   class OutputFormat.  USED BY: domain/base_objects/llm (constraints).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 13 lines.
                        tone.py                                 # WHAT: schema: constraints.tone. The style of the reply.  DEFINES: class Tone.  USED
                                                                #   BY: domain/base_objects/llm (constraints).  TESTS: 1 test file(s) import it. SIZE: 12
                                                                #   lines.
                helpers/                                        # [2 files]
                    __init__.py                                 # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                    strip_markup.py                             # WHAT: The text without stray tags, and without the blanks they leave.  DEFINES: def
                                                                #   strip_markup().  USED BY: domain/base_objects/flow (flow_state).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 16 lines.
                mcp_routing/                                    # [4 files]
                    __init__.py                                 # Package file of `mcp_routing/` It re-exports: MCPRouting.
                    mcp_routing.py                              # WHAT: schema: mcp_routing. Which MCP servers a request needs; empty when it needs
                                                                #   none.  DEFINES: class MCPRouting (of, from_dict, requires_routing, to_dict).  USED BY:
                                                                #   domain/base_objects/flow (flow_state); domain/base_objects/llm (response).  TESTS: 0
                                                                #   test file(s) import it. SIZE: 32 lines.
                    value_objects/                              # [2 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        required_servers.py                     # WHAT: schema: mcp_routing.required_servers. The names of the MCP servers a request
                                                                #   needs; may be empty. A name is never blank. The schema lists two names (`filesystem`,
                                                                #   `system_internal`), left over from before the servers of `mcps/` existed. The valid
                                                                #   names are the configuration's and change with it, so the domain does not hold them as
                                                                #   an enum.  DEFINES: class RequiredServers.  USED BY: domain/base_objects/llm
                                                                #   (mcp_routing).  TESTS: 2 test file(s) import it. SIZE: 13 lines.
                missing_information/                            # [6 files]
                    __init__.py                                 # Package file of `missing_information/` It re-exports: MissingInformation.
                    missing_information.py                      # WHAT: schema: missing_information[]. ONE thing the plan still needs from the user; a
                                                                #   Response holds the list of them.  DEFINES: class MissingInformation (of, from_dict,
                                                                #   to_dict).  USED BY: domain/base_objects/flow (flow_state); domain/base_objects/llm
                                                                #   (response).  TESTS: 0 test file(s) import it. SIZE: 40 lines.
                    value_objects/                              # [4 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        blocking.py                             # WHAT: schema: missing_information[].blocking. True when the plan cannot go on until
                                                                #   the user gives the piece.  DEFINES: class Blocking.  USED BY: domain/base_objects/llm
                                                                #   (missing_information).  TESTS: 2 test file(s) import it. SIZE: 9 lines.
                        missing_field.py                        # WHAT: schema: missing_information[].field. The name of the piece of information that
                                                                #   is missing: not blank.  DEFINES: class MissingField.  USED BY: domain/base_objects/llm
                                                                #   (missing_information).  TESTS: 1 test file(s) import it. SIZE: 9 lines.
                        why_needed.py                           # WHAT: schema: missing_information[].why_needed. How the missing piece affects the
                                                                #   execution: not blank.  DEFINES: class WhyNeeded.  USED BY: domain/base_objects/llm
                                                                #   (missing_information).  TESTS: 1 test file(s) import it. SIZE: 9 lines.
                next_step/                                      # [9 files]
                    __init__.py                                 # Package file of `next_step/` It re-exports: NextStep.
                    next_step.py                                # WHAT: schema: next_step. The control flow of a run: its `status` says whether to go
                                                                #   on, ask the user, retry or stop. Only the status is always there; the rest is None
                                                                #   when the answer leaves it empty. `retry_action_id` is not in the repr: the repr of a
                                                                #   NextStep used to be pasted into some messages and that one did not appear in them.
                                                                #   DEFINES: class NextStep (of, from_dict, to_dict).  USED BY: domain/base_objects/flow
                                                                #   (flow_state); domain/base_objects/llm (response).  TESTS: 0 test file(s) import it.
                                                                #   SIZE: 95 lines.
                    value_objects/                              # [7 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        blocking_reason.py                      # WHAT: schema: next_step.blocking_reason. Why the run cannot go on when it is not ready
                                                                #   to execute: not blank.  DEFINES: class BlockingReason.  USED BY:
                                                                #   domain/base_objects/llm (next_step).  TESTS: 1 test file(s) import it. SIZE: 9 lines.
                        next_step_status.py                     # WHAT: schema: next_step.status. Where a run stands: the six values of the schema.
                                                                #   `awaiting_user_input` and `awaiting_confirmation` pause the flow, `retry` and `error`
                                                                #   ask for the step to run again.  DEFINES: class NextStepStatus.  USED BY:
                                                                #   domain/base_objects/flow (flow_state); domain/base_objects/llm (next_step).  TESTS: 2
                                                                #   test file(s) import it. SIZE: 15 lines.
                        ready_to_execute.py                     # WHAT: schema: next_step.ready_to_execute. True when the actions may run now, with
                                                                #   nothing more from outside.  DEFINES: class ReadyToExecute.  USED BY:
                                                                #   domain/base_objects/llm (next_step).  TESTS: 1 test file(s) import it. SIZE: 9 lines.
                        recommended_action.py                   # WHAT: schema: next_step.recommended_action. What the orchestrator should do next, as
                                                                #   an instruction: not blank.  DEFINES: class RecommendedAction.  USED BY:
                                                                #   domain/base_objects/llm (next_step).  TESTS: 1 test file(s) import it. SIZE: 9 lines.
                        requested_user_input.py                 # WHAT: schema: next_step.requested_user_input. What to ask the user when the status is
                                                                #   `awaiting_user_input`: at least one item.  DEFINES: class RequestedUserInput
                                                                #   (with_input).  USED BY: domain/base_objects/llm (next_step).  TESTS: 2 test file(s)
                                                                #   import it. SIZE: 14 lines.
                        retry_action_id.py                      # WHAT: schema: next_step.retry_action_id. The id of the action to run again when the
                                                                #   status is `retry`: not blank.  DEFINES: class RetryActionId.  USED BY:
                                                                #   domain/base_objects/llm (next_step).  TESTS: 1 test file(s) import it. SIZE: 9 lines.
                safety_and_validation/                          # [5 files]
                    __init__.py                                 # Package file of `safety_and_validation/` It re-exports: SafetyAndValidation.
                    safety_and_validation.py                    # WHAT: schema: safety_and_validation. The safety verdict of a plan: does it touch
                                                                #   sensitive data, and must the user agree before it runs.  DEFINES: class
                                                                #   SafetyAndValidation (of, from_dict, to_dict).  USED BY: domain/base_objects/flow
                                                                #   (flow_state); domain/base_objects/llm (response).  TESTS: 0 test file(s) import it.
                                                                #   SIZE: 36 lines.
                    value_objects/                              # [3 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        requires_confirmation.py                # WHAT: schema: safety_and_validation.requires_confirmation. True when the user must
                                                                #   agree explicitly before the plan runs.  DEFINES: class RequiresConfirmation.  USED BY:
                                                                #   domain/base_objects/llm (safety_and_validation).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 9 lines.
                        sensitive.py                            # WHAT: schema: safety_and_validation.sensitive. True when the request involves
                                                                #   sensitive or restricted content.  DEFINES: class Sensitive.  USED BY:
                                                                #   domain/base_objects/llm (safety_and_validation).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 9 lines.
                task_category/                                  # [6 files]
                    __init__.py                                 # Package file of `task_category/` It re-exports: TaskCategory.
                    task_category.py                            # WHAT: schema: task_category. How the triage classifies a request: the domain (it
                                                                #   decides which flow answers), the kind of work and how hard it is.  DEFINES: class
                                                                #   TaskCategory (of, from_dict, to_dict).  USED BY: domain/base_objects/flow
                                                                #   (flow_state); domain/base_objects/llm (response).  TESTS: 0 test file(s) import it.
                                                                #   SIZE: 40 lines.
                    value_objects/                              # [4 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        task_complexity.py                      # WHAT: schema: task_category.complexity. How hard a request is, by the depth of
                                                                #   reasoning and the number of steps.  DEFINES: class TaskComplexity.  USED BY:
                                                                #   domain/base_objects/llm (task_category).  TESTS: 1 test file(s) import it. SIZE: 11
                                                                #   lines.
                        task_domain.py                          # WHAT: schema: task_category.domain. The area of work a request belongs to.
                                                                #   `communication` and `movement` decide which flow answers.  DEFINES: class TaskDomain.
                                                                #   USED BY: domain/base_objects/llm (task_category).  TESTS: 2 test file(s) import it.
                                                                #   SIZE: 17 lines.
                        task_type.py                            # WHAT: schema: task_category.type. The kind of work a request asks for.  DEFINES: class
                                                                #   TaskType.  USED BY: domain/base_objects/llm (task_category).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 15 lines.
                user_goal/                                      # [5 files]
                    __init__.py                                 # Package file of `user_goal/` It re-exports: UserGoal.
                    user_goal.py                                # WHAT: schema: user_goal. What the user wants (`summary`) and the text that answers it
                                                                #   (`expected_outcome`): the reply the robot says.  DEFINES: class UserGoal (of,
                                                                #   from_dict, to_dict).  USED BY: domain/base_objects/flow (flow_state);
                                                                #   domain/base_objects/llm (response).  TESTS: 0 test file(s) import it. SIZE: 32 lines.
                    value_objects/                              # [3 files]
                        __init__.py                             # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                        expected_outcome.py                     # WHAT: schema: user_goal.expected_outcome. The result that would satisfy the user; the
                                                                #   last step writes the reply here. Not blank.  DEFINES: class ExpectedOutcome.  USED BY:
                                                                #   domain/base_objects/llm (user_goal).  TESTS: 1 test file(s) import it. SIZE: 9 lines.
                        summary.py                              # WHAT: schema: user_goal.summary. The goal of the user in one line: not blank.
                                                                #   DEFINES: class Summary.  USED BY: domain/base_objects/llm (user_goal).  TESTS: 2 test
                                                                #   file(s) import it. SIZE: 9 lines.
        mcp/                                                    # [19 files]
            __init__.py                                         # Package file of `mcp/` It re-exports: McpServer.
            mcp.py                                              # WHAT: An MCP server of `mcps/*.json`: how to reach it, which of its tools may be used,
                                                                #   and how its jobs are followed (ADR-011, ADR-018). The data of the file only. `${NAME}`
                                                                #   in a url or an argument is kept as written: reading the variable is the application's
                                                                #   job, as is knowing which transports the client can speak. A server that reaches over
                                                                #   the network needs a `url`, one that is a program needs a `command`.  DEFINES: class
                                                                #   McpServer (allows_tool, from_dict, many_from_dict, to_dict).  USED BY:
                                                                #   application/dtos (tools); application/engine/assembly (agent_assembler,
                                                                #   assembly_result).  TESTS: 3 test file(s) import it. SIZE: 117 lines.
            entities/                                           # [2 files]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
                tool_failures.py                                # WHAT: What one attempt of a step learned about its tool calls: did one end in a
                                                                #   failure that asking again cannot fix, and which calls were made. It collects while the
                                                                #   attempt runs, so it is not frozen. How it reaches the code that makes the calls (the
                                                                #   old one used a context variable) is the application's business; here it is the data
                                                                #   and the two things that can happen to it.  DEFINES: class ToolFailures (report_final,
                                                                #   add_call).  USED BY: application/gateways/tools (context_tool_activity).  TESTS: 1
                                                                #   test file(s) import it. SIZE: 25 lines.
            helpers/                                            # [4 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                action_outputs.py                               # WHAT: `base` plus the results of the actions this one needs (and of its subactions,
                                                                #   when it has any). `base` is not changed.  DEFINES: def with_outputs().  USED BY:
                                                                #   application/engine/steps (named_functions).  TESTS: 1 test file(s) import it. SIZE: 10
                                                                #   lines.
                contract_shape.py                               # WHAT: Whether an answer already starts with the `key: value` lines of the tool
                                                                #   contract, so no model has to clean it.  DEFINES: def has_contract_shape().  USED BY:
                                                                #   application/engine/steps (tool_result_cleaner).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 10 lines.
                read_only_check.py                              # WHAT: Why the fast path does not run a tool, or None when it may (ADR-019, T-08.4). It
                                                                #   runs only tools that change nothing. `offered` is the tool as one of the servers of
                                                                #   the step lists it (the step's scope already applied), or None when none does. A tool
                                                                #   no server lists is refused as not offered, which is not the same as not read-only; a
                                                                #   tool that does not say it is read-only is not.  DEFINES: def read_only_refusal().
                                                                #   USED BY: application/gateways/tools (direct_tool_call).  TESTS: 3 test file(s) import
                                                                #   it. SIZE: 19 lines.
            value_objects/                                      # [11 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                direct_call.py                                  # WHAT: The call an action describes: the tool and its arguments, as the plan wrote
                                                                #   them. A call whose tool and arguments are decided is made by code, not by a model that
                                                                #   rewrites the answer (ADR-019). It names no server and no tool of any server in
                                                                #   particular. The arguments may hold a customer's data: never logged.  DEFINES: class
                                                                #   DirectCall (of, of_action).  USED BY: application/engine/steps (mcp_action,
                                                                #   tool_caller); application/gateways/tools (direct_tool_call).  TESTS: 3 test file(s)
                                                                #   import it. SIZE: 50 lines.
                job_settings.py                                 # WHAT: How a server's job answers are followed (ADR-018): the protocol that finds the
                                                                #   jobs in an answer, the tool that reads a job and the one that cancels it, and the
                                                                #   tools that are called again instead of read. Which protocol names exist
                                                                #   (`dynamics_v1`, `dynamics_pending`...) is for the code that follows jobs to say; here
                                                                #   a protocol is a name, and `none` needs nothing else. Any other protocol needs a read
                                                                #   tool.  DEFINES: class JobSettings (follows_jobs, named_tools, from_config, to_config).
                                                                #   USED BY: domain/base_objects/mcp (mcp).  TESTS: 2 test file(s) import it. SIZE: 85
                                                                #   lines.
                server_name.py                                  # WHAT: The name of an MCP server: the key it has in its file of `mcps/`, and the name a
                                                                #   profile and a plan use for it. Not blank.  DEFINES: class ServerName.  USED BY:
                                                                #   domain/base_objects/mcp (mcp).  TESTS: 1 test file(s) import it. SIZE: 9 lines.
                tool_answer.py                                  # WHAT: What a tool call gave back: its text and whether it is an error. An error answer
                                                                #   may be empty, so the text is not checked for blanks. It replaces the dictionary
                                                                #   `{"result": text, "is_error": False}` or `{"error": text, "is_error": True}` of the
                                                                #   old port. It holds a tool answer: no log line, metric or span holds it.  DEFINES:
                                                                #   class ToolAnswer (success, failure).  USED BY: application/dtos (tools).  TESTS: 1
                                                                #   test file(s) import it. SIZE: 32 lines.
                tool_call_record.py                             # WHAT: One tool call, as the metrics and the usage report see it: the tool, how it
                                                                #   ended, how long it took and how many tries. Never the arguments or the answer.
                                                                #   DEFINES: class ToolCallRecord (of, to_dict).  USED BY: application/dtos (tools,
                                                                #   usage); domain/base_objects/mcp (tool_failures); domain/base_objects/session
                                                                #   (session_metrics).  TESTS: 2 test file(s) import it. SIZE: 52 lines.
                tool_limit.py                                   # WHAT: Which tools ONE level allows (a profile, a flow, a step: PR-005 section 5,
                                                                #   T-05.13): whole servers and/or single tools. A tool is written `server.tool`, or as a
                                                                #   bare name that is the tool of whichever server has it. A level that names nothing sets
                                                                #   no limit (it is not a ToolLimit at all); a level that names an empty list allows no
                                                                #   tool. The tools a step may use are those every level that is set allows.  DEFINES:
                                                                #   class ToolLimit (of, from_value, to_dict, allows, may_use).  USED BY:
                                                                #   application/gateways/tools (tool_scopes); domain/base_objects/flow (flow, step_ref);
                                                                #   domain/base_objects/mcp (tool_scope); domain/base_objects/profile (profile,
                                                                #   flow_override, step_override); domain/base_objects/step (step);
                                                                #   domain/operations/assembly (check_tool_names).  TESTS: 3 test file(s) import it. SIZE:
                                                                #   77 lines.
                tool_outcome.py                                 # WHAT: How a tool call ended. A tool error is read from `error (<kind>): ...` (`input`,
                                                                #   `not_found`, `retry_later`, `source_problem`, `internal`); `timeout` and `transport`
                                                                #   are the call that did not finish or reach the server.  DEFINES: class ToolOutcome.
                                                                #   USED BY: application/dtos (tools); domain/base_objects/mcp (tool_call_record).  TESTS:
                                                                #   2 test file(s) import it. SIZE: 22 lines.
                tool_scope.py                                   # WHAT: The limits that apply to a step, one per level that is set. A tool is allowed
                                                                #   when every limit allows it; no limit at all allows every tool.  DEFINES: class
                                                                #   ToolScope (of, unlimited, allows, may_use).  USED BY: application/dtos (tools).
                                                                #   TESTS: 2 test file(s) import it. SIZE: 40 lines.
                tool_wait_budget.py                             # WHAT: How long the tool calls of one message may wait in total (the sum of their
                                                                #   durations), and how much of it is spent. Immutable: spending gives a new budget.
                                                                #   Sharing one budget between the calls of a message (the old code kept a counter behind
                                                                #   a lock and a context variable) is the application's job; the domain holds the numbers
                                                                #   and the arithmetic.  DEFINES: class ToolWaitBudget (remaining, after_spending).  USED
                                                                #   BY: application/gateways/tools (wait_budget_holder).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 52 lines.
                transport.py                                    # WHAT: How an MCP server is reached: over the network by `sse` or `streamable_http`
                                                                #   (they need a url), or as a program by `stdio` (it needs a command). Which of them the
                                                                #   client can speak is not the domain's to say: the files of `mcps/` hold all three, and
                                                                #   the client ignores the one it cannot use.  DEFINES: class Transport (reaches_by_url).
                                                                #   USED BY: domain/base_objects/mcp (mcp).  TESTS: 1 test file(s) import it. SIZE: 18
                                                                #   lines.
        model_set/                                              # [9 files]
            __init__.py                                         # Package file of `model_set/` It re-exports: ModelSet.
            model_set.py                                        # WHAT: A named table of which models answer which step: `default` for the steps that
                                                                #   say nothing, and one ordered list per step. A list is the models a step may use, the
                                                                #   first answers and the next ones are the fallback after a lack of capacity (ADR-014).
                                                                #   DEFINES: class ModelSet (models_for, from_dict, from_file, to_dict).  USED BY:
                                                                #   application/engine/assembly (build_config_objects);
                                                                #   domain/base_objects/agent_configuration (agent_configuration, config_objects);
                                                                #   domain/operations/assembly (check_profile_references, check_step_names);
                                                                #   domain/operations/models (model_chooser, resolve_models).  TESTS: 5 test file(s)
                                                                #   import it. SIZE: 92 lines.
            entities/                                           # [2 files]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
                price_list.py                                   # WHAT: The price of every model the service knows, by model id. A model with no price
                                                                #   has no cost (None), not a free one.  DEFINES: class PriceList (price_of, from_dict,
                                                                #   merged_with).  USED BY: application/engine/metrics (message_metrics);
                                                                #   application/engine/session (message_service); application/gateways/files
                                                                #   (price_list_loader); scripts/run_profile.  TESTS: 10 test file(s) import it. SIZE: 48
                                                                #   lines.
            value_objects/                                      # [5 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                fallback_list.py                                # WHAT: The models a step may use, in order: the first answers, the next ones replace it
                                                                #   when it is out of capacity (ADR-014). Never empty; every model is one of the catalog
                                                                #   (`known_models`); a model is not listed twice, because the same model as its own
                                                                #   fallback would repeat the failure.  DEFINES: class FallbackList (of, first, fallbacks,
                                                                #   ids).  USED BY: application/engine/llm (step_caller); application/engine/steps
                                                                #   (answer_checker_prompt); domain/base_objects/model_set (model_set, model_choice);
                                                                #   domain/base_objects/step (step); domain/operations/models (model_chooser,
                                                                #   resolve_models); domain/operations/prompting (clarification_prompt).  TESTS: 5 test
                                                                #   file(s) import it. SIZE: 66 lines.
                model_choice.py                                 # WHAT: What one level of a profile or a flow says about models (its `models`): an
                                                                #   ordered list of model ids, or the name of a model set. One or the other, never both.
                                                                #   That the set exists, and which step each level applies to, is for the code that
                                                                #   resolves the models of a step (operations/models); this only says what the level
                                                                #   wrote.  DEFINES: class ModelChoice (from_value, to_value).  USED BY:
                                                                #   domain/base_objects/flow (flow); domain/base_objects/profile (profile, flow_override,
                                                                #   step_override); domain/operations/assembly (check_profile_references);
                                                                #   domain/operations/models (resolve_models).  TESTS: 1 test file(s) import it. SIZE: 39
                                                                #   lines.
                model_price.py                                  # WHAT: What a model costs, in US dollars per million tokens: one price for what is sent
                                                                #   and one for what is written. Zero or more, finite. The files of `config/` also carry
                                                                #   notes, ratings and (for the models that think) how many tokens are billed per visible
                                                                #   output token; that is for the cost tables, not for the cost of a call, and is not
                                                                #   here.  DEFINES: class ModelPrice (from_entry).  USED BY: domain/base_objects/model_set
                                                                #   (price_list); domain/operations/metrics (cost_of_call).  TESTS: 5 test file(s) import
                                                                #   it. SIZE: 42 lines.
                model_set_name.py                               # WHAT: The name of a model set, as the file `model_sets/<name>.json` and a profile call
                                                                #   it: not blank.  DEFINES: class ModelSetName.  USED BY: domain/base_objects/model_set
                                                                #   (model_set, model_choice); scripts/tables/model_table.  TESTS: 1 test file(s) import
                                                                #   it. SIZE: 11 lines.
        movement/                                               # [11 files]
            __init__.py                                         # Package file of `movement/` It re-exports: Movement.
            movement.py                                         # WHAT: One arm movement of a sequence: which arm, how many degrees, and in which
                                                                #   direction. `degrees` is signed, so "left 90" followed by "left -90" brings the arm
                                                                #   back. `pause_seconds` is how long to wait after the previous movement ends before this
                                                                #   one starts (0 = at once); only an expressive gesture uses it.  DEFINES: class Movement
                                                                #   (from_model_item).  USED BY: application/dtos (message_received_response_dto);
                                                                #   domain/base_objects/flow (expression_flow_state, flow_result, motion_flow_state);
                                                                #   domain/base_objects/movement (gesture); domain/operations/flow (emotion_result,
                                                                #   motion_plan_result); domain/operations/gesture (build_gesture, gesture_seconds);
                                                                #   domain/operations/movement (refuse_movements).  TESTS: 3 test file(s) import it. SIZE:
                                                                #   45 lines.
            entities/                                           # [2 files]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
                gesture.py                                      # WHAT: The arm movements that go with a spoken reply, in order, each with the pause
                                                                #   before it (`pause_seconds`). It is only the result: how it is built (random, shaped by
                                                                #   an emotion) is operations/gesture. What it promises is that every arm ends where it
                                                                #   started, which `returns_every_arm` tells.  DEFINES: class Gesture (net_rotation,
                                                                #   returns_every_arm).  USED BY: domain/operations/gesture (build_gesture).  TESTS: 3
                                                                #   test file(s) import it. SIZE: 45 lines.
            value_objects/                                      # [7 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                arm.py                                          # WHAT: The arms the robot has.  DEFINES: class Arm.  USED BY:
                                                                #   domain/base_objects/movement (gesture); domain/operations/gesture (build_gesture);
                                                                #   domain/operations/movement (refusal_texts, refuse_movements).  TESTS: 3 test file(s)
                                                                #   import it. SIZE: 13 lines.
                direction.py                                    # WHAT: The two ways an arm turns.  DEFINES: class Direction.  USED BY:
                                                                #   domain/base_objects/movement (gesture, movement); domain/operations/gesture
                                                                #   (build_gesture); domain/operations/movement (refusal_texts, refuse_movements).  TESTS:
                                                                #   2 test file(s) import it. SIZE: 14 lines.
                emotion.py                                      # WHAT: The emotion a gesture expresses: the eight values of
                                                                #   `schema/response/expression/emotion.schema.json`. `calm` is the one to use when there
                                                                #   is no clear emotion.  DEFINES: class Emotion.  USED BY: domain/base_objects/flow
                                                                #   (expression_flow_state); domain/operations/flow (emotion_result);
                                                                #   domain/operations/gesture (build_gesture).  TESTS: 7 test file(s) import it. SIZE: 20
                                                                #   lines.
                intensity.py                                    # WHAT: How strong an emotion is: a whole number from 1 (barely there) to 5 (very
                                                                #   strong), the enum of `schema/response/expression/intensity.schema.json`.  DEFINES:
                                                                #   class Intensity.  USED BY: domain/base_objects/flow (expression_flow_state);
                                                                #   domain/operations/flow (emotion_result); domain/operations/gesture (build_gesture).
                                                                #   TESTS: 6 test file(s) import it. SIZE: 30 lines.
                movement_limits.py                              # WHAT: How much the robot may be asked to move in one go. The rule that applies them is
                                                                #   operations/movement.  DEFINES: class MovementLimits.  USED BY: application/engine/flow
                                                                #   (flow_builder); application/engine/steps (code_step_context, gesture_builder,
                                                                #   motion_validator); domain/operations/gesture (build_gesture);
                                                                #   domain/operations/movement (refusal_texts, refuse_movements).  TESTS: 5 test file(s)
                                                                #   import it. SIZE: 41 lines.
                speech_rate.py                                  # WHAT: How fast the robot talks, in characters per second: a finite number above zero.
                                                                #   The variable that can change it (AI_AGENT_SPEECH_CHARS_PER_SECOND) is read by the
                                                                #   application; the domain holds the default.  DEFINES: class SpeechRate (seconds_for).
                                                                #   USED BY: application/gateways/settings (agent_settings).  TESTS: 2 test file(s) import
                                                                #   it. SIZE: 37 lines.
        profile/                                                # [20 files]
            __init__.py                                         # Package file of `profile/` It re-exports: Profile.
            profile.py                                          # WHAT: The DECLARATION of a profile (a `profiles/<name>.json`): what a client asks for.
                                                                #   A request runs ONE profile. A profile runs one flow, either a flow file it names
                                                                #   (`flow`) or its own steps written in the profile (`own_flow`, an anonymous flow named
                                                                #   like the profile); never both. Around the flow it holds the models (`models`, a set
                                                                #   name or a list), the tools it may reach (`tools`;  DEFINES: class Profile (flow_name,
                                                                #   has_own_steps, flow_change, check_waiting_run, compute_hash, ...).  USED BY:
                                                                #   application/engine/assembly (build_config_objects); application/engine/flow
                                                                #   (flow_builder); application/engine/profile (profile_gate, state_inputs);
                                                                #   application/gateways/files (prompt_reader); application/gateways/tools (tool_scopes);
                                                                #   domain/base_objects/agent_configuration (agent_configuration, config_objects);
                                                                #   domain/base_objects/profile (decide_access); +3 more places.  TESTS: 14 test file(s)
                                                                #   import it. SIZE: 323 lines.
            entities/                                           # [1 file]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
            errors/                                             # [3 files]
                __init__.py                                     # Package marker of `errors/` (empty): makes the folder importable; holds no code.
                inputs_error.py                                 # WHAT: The `inputs` of a request are missing or invalid. `code` is what the API answers
                                                                #   (`MISSING_INPUT` or `INVALID_INPUT`); the message never holds the value the client
                                                                #   sent.  DEFINES: class InputsError.  USED BY: application/engine/session
                                                                #   (message_service); domain/base_objects/profile (input_needs); domain/operations/inputs
                                                                #   (inputs_reader).  TESTS: 2 test file(s) import it. SIZE: 18 lines.
                profile_mismatch.py                             # WHAT: The run waiting for the user belongs to another flow than the one of the profile
                                                                #   asked (the API answers PROFILE_MISMATCH).  DEFINES: class ProfileMismatch.  USED BY:
                                                                #   domain/base_objects/profile (profile).  TESTS: 3 test file(s) import it. SIZE: 8
                                                                #   lines.
            helpers/                                            # [2 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                decide_access.py                                # WHAT: May a request that asked for `name` with `token` run `profile`? `profile` is
                                                                #   what the registry has under that name: None for an unknown or a disabled profile.
                                                                #   `default` needs no token. The others need the right one. An unknown profile, a
                                                                #   disabled one and a wrong token are the same refusal for the client; the reason is only
                                                                #   for the log and never holds the token.  DEFINES: def decide_access().  USED BY:
                                                                #   application/engine/profile (profile_gate).  TESTS: 1 test file(s) import it. SIZE: 30
                                                                #   lines.
            value_objects/                                      # [12 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                access_decision.py                              # WHAT: Whether a request may run the profile it asked for: allowed (no reason), or
                                                                #   refused with the reason that goes to the log.  DEFINES: class AccessDecision (granted,
                                                                #   refused, allowed).  USED BY: domain/base_objects/profile (decide_access).  TESTS: 1
                                                                #   test file(s) import it. SIZE: 32 lines.
                access_reason.py                                # WHAT: Why a request was refused a profile. For the LOG only: the client gets one
                                                                #   generic answer (`INVALID_PROFILE`) whatever the reason, so it cannot tell an unknown
                                                                #   profile from a wrong token. It never holds the token.  DEFINES: class AccessReason.
                                                                #   USED BY: application/engine/profile (profile_gate); domain/base_objects/profile
                                                                #   (decide_access, access_decision).  TESTS: 1 test file(s) import it. SIZE: 13 lines.
                default_return.py                               # WHAT: What the answer of a profile carries when the request does not say `return`:
                                                                #   only the text to say (`text`, the default), or the whole `Response` of the run, with
                                                                #   its classification and actions (`full`). A `return` in the request overrides it.
                                                                #   DEFINES: class DefaultReturn.  USED BY: domain/base_objects/profile (profile).  TESTS:
                                                                #   1 test file(s) import it. SIZE: 12 lines.
                flow_override.py                                # WHAT: What a profile changes about ONE flow (`flows.<flow>`): the models of the whole
                                                                #   flow, the tools it may use, and the models of single steps of it
                                                                #   (`steps.<step>.models`, the most specific level of all). The steps are kept by name;
                                                                #   that the flow and the steps exist is a rule over the profile and the flows together
                                                                #   (operations/assembly).  DEFINES: class FlowOverride (from_dict, to_dict).  USED BY:
                                                                #   domain/base_objects/profile (profile).  TESTS: 1 test file(s) import it. SIZE: 71
                                                                #   lines.
                input_needs.py                                  # WHAT: The fields of the state a client may hand to a profile in `inputs` (what an
                                                                #   earlier profile already found, when the client chains them). `requires` must come with
                                                                #   the request (a missing one is refused with MISSING_INPUT before any model is called);
                                                                #   `accepts` may come; a field in neither list is refused with INVALID_INPUT. A profile
                                                                #   with no `inputs` takes none.  DEFINES: class InputNeeds (required_names,
                                                                #   accepted_names, allowed_names, is_empty, from_dict, ...).  USED BY:
                                                                #   application/engine/profile (state_inputs); domain/base_objects/profile (profile);
                                                                #   domain/operations/inputs (inputs_reader).  TESTS: 2 test file(s) import it. SIZE: 148
                                                                #   lines.
                profile_hash.py                                 # WHAT: The SHA-256 of what a profile is made of (its file without the token hash and
                                                                #   the `tested` note, the flow it runs, the model set it names and the text of its prompt
                                                                #   overrides). A model, a step, a tool or a prompt that changes changes it; a token does
                                                                #   not. `helpers/compute_profile_hash.py` makes it.  DEFINES: class ProfileHash.  USED
                                                                #   BY: domain/base_objects/profile (profile).  TESTS: 1 test file(s) import it. SIZE: 11
                                                                #   lines.
                profile_name.py                                 # WHAT: The public name of a profile, what a client sends in `profile` and the name of
                                                                #   its file: lower-case letters, digits and `_`, starting with a letter or a digit. It is
                                                                #   not an enum: a profile is a file, and a new file is a new profile.  DEFINES: class
                                                                #   ProfileName (is_default).  USED BY: application/engine/flow
                                                                #   (resolve_waiting_question); application/engine/profile (profile_gate);
                                                                #   domain/base_objects/profile (decide_access, profile); domain/base_objects/session
                                                                #   (pause, session).  TESTS: 5 test file(s) import it. SIZE: 31 lines.
                profile_settings.py                             # WHAT: The numbers a profile may set for itself: how many turns of history it keeps and
                                                                #   how many MCP calls one message may make (`0` is no limit). Applied by the application
                                                                #   (Q13-7, T-10.10/T-10.11): the number a profile sets wins over `AI_AGENT_HISTORY_TURNS`
                                                                #   and `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE`. A setting the profile does not make is
                                                                #   `None`.  DEFINES: class ProfileSettings (is_empty, from_dict, to_dict).  USED BY:
                                                                #   domain/base_objects/profile (profile).  TESTS: 2 test file(s) import it. SIZE: 61
                                                                #   lines.
                step_override.py                                # WHAT: What a profile changes about ONE step in every flow it runs
                                                                #   (`overrides.<step>`): its models, the tools it may use, and its prompt. The prompt is
                                                                #   changed with a reference to a text (`prompt_replace` takes the place of the step's
                                                                #   prompt, `prompt_append` goes after it); the text itself is read by the application.
                                                                #   The answer schema is the step's and a profile cannot change it.  DEFINES: class
                                                                #   StepOverride (changes_prompt, from_dict, to_dict).  USED BY:
                                                                #   domain/base_objects/profile (profile).  TESTS: 1 test file(s) import it. SIZE: 68
                                                                #   lines.
                tested_on.py                                    # WHAT: The day of the last real run of a profile (`tested`, written as `YYYY-MM-DD` by
                                                                #   `scripts/run_profile.py`). A note for people: it is not part of the profile hash and
                                                                #   changes nothing a profile does.  DEFINES: class TestedOn.  USED BY:
                                                                #   domain/base_objects/profile (profile).  TESTS: 2 test file(s) import it. SIZE: 27
                                                                #   lines.
                token_hash.py                                   # WHAT: The SHA-256 of the token a client must send to use a profile (`token_sha256` of
                                                                #   the file). The token itself is never stored. The token is a check against a mistake,
                                                                #   not access control (Q08-8): anyone who knows it can use the profile.  DEFINES: class
                                                                #   TokenHash (is_placeholder, of_token, matches).  USED BY: domain/base_objects/profile
                                                                #   (decide_access, profile).  TESTS: 2 test file(s) import it. SIZE: 41 lines.
        prompt/                                                 # [7 files]
            __init__.py                                         # Package file of `prompt/` It re-exports: Prompt.
            prompt.py                                           # WHAT: The text of a step's prompt and, when it is known, where it came from (a file
                                                                #   under prompts/ or text written in a profile). A step with no prompt text has no Prompt
                                                                #   at all, so the text is never blank.  DEFINES: class Prompt.  USED BY:
                                                                #   application/gateways/files (prompt_reader); domain/base_objects/agent_configuration
                                                                #   (agent_configuration).  TESTS: 3 test file(s) import it. SIZE: 22 lines.
            entities/                                           # [1 file]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
            value_objects/                                      # [4 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                prompt_override.py                              # WHAT: What a profile may do to the prompt of one step: replace the step's prompt text,
                                                                #   add text after it, or both. `overrides.<step>.prompt_replace` and `prompt_append` in a
                                                                #   profile. The answer schema is the step's and a profile cannot change it, so a
                                                                #   replacement never changes the format the answer is read in. The generic rules, the
                                                                #   capabilities and the date stay in front of every prompt.  DEFINES: class
                                                                #   PromptOverride (apply).  USED BY: application/engine/assembly (assembly_result);
                                                                #   application/engine/flow (flow_builder); application/engine/llm (request_builder,
                                                                #   step_caller, system_prompt_builder); application/gateways/files (prompt_reader);
                                                                #   domain/base_objects/profile (profile); domain/operations/assembly (profile_hash_book);
                                                                #   domain/operations/prompting (build_system_prompt).  TESTS: 9 test file(s) import it.
                                                                #   SIZE: 42 lines.
                prompt_ref.py                                   # WHAT: Where a prompt text comes from: a file under prompts/ (`file`) or text written
                                                                #   in the profile itself (`text`), never both. The text is never built from a request.
                                                                #   Reading the file is not done here: the application reads it through its source.
                                                                #   DEFINES: class PromptRef (from_dict, to_dict).  USED BY: application/gateways/files
                                                                #   (prompt_reader); domain/base_objects/profile (step_override);
                                                                #   domain/base_objects/prompt (prompt); domain/base_objects/step (step).  TESTS: 2 test
                                                                #   file(s) import it. SIZE: 51 lines.
                schema_ref.py                                   # WHAT: A schema property a step uses: the file (relative to schema/response/) and the
                                                                #   top-level key inside it.  DEFINES: class SchemaRef.  USED BY: domain/base_objects/step
                                                                #   (answer_piece).  TESTS: 3 test file(s) import it. SIZE: 19 lines.
        session/                                                # [16 files]
            __init__.py                                         # Package file of `session/` It re-exports: Session.
            session.py                                          # WHAT: One started session: who it belongs to, the last requests it remembers and, when
                                                                #   a run stopped to ask the user something, the question it waits for. The aggregate the
                                                                #   service keeps in memory (lost on restart). Its parts are objects: the `User`, the
                                                                #   `History` and the `Pause` (the old session had the pause as three loose fields).
                                                                #   DEFINES: class Session (start, waiting_run, messages, remember, wait_for, ...).  USED
                                                                #   BY: application/engine/flow (resolve_waiting_question); application/engine/session
                                                                #   (session_registry, session_service).  TESTS: 2 test file(s) import it. SIZE: 96 lines.
            entities/                                           # [4 files]
                __init__.py                                     # Package marker of `entities/` (empty): makes the folder importable; holds no code.
                history.py                                      # WHAT: What a session remembers: one HistoryEntry per request, oldest first. It keeps
                                                                #   only the last `limit` requests. Holds the user's words: never logged.  DEFINES: class
                                                                #   History (remember, messages).  USED BY: domain/base_objects/session (session).  TESTS:
                                                                #   1 test file(s) import it. SIZE: 32 lines.
                pause.py                                        # WHAT: A question a session is waiting an answer to: the run that stopped, the id of
                                                                #   the question and the profile that asked it. The old session kept these as three loose
                                                                #   fields (`paused`, `pause_id`, `paused_profile`) that were always set and cleared
                                                                #   together; one object cannot be half set. The answer must carry the `pause_id` and name
                                                                #   the same profile. It holds the user's words (in the run): never logged.  DEFINES:
                                                                #   class Pause.  USED BY: application/engine/session (message_service);
                                                                #   domain/base_objects/session (session).  TESTS: 2 test file(s) import it. SIZE: 29
                                                                #   lines.
                session_metrics.py                              # WHAT: The records of the calls made while a session runs, in order: one RequestRecord
                                                                #   per LLM call and one ToolCallRecord per MCP tool call. DATA only. The roll-ups (the
                                                                #   tokens by profile, flow, step or model, the durations, the cost of a message) are
                                                                #   `operations/metrics` (T-09.9); the usage report, the clock, the lock and the log line
                                                                #   of each call belong to the application.  DEFINES: class SessionMetrics (add_request,
                                                                #   add_tool_call).  USED BY: application/engine/metrics (message_metrics).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 31 lines.
            errors/                                             # [2 files]
                __init__.py                                     # Package marker of `errors/` (empty): makes the folder importable; holds no code.
                session_not_found.py                            # WHAT: No started session has that id (the service was restarted, or the id is wrong).
                                                                #   The API answers `SESSION_NOT_FOUND`: the client starts a new session and retries the
                                                                #   message once. Any other error is a real failure.  DEFINES: class SessionNotFound.
                                                                #   USED BY: nothing in production code (see tests).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 18 lines.
            value_objects/                                      # [8 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                history_entry.py                                # WHAT: What a session remembers of ONE request: the words of the user, the reply that
                                                                #   was sent and, when the run had one, the structured Response. `reply` may be empty (a
                                                                #   movement that went ahead in silence); `response` is None for an exchange remembered as
                                                                #   text only. The steps read the entries as messages (`helpers/history_messages.py`). It
                                                                #   holds the user's words: no log line, metric or span ever holds a HistoryEntry.
                                                                #   DEFINES: class HistoryEntry (messages).  USED BY: domain/base_objects/session
                                                                #   (history).  TESTS: 2 test file(s) import it. SIZE: 37 lines.
                history_limit.py                                # WHAT: How many REQUESTS a session remembers (not messages: a request with no reply is
                                                                #   still one). Zero remembers nothing. The number is the value of
                                                                #   `AI_AGENT_HISTORY_TURNS` (or of `settings.history_turns` of a profile); reading it is
                                                                #   the application's.  DEFINES: class HistoryLimit.  USED BY:
                                                                #   application/gateways/settings (agent_settings); domain/base_objects/session (history,
                                                                #   session).  TESTS: 2 test file(s) import it. SIZE: 21 lines.
                pause_id.py                                     # WHAT: The id of a question the service is waiting an answer to: the answer must carry
                                                                #   it back, so a late or foreign answer is not taken for the right one. Making one is the
                                                                #   application's (a random id); here it is only a text that is not blank.  DEFINES: class
                                                                #   PauseId.  USED BY: application/engine/flow (resolve_waiting_question);
                                                                #   application/engine/session (message_service); domain/base_objects/session (pause,
                                                                #   session).  TESTS: 2 test file(s) import it. SIZE: 11 lines.
                pause_refusal.py                                # WHAT: Why a message that carries a `pause_id` cannot answer the waiting question. The
                                                                #   HTTP layer turns them into `PAUSE_NOT_FOUND` and `PROFILE_MISMATCH`.  DEFINES: class
                                                                #   PauseRefusal.  USED BY: application/engine/flow (resolve_waiting_question);
                                                                #   application/engine/session (message_service); domain/base_objects/session (session,
                                                                #   pause_resolution).  TESTS: 2 test file(s) import it. SIZE: 11 lines.
                pause_resolution.py                             # WHAT: What a message does to the question that is waiting: it answers it (`run` is the
                                                                #   run to resume), it throws it away (`discarded`), it is refused (`refusal`), or nothing
                                                                #   was waiting and nothing happens (all empty). A refusal or a discard never resumes a
                                                                #   run.  DEFINES: class PauseResolution.  USED BY: application/engine/flow
                                                                #   (resolve_waiting_question); domain/base_objects/session (session).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 32 lines.
                session_id.py                                   # WHAT: The id of a started session, as the client holds it. Making one (a random id) is
                                                                #   the application's; here it is only a text that is not blank.  DEFINES: class
                                                                #   SessionId.  USED BY: domain/base_objects/session (session).  TESTS: 2 test file(s)
                                                                #   import it. SIZE: 9 lines.
                session_name.py                                 # WHAT: The name of the chat a session belongs to: it groups the messages of one chat in
                                                                #   the cost tracker. A session may have none.  DEFINES: class SessionName (of).  USED BY:
                                                                #   domain/base_objects/session (session).  TESTS: 2 test file(s) import it. SIZE: 18
                                                                #   lines.
        step/                                                   # [14 files]
            __init__.py                                         # Package file of `step/` It re-exports: Step.
            step.py                                             # WHAT: The DECLARATION of a step (a `step_defs/<name>.json`): what it is called, what
                                                                #   runs it, what it reads from the state and writes back, and, for the steps that call a
                                                                #   model, its prompt, its default models, the intent it sends and the shape of its
                                                                #   answer. It runs nothing and calls nothing: how a step is built and run from it is the
                                                                #   application's.  DEFINES: class Step (from_dict, to_dict).  USED BY:
                                                                #   application/engine/assembly (build_config_objects, check_known_names);
                                                                #   application/engine/llm (step_caller); application/engine/steps (action_asker,
                                                                #   action_executor, code_step_context, code_steps, +3); application/gateways/files
                                                                #   (file_existence_check, prompt_reader); domain/base_objects/agent_configuration
                                                                #   (agent_configuration, config_objects); domain/operations/assembly (check_data_flow,
                                                                #   check_profile_references, check_step_names).  TESTS: 10 test file(s) import it. SIZE:
                                                                #   258 lines.
            value_objects/                                      # [12 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                answer_piece.py                                 # WHAT: One part of the answer of an LLM step: the name it has in the answer and the
                                                                #   property of `schema/response/` it is (a file and a key in it). `mcp_servers` is set on
                                                                #   the piece whose schema must name the MCP servers (the actions): true for every server
                                                                #   the step may use, `"read_only"` for those with a tool that changes nothing.  DEFINES:
                                                                #   class AnswerPiece (from_dict, to_dict).  USED BY: domain/base_objects/step
                                                                #   (answer_pieces).  TESTS: 2 test file(s) import it. SIZE: 57 lines.
                answer_pieces.py                                # WHAT: What a step's answer is made of (`answer` of its declaration): pieces of
                                                                #   `schema/response/` (and which of them are `required`), or one whole `schema_file` (the
                                                                #   actions schema of the steps run once per action). One form or the other, never both.
                                                                #   That the files and keys exist is the application's check (it reads
                                                                #   `schema/response/`).  DEFINES: class AnswerPieces (names, from_dict, to_dict).  USED
                                                                #   BY: application/engine/llm (answer_schema); domain/base_objects/step (step).  TESTS: 2
                                                                #   test file(s) import it. SIZE: 78 lines.
                format_name.py                                  # WHAT: The name of the format of a step's answer (`format_name`): the name the provider
                                                                #   shows for the schema, and the one the scripted tests key on. Not blank.  DEFINES:
                                                                #   class FormatName.  USED BY: domain/base_objects/step (step).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 9 lines.
                function_name.py                                # WHAT: The NAME of a function the runtime provides: a code step's own function
                                                                #   (`function`) or one of the slots of an LLM step (`functions`). Which names exist is
                                                                #   the application's (its table of functions); the domain keeps the name.  DEFINES: class
                                                                #   FunctionName.  USED BY: domain/base_objects/step (step, step_functions).  TESTS: 2
                                                                #   test file(s) import it. SIZE: 12 lines.
                state_field.py                                  # WHAT: The NAME of a field of the state a flow carries (`message`, `actions`,
                                                                #   `next_step`...): what a step reads and writes. That the name is one of the closed
                                                                #   catalog (`config/state_fields.json`) is a rule over steps and the state together
                                                                #   (operations/assembly); a test keeps the catalog equal to the fields of the state
                                                                #   classes.  DEFINES: class StateField.  USED BY: domain/base_objects/profile (profile,
                                                                #   input_needs); domain/base_objects/step (step, step_read).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 14 lines.
                step_functions.py                               # WHAT: The functions an LLM step names when a plain list of fields is not enough
                                                                #   (`functions` of its declaration): `input` builds what the model is told, `apply`
                                                                #   writes its answer to the state, `extra` adds to the context of a step run once per
                                                                #   action. Each is optional.  DEFINES: class StepFunctions (from_dict, to_dict,
                                                                #   is_empty).  USED BY: domain/base_objects/step (step).  TESTS: 2 test file(s) import
                                                                #   it. SIZE: 39 lines.
                step_group.py                                   # WHAT: The family a step belongs to (`group` of its declaration): the flow it was
                                                                #   written for, or `common` for what two flows share. `rank` is the order the tables list
                                                                #   the groups in, and the text groups (rank 0) are the ones the cost and budget tables
                                                                #   cover.  DEFINES: class StepGroup (rank, is_text).  USED BY: domain/base_objects/step
                                                                #   (step).  TESTS: 1 test file(s) import it. SIZE: 25 lines.
                step_id.py                                      # WHAT: The number of a step (`legacy_id` of its declaration, the old phase number): a
                                                                #   label that stays next to the name in failures and metrics. A whole number of one or
                                                                #   more. That two steps do not share one is a rule over all the steps
                                                                #   (operations/assembly).  DEFINES: class StepId.  USED BY: domain/base_objects/step
                                                                #   (step).  TESTS: 1 test file(s) import it. SIZE: 17 lines.
                step_kind.py                                    # WHAT: What runs a step: one call to a model (`llm`), one call to a model for each
                                                                #   planned action (`llm_per_action`), or plain code with no model and no prompt (`code`).
                                                                #   DEFINES: class StepKind.  USED BY: application/engine/assembly (check_known_names);
                                                                #   application/engine/flow (flow_builder); application/engine/steps (step_builder);
                                                                #   domain/base_objects/step (step); domain/operations/assembly (check_data_flow,
                                                                #   check_profile_references, check_step_names); scripts/tables/profile_tables.  TESTS: 3
                                                                #   test file(s) import it. SIZE: 15 lines.
                step_name.py                                    # WHAT: The name of a step: the name of its `step_defs/<name>.json`, the one the flows,
                                                                #   the profiles, the metrics and the model sets use. Not blank.  DEFINES: class StepName.
                                                                #   USED BY: domain/base_objects/flow (flow, step_ref); domain/base_objects/profile
                                                                #   (profile, flow_override); domain/base_objects/step (step).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 10 lines.
                step_read.py                                    # WHAT: One field a step reads: the state field, the key the model is told it under, and
                                                                #   whether it may be missing (no step before has to write it). In a declaration it is
                                                                #   written `"field"`, `"field?"` (it may be missing) or `{"key": "field"}` / `{"key":
                                                                #   "field?"}` (told under another key).  DEFINES: class StepRead (from_entry, to_entry).
                                                                #   USED BY: domain/base_objects/step (step); domain/operations/flow (plain_input).
                                                                #   TESTS: 2 test file(s) import it. SIZE: 56 lines.
        user/                                                   # [5 files]
            __init__.py                                         # Package file of `user/` It re-exports: User.
            user.py                                             # WHAT: Who is talking to the robot: a username and, when the client gave one, an email
                                                                #   address. Personal data: no log line, metric or span holds a User, a Username or an
                                                                #   Email.  DEFINES: class User (of).  USED BY: domain/base_objects/session (session).
                                                                #   TESTS: 0 test file(s) import it. SIZE: 26 lines.
            value_objects/                                      # [3 files]
                __init__.py                                     # Package marker of `value_objects/` (empty): makes the folder importable; holds no
                                                                #   code.
                email.py                                        # WHAT: The email address of a user, when the client gave one. Plausible in shape, not
                                                                #   verified. Personal data: never logged (its repr hides it).  DEFINES: class Email.
                                                                #   USED BY: domain/base_objects/user (user).  TESTS: 2 test file(s) import it. SIZE: 30
                                                                #   lines.
                username.py                                     # WHAT: The name a user starts a session with. Required, never blank. Personal data:
                                                                #   never logged (its repr hides it).  DEFINES: class Username.  USED BY:
                                                                #   domain/base_objects/user (user).  TESTS: 2 test file(s) import it. SIZE: 19 lines.
    operations/                                                 # [42 files] pure rules that need several objects, one folder per purpose
        __init__.py                                             # Package marker of `operations/` (empty): makes the folder importable; holds no code.
        assembly/                                               # [10 files]
            __init__.py                                         # Package marker of `assembly/` (empty): makes the folder importable; holds no code.
            check_data_flow.py                                  # WHAT: The problems of the data flow of the flow a profile runs: every step reads only
                                                                #   what is there when it runs, and the step the result comes from writes the `user_goal`.
                                                                #   What is there when a step runs: the fields that always exist (`always_fields`, the
                                                                #   `always` ones of `config/state_fields.json`), the inputs the profile requires, the
                                                                #   `initial_state` fields and whatever the steps before it write.  DEFINES: def
                                                                #   check_data_flow().  USED BY: domain/operations/assembly (check_profile_references).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 42 lines.
            check_profile_references.py                         # WHAT: What a profile needs to work, checked against the flows, steps, model sets and
                                                                #   tools it names. A problem disables that profile only. - the flow it names exists; the
                                                                #   own steps it lists are declared and none runs once per action; - each model set a
                                                                #   level names exists; each step a level names (`overrides.<step>`,
                                                                #   `flows.<flow>.steps.<step>`) has a model; `flows.<flow>` is the flow it runs (or one
                                                                #   that exists);  DEFINES: def check_profile_references().  USED BY:
                                                                #   application/engine/assembly (agent_assembler).  TESTS: 3 test file(s) import it. SIZE:
                                                                #   132 lines.
            check_step_names.py                                 # WHAT: The checks that an object cannot make alone because it must know the steps (the
                                                                #   objects of a lower layer do not): - **flows**: each step a flow lists is declared, and
                                                                #   none runs once per action (only the action executor runs those); the tools of the flow
                                                                #   and of each of its steps name servers and tools that exist;  DEFINES: def
                                                                #   check_step_names().  USED BY: application/engine/assembly (agent_assembler).  TESTS: 3
                                                                #   test file(s) import it. SIZE: 82 lines.
            check_tool_names.py                                 # WHAT: The problems of the names in ONE `tools` limit (of a profile, a flow, a step or
                                                                #   an override): an unknown server, an unknown tool, a bare tool name that two servers
                                                                #   own, a `server.tool` of a server that lists no allowed tools. `where` says which level
                                                                #   it is (`tools`, `overrides.draft_writer.tools`...) and starts every message. With no
                                                                #   `mcp_servers` (no snapshot of the tools) the names are not checked.  DEFINES: def
                                                                #   check_tool_names().  USED BY: domain/operations/assembly (check_profile_references,
                                                                #   check_step_names).  TESTS: 1 test file(s) import it. SIZE: 37 lines.
            dependent_problems.py                               # WHAT: A file with a problem disables what uses it. A step with a problem disables
                                                                #   every flow that lists it, a flow with a problem (or one with a step that has one)
                                                                #   every profile that runs it, and a model set with a problem every profile that names
                                                                #   it. The message says which file and why, as the old assembly did (`the flow X cannot
                                                                #   be used: ...`). A file nobody uses disables nothing.  DEFINES: class DependentProblems
                                                                #   (spread).  USED BY: application/engine/assembly (agent_assembler).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 69 lines.
            profile_hash_book.py                                # WHAT: The hash of each profile, worked out ONCE at start: the SHA-256 of what the
                                                                #   profile is made of (its file without the token hash and the `tested` note, the flow
                                                                #   file it runs, the model set it names and the text of its prompt overrides). A model, a
                                                                #   step, a tool or a prompt that changes changes the hash; a token does not.  DEFINES:
                                                                #   class ProfileHashBook (of, hash_of, names).  USED BY: application/engine/assembly
                                                                #   (agent_assembler, assembly_result).  TESTS: 1 test file(s) import it. SIZE: 35 lines.
            raise_on_errors.py                                  # WHAT: Strict mode (the tests, `scripts/check_agent.py`): the first problem of the
                                                                #   report stops everything. At start the report is only logged and what has a problem is
                                                                #   disabled. Raises ConfigError with the first message.  DEFINES: def raise_on_errors().
                                                                #   USED BY: nothing in production code (see tests).  TESTS: 3 test file(s) import it.
                                                                #   SIZE: 9 lines.
            runtime_steps.py                                    # WHAT: no docstring; see what it defines.  DEFINES: values RUNTIME_PROMPT_STEPS.  USED
                                                                #   BY: domain/operations/assembly (check_profile_references, check_step_names).  TESTS: 2
                                                                #   test file(s) import it. SIZE: 3 lines.
            schema_version_check.py                             # WHAT: A file of the configuration says which version of its format it is written in
                                                                #   (`schema_version`, a whole number), and only the supported ones are read. It was
                                                                #   `_version_problem` of `config_snapshot.py`; the messages are the same.  DEFINES: class
                                                                #   SchemaVersionCheck (problem).  USED BY: application/gateways/files (config_loader).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 20 lines.
        failure/                                                # [6 files]
            __init__.py                                         # Package marker of `failure/` (empty): makes the folder importable; holds no code.
            agent_failure.py                                    # WHAT: A step could not be completed. Carries what the user is told: its kind and the
                                                                #   step that failed (by name), never the text of the error that caused it.  DEFINES:
                                                                #   class AgentFailure (apology, explanation); def apology_for_unexpected().  USED BY:
                                                                #   application/engine/flow (step_attempts); application/engine/session (message_service);
                                                                #   application/engine/steps (action_executor); application/gateways/model (model_caller).
                                                                #   TESTS: 5 test file(s) import it. SIZE: 44 lines.
            apology.py                                          # WHAT: The kind of a category given as a member or as text; anything that is not a kind
                                                                #   is `unknown` (an apology must never fail).  DEFINES: def kind_of(); def
                                                                #   explanation_of(); def apology().  USED BY: application/engine/session
                                                                #   (message_service); domain/operations/failure (agent_failure).  TESTS: 2 test file(s)
                                                                #   import it. SIZE: 86 lines.
            classify_failure.py                                 # WHAT: The category of an error, from what it is and, for HTTP errors, its status code.
                                                                #   DEFINES: def classify_failure().  USED BY: application/engine/session
                                                                #   (message_service, session_service); application/gateways/model (model_caller);
                                                                #   domain/operations/failure (retry_rules).  TESTS: 1 test file(s) import it. SIZE: 28
                                                                #   lines.
            failure_kind.py                                     # WHAT: The categories of what can go wrong in a message. Each has an explanation and an
                                                                #   apology (`apology.py`); `unknown` is the one for anything else.  DEFINES: class
                                                                #   FailureKind.  USED BY: application/engine/flow (step_attempts);
                                                                #   domain/operations/failure (agent_failure, apology, classify_failure, retry_rules).
                                                                #   TESTS: 4 test file(s) import it. SIZE: 19 lines.
            retry_rules.py                                      # WHAT: no docstring; see what it defines.  DEFINES: def worth_retrying(); def
                                                                #   capacity_problem(); def daily_quota_used_up(); def seconds_to_wait().  USED BY:
                                                                #   application/gateways/model (fallback_caller, retry_wait, retrying_caller).  TESTS: 1
                                                                #   test file(s) import it. SIZE: 42 lines.
        flow/                                                   # [6 files]
            __init__.py                                         # Package marker of `flow/` (empty): makes the folder importable; holds no code.
            emotion_result.py                                   # WHAT: The emotion reader's answer: the emotion and how strong it is (the default for
                                                                #   one that is not valid: the reader must never stop a reply) and the few movements it
                                                                #   suggested on its own.  DEFINES: def emotion_result().  USED BY:
                                                                #   application/engine/steps (named_functions).  TESTS: 1 test file(s) import it. SIZE: 31
                                                                #   lines.
            load_from_response.py                               # WHAT: The triage answer starts the state: every part it carries is taken.  DEFINES:
                                                                #   def load_from_response().  USED BY: application/engine/steps (named_functions).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 7 lines.
            motion_plan_result.py                               # WHAT: The motion planner's answer: whether a movement was asked, the sequence as it
                                                                #   wrote it (the validator refuses what cannot be done), its line to say and the next
                                                                #   step.  DEFINES: def motion_plan_result().  USED BY: application/engine/steps
                                                                #   (named_functions).  TESTS: 1 test file(s) import it. SIZE: 19 lines.
            plain_apply.py                                      # WHAT: What a step does with its answer when its declaration lists the fields it writes
                                                                #   and names no `apply` function: each field is copied from the answer to the state when
                                                                #   it has a value, or always when the declaration says `write_always` (the step writes
                                                                #   even what its answer leaves out).  DEFINES: class PlainApply.  USED BY:
                                                                #   application/engine/steps (step_builder).  TESTS: 1 test file(s) import it. SIZE: 26
                                                                #   lines.
            plain_input.py                                      # WHAT: What a step is told when its declaration lists the fields it reads and names no
                                                                #   `input` function: each field of the state, under the key the declaration gives it
                                                                #   (`"field"`, `"field?"` or `{"key": "field"}`). The text a model reads is written by
                                                                #   `ModelInputText`.  DEFINES: class PlainInput.  USED BY: application/engine/steps
                                                                #   (step_builder).  TESTS: 1 test file(s) import it. SIZE: 21 lines.
        gesture/                                                # [3 files]
            __init__.py                                         # Package marker of `gesture/` (empty): makes the folder importable; holds no code.
            build_gesture.py                                    # WHAT: The shape of the randomness of one emotion (ranges, not recipes). degrees: the
                                                                #   size of one movement at intensity 3; pause: seconds between movements; both_arms: the
                                                                #   chance that the other arm moves next; reverse: the chance a movement goes the other
                                                                #   way.  DEFINES: class EmotionShape; class _Way (after, back_movements, back_degrees,
                                                                #   back_seconds); def build_gesture().  USED BY: application/engine/steps
                                                                #   (gesture_builder).  TESTS: 1 test file(s) import it. SIZE: 280 lines.
            gesture_seconds.py                                  # WHAT: How long a movement takes the motor.  DEFINES: def movement_seconds(); def
                                                                #   gesture_seconds().  USED BY: domain/operations/gesture (build_gesture).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 18 lines.
        inputs/                                                 # [2 files]
            __init__.py                                         # Package marker of `inputs/` (empty): makes the folder importable; holds no code.
            inputs_reader.py                                    # WHAT: What a client sends in `inputs`: fields of the state (the `Response` of an
                                                                #   earlier profile, or a field such as the `reply` a gesture is made for). They are DATA,
                                                                #   never instructions: only the fields the profile takes (`InputNeeds.accepted`), the
                                                                #   structured ones read with the same code that reads a model's answer and the same
                                                                #   domain checks (`Response.from_sections`), the plain ones checked by type.  DEFINES:
                                                                #   class InputsReader (read).  USED BY: application/engine/session (message_service);
                                                                #   composition_root/application_services; scripts/run_profile.  TESTS: 3 test file(s)
                                                                #   import it. SIZE: 43 lines.
        metrics/                                                # [4 files]
            __init__.py                                         # Package marker of `metrics/` (empty): makes the folder importable; holds no code.
            cost_of_call.py                                     # WHAT: The tokens billed as output: the answered ones plus the hidden thinking. Google
                                                                #   reports the thinking only in the total (total - sent - answered).  DEFINES: def
                                                                #   billed_output_tokens(); def cost_of_call().  USED BY: application/dtos (usage);
                                                                #   application/engine/metrics (message_metrics).  TESTS: 1 test file(s) import it. SIZE:
                                                                #   20 lines.
            message_cost.py                                     # WHAT: The cost in US dollars of the calls that have a price; None when no call has one
                                                                #   (not zero: unknown).  DEFINES: def message_cost().  USED BY:
                                                                #   application/engine/metrics (message_metrics).  TESTS: 1 test file(s) import it. SIZE:
                                                                #   13 lines.
            total_by.py                                         # WHAT: The tokens of the records grouped by any of RECORD_KEYS (`total_by(records,
                                                                #   "profile", "model")`).  DEFINES: def total_by(); def duration_by().  USED BY:
                                                                #   application/engine/metrics (message_metrics).  TESTS: 2 test file(s) import it. SIZE:
                                                                #   44 lines.
        models/                                                 # [3 files]
            __init__.py                                         # Package marker of `models/` (empty): makes the folder importable; holds no code.
            model_chooser.py                                    # WHAT: Which models answer a step of a flow for one profile, as an ordered list: the
                                                                #   first answers, the next ones are tried when it is out of capacity (ADR-014). The rule
                                                                #   (most specific level wins, the whole list is replaced) is `operations/models`; this
                                                                #   holds the profile and the model sets. The checks the old `ModelResolver` made when it
                                                                #   was built are `operations/assembly`, made once at start.  DEFINES: class ModelChooser
                                                                #   (models_for, source_for).  USED BY: application/engine/flow (clarifier, flow_builder);
                                                                #   application/engine/llm (step_caller); scripts/tables/profile_tables.  TESTS: 5 test
                                                                #   file(s) import it. SIZE: 35 lines.
            resolve_models.py                                   # WHAT: The models that answer a step of a flow for a profile, as an ordered list (the
                                                                #   first answers, the rest are the fallback after a lack of capacity), and where the
                                                                #   choice comes from. The most specific level wins and the WHOLE list is replaced, never
                                                                #   added to. From the most to the least specific: 1. `flows.<flow>.steps.<step>.models`:
                                                                #   that step, in that flow 2. `overrides.<step>.models`: that step, in every flow 3.
                                                                #   DEFINES: def resolve_models().  USED BY: domain/operations/models (model_chooser).
                                                                #   TESTS: 2 test file(s) import it. SIZE: 64 lines.
        movement/                                               # [3 files]
            __init__.py                                         # Package marker of `movement/` (empty): makes the folder importable; holds no code.
            refusal_texts.py                                    # WHAT: no docstring; see what it defines.  DEFINES: def too_many_movements(); def
                                                                #   too_far(); def too_much_in_total().  USED BY: domain/operations/movement
                                                                #   (refuse_movements).  TESTS: 2 test file(s) import it. SIZE: 23 lines.
            refuse_movements.py                                 # WHAT: Why the sequence cannot be done (a sentence to say), or None when every movement
                                                                #   and the whole sequence are fine. One bad movement refuses the whole sequence: half of
                                                                #   a choreography is never sent. The same answer every time: no model, no randomness.
                                                                #   DEFINES: def refusal_for().  USED BY: application/engine/steps (gesture_builder,
                                                                #   motion_validator).  TESTS: 1 test file(s) import it. SIZE: 38 lines.
        prompting/                                              # [4 files]
            __init__.py                                         # Package marker of `prompting/` (empty): makes the folder importable; holds no code.
            build_system_prompt.py                              # WHAT: The SYSTEM message of a step: the generic rules that apply to every step, what
                                                                #   the robot can and cannot do, the current date and time, and then the prompt of the
                                                                #   step (replaced or added to by the profile's `override`, see `PromptOverride.apply`).
                                                                #   The texts are given: reading the files of `prompts/` and asking the clock are the
                                                                #   application's. A part that is empty is left out; the parts are separated by a blank
                                                                #   line.  DEFINES: def build_system_prompt().  USED BY: application/engine/llm
                                                                #   (system_prompt_builder).  TESTS: 1 test file(s) import it. SIZE: 24 lines.
            clarification_prompt.py                             # WHAT: The prompt the runtime runs itself when a flow must pause: it turns the missing
                                                                #   inputs into a short message for the user. It has no prompt file and no answer schema
                                                                #   (its system prompt is the constant below and it answers with plain text), so it is not
                                                                #   built by `RequestBuilder.for_step` but by `for_text`. It was `user_clarification.py`.
                                                                #   DEFINES: class ClarificationPrompt (default_models, intent, user_message).  USED BY:
                                                                #   application/engine/flow (clarifier).  TESTS: 1 test file(s) import it. SIZE: 36 lines.
            model_input_text.py                                 # WHAT: The text a step tells a model (Q13-4 A, ADR-021): a text is sent as it is;
                                                                #   anything else is the JSON of its plain data. The old code sent `str(dict)` of the
                                                                #   domain classes, so the models read the Python `repr` of dataclasses
                                                                #   (`UserGoal(summary=Summary(value=...))`, `<Domains.SYSTEM: 'system'>`): never
                                                                #   designed, and different now that the objects changed.  DEFINES: class ModelInputText
                                                                #   (of).  USED BY: application/engine/flow (flow_builder); application/engine/steps
                                                                #   (action_asker, code_step_context, answer_checker_prompt, step_builder).  TESTS: 10
                                                                #   test file(s) import it. SIZE: 43 lines.

application/                                                    # [122 files] the application layer: what the service does with a message, with no outside call of its own
    __init__.py                                                 # Package marker of `application/` (empty): makes the folder importable; holds no code.
    dtos/                                                       # [15 files] the objects at the two edges: requests/answers of the HTTP routes and the domain classes adapters may use
        __init__.py                                             # Package marker of `dtos/` (empty): makes the folder importable; holds no code.
        inbound/                                                # [9 files]
            __init__.py                                         # Package marker of `inbound/` (empty): makes the folder importable; holds no code.
            base_request_dto.py                                 # WHAT: What every request of the HTTP layer carries. `request_id` and `timestamp` are
                                                                #   None when the client sent none: the service makes the id through `IdsPort` and nothing
                                                                #   reads the timestamp (the old defaults called `uuid4` and `utcnow` here, which the
                                                                #   application may not do).  DEFINES: class BaseRequestDTO.  USED BY: application/dtos
                                                                #   (end_session_request_dto, message_received_request_dto, start_session_request_dto).
                                                                #   TESTS: 0 test file(s) import it. SIZE: 24 lines.
            base_response_dto.py                                # WHAT: What every answer of the service carries: whether it worked, a technical
                                                                #   message, an error code and the correlation id.  DEFINES: class BaseResponseDTO.  USED
                                                                #   BY: application/dtos (end_session_response_dto, message_received_response_dto,
                                                                #   start_session_response_dto).  TESTS: 0 test file(s) import it. SIZE: 17 lines.
            end_session_request_dto.py                          # WHAT: no docstring; see what it defines.  DEFINES: class EndSessionRequestDTO.  USED
                                                                #   BY: application/engine/session (session_service); application/ports (session_port);
                                                                #   infrastructure/inbound/http/session_routes.  TESTS: 3 test file(s) import it. SIZE: 8
                                                                #   lines.
            end_session_response_dto.py                         # WHAT: no docstring; see what it defines.  DEFINES: class EndSessionResponseDTO.  USED
                                                                #   BY: application/engine/session (session_service); application/ports (session_port).
                                                                #   TESTS: 0 test file(s) import it. SIZE: 8 lines.
            message_received_request_dto.py                     # WHAT: no docstring; see what it defines.  DEFINES: class MessageReceivedRequestDTO.
                                                                #   USED BY: application/engine/flow (resolve_waiting_question);
                                                                #   application/engine/profile (profile_gate); application/engine/session
                                                                #   (message_service, session_service); application/mappers (message_response_mapper);
                                                                #   application/ports (session_port); infrastructure/inbound/http/session_routes.  TESTS:
                                                                #   6 test file(s) import it. SIZE: 32 lines.
            message_received_response_dto.py                    # WHAT: no docstring; see what it defines.  DEFINES: class MessageReceivedResponseDTO.
                                                                #   USED BY: application/engine/messages (failure_answers); application/engine/session
                                                                #   (message_service, session_service); application/mappers (message_response_mapper);
                                                                #   application/ports (session_port).  TESTS: 3 test file(s) import it. SIZE: 30 lines.
            start_session_request_dto.py                        # WHAT: no docstring; see what it defines.  DEFINES: class StartSessionRequestDTO.  USED
                                                                #   BY: application/engine/session (session_service); application/ports (session_port);
                                                                #   infrastructure/inbound/http/session_routes.  TESTS: 2 test file(s) import it. SIZE: 13
                                                                #   lines.
            start_session_response_dto.py                       # WHAT: no docstring; see what it defines.  DEFINES: class StartSessionResponseDTO.
                                                                #   USED BY: application/engine/session (session_service); application/ports
                                                                #   (session_port).  TESTS: 2 test file(s) import it. SIZE: 8 lines.
        outbound/                                               # [5 files]
            __init__.py                                         # Package marker of `outbound/` (empty): makes the folder importable; holds no code.
            config.py                                           # WHAT: What an adapter that reads the configuration exchanges with the application.
                                                                #   They are the domain's own classes, not copies: an adapter imports them from here and
                                                                #   never from `domain/` (tests/test_clean_architecture.py).  DEFINES: values __all__.
                                                                #   USED BY: application/engine/assembly (build_config_objects);
                                                                #   application/gateways/files (config_loader); application/ports (config_source_port);
                                                                #   infrastructure/outbound/config/file_config_source.  TESTS: 7 test file(s) import it.
                                                                #   SIZE: 6 lines.
            llm.py                                              # WHAT: What an LLM adapter exchanges with the application. They are the domain's own
                                                                #   classes, not copies: an adapter imports them from here and never from `domain/`
                                                                #   (tests/test_clean_architecture.py).  DEFINES: values __all__.  USED BY:
                                                                #   application/engine/llm (call_recorder, recording_model_caller, request_builder,
                                                                #   step_caller, +1); application/engine/metrics (reported_texts);
                                                                #   application/engine/steps (action_asker, operator_attempts); application/gateways/model
                                                                #   (fallback_caller, model_answer, model_caller, retrying_caller); application/ports
                                                                #   (llm_port); infrastructure/outbound/llm/shared/providers/routes;
                                                                #   infrastructure/outbound/llm/shared/tools/resolver; +6 more places.  TESTS: 22 test
                                                                #   file(s) import it. SIZE: 18 lines.
            tools.py                                            # WHAT: What an MCP adapter exchanges with the application. They are the domain's own
                                                                #   classes, not copies: an adapter imports them from here and never from `domain/`
                                                                #   (tests/test_clean_architecture.py).  DEFINES: values __all__.  USED BY:
                                                                #   application/gateways/files (config_loader); application/gateways/tools
                                                                #   (context_tool_activity, scoped_tools, tool_scopes, tool_servers); application/ports
                                                                #   (tool_activity_port, mcp_tools_port); composition_root/mcp_adapters;
                                                                #   infrastructure/outbound/mcp/catalog/tool_catalog;
                                                                #   infrastructure/outbound/mcp/connection/client_manager;
                                                                #   infrastructure/outbound/mcp/execution/tool_executor; +2 more places.  TESTS: 31 test
                                                                #   file(s) import it. SIZE: 16 lines.
            usage.py                                            # WHAT: What a usage reporter receives from the application. They are the domain's own
                                                                #   classes, not copies: an adapter imports them from here and never from `domain/`
                                                                #   (tests/test_clean_architecture.py).  DEFINES: values __all__.  USED BY:
                                                                #   application/engine/metrics (log_llm_call, message_metrics); application/engine/session
                                                                #   (message_service); application/gateways/usage (usage_report); application/ports
                                                                #   (usage_reporter_port); infrastructure/outbound/usage/langfuse.  TESTS: 3 test file(s)
                                                                #   import it. SIZE: 8 lines.
    engine/                                                     # [61 files] the agent itself: assembly, profiles, flows, steps, model calls, metrics, texts and inspection
        __init__.py                                             # Package marker of `engine/` (empty): makes the folder importable; holds no code.
        assembly/                                               # [6 files]
            __init__.py                                         # Package marker of `assembly/` (empty): makes the folder importable; holds no code.
            agent_assembler.py                                  # WHAT: Builds the whole agent from the files, once, at start, and refuses what cannot
                                                                #   work: every file into its object, the checks over objects of `operations/assembly`,
                                                                #   the names only the application knows, the files of `prompts/` and `schema/response/`.
                                                                #   Every problem names its file and what is wrong. **A file with a problem disables only
                                                                #   what uses it** (a profile with a problem is not served, the others are);  DEFINES:
                                                                #   class AgentAssembler (assemble).  USED BY: composition_root/application_services.
                                                                #   TESTS: 3 test file(s) import it. SIZE: 134 lines.
            assembly_result.py                                  # WHAT: What assembling the agent gives: the configuration (with the report of what was
                                                                #   wrong), the hash of each profile, what each profile does to the prompts, the MCP
                                                                #   servers that could be used and why the others were left out.  DEFINES: class
                                                                #   AssemblyResult (server_names, default_usable).  USED BY: application/engine/assembly
                                                                #   (agent_assembler); composition_root/application_services;
                                                                #   composition_root/startup_report; scripts/check_agent; scripts/run_profile;
                                                                #   scripts/tables/profile_tables.  TESTS: 1 test file(s) import it. SIZE: 33 lines.
            helpers/                                            # [3 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                build_config_objects.py                         # WHAT: Each file of the snapshot into its domain object (`from_dict`). The objects
                                                                #   check their own keys and values (an unknown key, a name that does not agree with its
                                                                #   file, a number out of range...), so the old `PROFILE_KEYS`, `SETTING_KEYS`... are
                                                                #   gone. A file the domain refuses goes to the report under its own name and is left out:
                                                                #   it disables only what uses it, never the service (Q13-2).  DEFINES: def
                                                                #   build_config_objects().  USED BY: application/engine/assembly (agent_assembler).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 80 lines.
                check_known_names.py                            # WHAT: The names a declaration may use that only the application knows: the functions
                                                                #   an LLM step names (`input`, `apply`, `extra`, the tables of `named_functions.py`) and
                                                                #   the code step a `kind: code` declaration names (`code_steps.py`). The domain keeps the
                                                                #   name; a name that is not in the tables is a mistake and the step is not used.
                                                                #   DEFINES: def check_known_names().  USED BY: application/engine/assembly
                                                                #   (agent_assembler).  TESTS: 1 test file(s) import it. SIZE: 47 lines.
        flow/                                                   # [11 files]
            __init__.py                                         # Package marker of `flow/` (empty): makes the folder importable; holds no code.
            answer_checker.py                                   # WHAT: The user replied to a question of the assistant. One call says what the reply
                                                                #   is: the answer, a yes or a no, a reply that does not answer, or a request to stop. The
                                                                #   verdict is always one that fits the kind of question that was asked
                                                                #   (`Check.fitted_to`): a yes to a question for information is the answer, and a no only
                                                                #   means something to a question for a yes or a no.  DEFINES: class AnswerChecker
                                                                #   (check).  USED BY: application/engine/flow (flow_builder, resume_handler).  TESTS: 0
                                                                #   test file(s) import it. SIZE: 32 lines.
            built_flow.py                                       # WHAT: A flow declaration with the steps it runs, ready: the `RunnableStep` of each
                                                                #   place, in order. The state a new message starts with and the result of the flow follow
                                                                #   from the declaration (`new_state` and `result_builder` of the domain).  DEFINES: class
                                                                #   BuiltFlow (name, new_state, build_result).  USED BY: application/engine/flow
                                                                #   (flow_builder, flow_runner).  TESTS: 1 test file(s) import it. SIZE: 33 lines.
            clarifier.py                                        # WHAT: When a flow must pause, turns what the user must give (`FlowState.items_to_ask`)
                                                                #   into one short, clear message for them. Nothing to ask gives the default message
                                                                #   without a call.  DEFINES: class Clarifier (ask).  USED BY: application/engine/flow
                                                                #   (flow_builder, pause_maker).  TESTS: 1 test file(s) import it. SIZE: 52 lines.
            flow_builder.py                                     # WHAT: Builds, for ONE message, the runner of the flow a profile runs: the models of
                                                                #   the profile for each step, the tools each step may use (every level that is set allows
                                                                #   them), the prompt of each step with what the profile does to it, and the metrics of
                                                                #   the message. It is made once with what lives as long as the service (the
                                                                #   configuration, the ports, the settings) and `build` is called for each message.
                                                                #   DEFINES: class FlowBuilder (build).  USED BY: application/engine/profile
                                                                #   (profile_runner); composition_root/application_services.  TESTS: 3 test file(s) import
                                                                #   it. SIZE: 166 lines.
            flow_runner.py                                      # WHAT: Runs one flow: the steps in order, stopping to ask the user when a step leaves
                                                                #   the flow waiting, and resuming from the step that waited when the next message
                                                                #   answers. It knows nothing about a particular flow: the steps, the rules of each place,
                                                                #   the hooks and the result come from the flow it is given. One is made for each message
                                                                #   (with the models, the tools and the metrics of that message). It was the `Pipeline`;
                                                                #   DEFINES: class FlowRunner (flow_name, new_state, run, run_from).  USED BY:
                                                                #   application/engine/flow (flow_builder).  TESTS: 1 test file(s) import it. SIZE: 79
                                                                #   lines.
            pause_maker.py                                      # WHAT: When a step leaves the flow waiting, makes the run that is kept for the next
                                                                #   message: the state, the step that must run again, what was asked (information, or a
                                                                #   yes or a no before anything runs) and the question, written by the clarifier. The
                                                                #   result of the message is that question.  DEFINES: class PauseMaker (make).  USED BY:
                                                                #   application/engine/flow (flow_builder, flow_runner).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 43 lines.
            resume_handler.py                                   # WHAT: The next message of the user while a run waits for an answer. The checker says
                                                                #   what it is: `stop` and `declined` end the run with a fixed sentence; `answered` adds
                                                                #   the answer and runs again from the step that waited (now with it); `confirmed`
                                                                #   confirms the plan and goes on AFTER the safety gate; anything else asks again and
                                                                #   keeps waiting, with the same run.  DEFINES: class ResumeHandler (resume).  USED BY:
                                                                #   application/engine/flow (flow_builder, flow_runner).  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 73 lines.
            step_attempts.py                                    # WHAT: Runs a step again while its answer says `retry` or `error`, up to
                                                                #   `AI_AGENT_MAX_ATTEMPTS` runs in all, when the place of the step in the flow asks for
                                                                #   it (`retry_on_status`). A step that keeps saying so is a failure (`reported_error`):
                                                                #   the model marked its own answer as an error and kept failing.  DEFINES: class
                                                                #   StepAttempts (run).  USED BY: application/engine/flow (flow_builder, flow_runner).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 32 lines.
            helpers/                                            # [2 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                resolve_waiting_question.py                     # WHAT: What a message does to the question its session is waiting an answer to
                                                                #   (`Session.resolve_pause` of the domain): the right `pause_id` and the same profile
                                                                #   resume the run; another id, or nothing waiting, is `PAUSE_NOT_FOUND`; the right id
                                                                #   with another profile is `PROFILE_MISMATCH` (the run stays paused); a message with no
                                                                #   id that names a profile throws the waiting question away;  DEFINES: def
                                                                #   resolve_waiting_question().  USED BY: application/engine/session (message_service).
                                                                #   TESTS: 2 test file(s) import it. SIZE: 35 lines.
        llm/                                                    # [8 files]
            __init__.py                                         # Package marker of `llm/` (empty): makes the folder importable; holds no code.
            call_recorder.py                                    # WHAT: After an answer, the record of the call in the metrics of the message: the step,
                                                                #   the model that answered, the tokens, the cost, the duration and the texts the usage
                                                                #   report shows. A response with no token usage is skipped silently (as before).
                                                                #   DEFINES: class CallRecorder (record).  USED BY: application/engine/flow
                                                                #   (flow_builder); application/engine/llm (recording_model_caller).  TESTS: 2 test
                                                                #   file(s) import it. SIZE: 39 lines.
            recording_model_caller.py                           # WHAT: A call to a model that is written down: it asks the `ModelCaller` and, when a
                                                                #   model answers, records the call in the metrics of the message (the step, the model
                                                                #   that answered, the tokens, the cost and the time). The steps and the clarification ask
                                                                #   through this one.  DEFINES: class RecordingModelCaller (send).  USED BY:
                                                                #   application/engine/flow (clarifier, flow_builder); application/engine/llm
                                                                #   (step_caller).  TESTS: 1 test file(s) import it. SIZE: 38 lines.
            request_builder.py                                  # WHAT: The ONE place a `Request` is built (D10): the steps and the clarification both
                                                                #   come here, so the sampling and the system prompt scheme are the same everywhere.
                                                                #   Before, the runner built the payload of a step and the clarifier built its own.
                                                                #   DEFINES: class RequestBuilder (for_step, for_text).  USED BY: application/engine/flow
                                                                #   (clarifier, flow_builder); application/engine/llm (step_caller).  TESTS: 4 test
                                                                #   file(s) import it. SIZE: 53 lines.
            step_caller.py                                      # WHAT: The call of ONE step: the models of the step in this flow, the request, the
                                                                #   call. The user message is already written (what a step is told is T-10.6); this
                                                                #   chooses, builds and sends. One is made for each message and flow, with the tools
                                                                #   servers the flow's scope allows (`server_names`, for the actions schema), the text of
                                                                #   each step's prompt and what the profile does to it.  DEFINES: class StepCaller (call,
                                                                #   call_step, call_action).  USED BY: application/engine/flow (answer_checker,
                                                                #   flow_builder); application/engine/steps (action_asker, code_step_context,
                                                                #   step_builder).  TESTS: 3 test file(s) import it. SIZE: 118 lines.
            system_prompt_builder.py                            # WHAT: The SYSTEM message of a step: the generic rules, what the robot can do, the
                                                                #   current date and time, then the prompt of the step (replaced or added to by the
                                                                #   profile's override). The files are read through the resource port and the date from
                                                                #   the clock; the order and the blank lines are `operations/prompting`. `step_text` is
                                                                #   the prompt as the configuration source read it at start (the agent holds it);
                                                                #   DEFINES: class SystemPromptBuilder (build).  USED BY: application/engine/flow
                                                                #   (flow_builder); application/engine/llm (request_builder).  TESTS: 5 test file(s)
                                                                #   import it. SIZE: 41 lines.
            schemas/                                            # [2 files]
                __init__.py                                     # Package marker of `schemas/` (empty): makes the folder importable; holds no code.
                answer_schema.py                                # WHAT: The JSON schema of the whole answer a step must give, built from the pieces of
                                                                #   `schema/response/` its declaration names (or from the actions schema).  DEFINES: class
                                                                #   AnswerSchema (object_of, for_pieces, for_actions, actions).  USED BY:
                                                                #   application/engine/flow (flow_builder); application/engine/llm (step_caller);
                                                                #   application/engine/steps (answer_checker_prompt).  TESTS: 5 test file(s) import it.
                                                                #   SIZE: 69 lines.
        messages/                                               # [4 files]
            __init__.py                                         # Package marker of `messages/` (empty): makes the folder importable; holds no code.
            messages.py                                         # WHAT: The fixed sentences the user, a model or a client hears from the application.
                                                                #   Four groups, one section each: - actions: Why an action did not run, as the writer
                                                                #   reads it from the action. `{cap}` and `{ids}` are filled in by the step. - pauses:
                                                                #   What the user hears when a run that asked a question is cut short, is not answered, or
                                                                #   has nothing specific to ask.  DEFINES: values NO_RESULT, MCP_CAP_REACHED,
                                                                #   UNRESOLVABLE, UNKNOWN_DEPENDENCIES, FAILED_DEPENDENCIES.  USED BY:
                                                                #   application/engine/flow (clarifier, resume_handler); application/engine/messages
                                                                #   (failure_answers); application/engine/session (message_service, session_service);
                                                                #   application/engine/steps (action_executor, mcp_action, tool_caller).  TESTS: 10 test
                                                                #   file(s) import it. SIZE: 53 lines.
            helpers/                                            # [2 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                failure_answers.py                              # WHAT: The answer of /session/message when a message could not be processed or was
                                                                #   refused. `response` is an apology that says what happened and why, so it can be
                                                                #   spoken; `message` is the technical reason; `error_code` says which. It was
                                                                #   `FailureAnswers.failed`: nothing needs to be stored, so it is a function.  DEFINES:
                                                                #   def failed_answer(); def refused_answer().  USED BY: application/engine/session
                                                                #   (message_service).  TESTS: 1 test file(s) import it. SIZE: 27 lines.
        metrics/                                                # [5 files]
            __init__.py                                         # Package marker of `metrics/` (empty): makes the folder importable; holds no code.
            message_metrics.py                                  # WHAT: The records of ONE message: one `RequestRecord` per LLM call (with the profile,
                                                                #   flow, step, model, client, tokens, cost and the hash of the profile) and one
                                                                #   `ToolCallRecord` per tool call, in order, plus the totals by any key. It is made for
                                                                #   every message (D5) and handed down; the actions of a step may record from several
                                                                #   threads, so a lock guards the records. The data is the domain `SessionMetrics`;
                                                                #   DEFINES: class MessageMetrics (begin_message, record, record_tool_call, request_log,
                                                                #   tool_calls, ...).  USED BY: application/engine/flow (flow_builder);
                                                                #   application/engine/llm (call_recorder); application/engine/profile (profile_runner);
                                                                #   application/engine/session (message_service); application/engine/steps
                                                                #   (code_step_context, mcp_action, operator_attempts, tool_caller); scripts/run_profile.
                                                                #   TESTS: 5 test file(s) import it. SIZE: 146 lines.
            helpers/                                            # [3 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                log_llm_call.py                                 # WHAT: The INFO line of every LLM call: which profile, flow, step and model, and how
                                                                #   much. Never the text, a token of a client or a tool value (docs/security/security.md;
                                                                #   `tests/architecture/application_guard/test_logging.py` checks the keys). It was `CallLogLine.log`: it
                                                                #   stores nothing, so it is a function; the metrics of a message are given the function
                                                                #   to call, so a test can give another one.  DEFINES: def log_llm_call().  USED BY:
                                                                #   composition_root/application_services; scripts/run_profile.  TESTS: 6 test file(s)
                                                                #   import it. SIZE: 32 lines.
                reported_texts.py                               # WHAT: What was sent to the model, as the usage report shows it: the system prompt and
                                                                #   the message, as chat messages, cut at 100,000 characters. They hold the user's words
                                                                #   and what a tool returned: they go to the trace (Langfuse, security.md) and nowhere
                                                                #   else, never to a log line. It was `ReportedTexts.input_of`.  DEFINES: def
                                                                #   reported_input_text(); def reported_output_text().  USED BY: application/engine/llm
                                                                #   (call_recorder).  TESTS: 3 test file(s) import it. SIZE: 33 lines.
        profile/                                                # [4 files]
            __init__.py                                         # Package marker of `profile/` (empty): makes the folder importable; holds no code.
            profile_gate.py                                     # WHAT: Which profile a request may run: the one it names, or `default` when it names
                                                                #   none (no token needed), if its token is right (`decide_access` of the domain, which
                                                                #   compares the SHA-256 in constant time). An unknown profile, a disabled one, a name
                                                                #   that is not a profile name, a missing token and a wrong token are the SAME refusal for
                                                                #   the client, so it cannot find out which profiles exist;  DEFINES: class ProfileGate
                                                                #   (profile_for).  USED BY: application/engine/session (message_service);
                                                                #   composition_root/application_services.  TESTS: 2 test file(s) import it. SIZE: 54
                                                                #   lines.
            profile_runner.py                                   # WHAT: Runs one message through the flow of ONE profile. The profile says which flow,
                                                                #   which models and which tools; the service does not choose between flows: the client
                                                                #   asks a profile and chains them itself (PR-005 section 2). A run that stopped to ask
                                                                #   the user is resumed by the next message of a profile that runs the same flow
                                                                #   (`Profile.check_waiting_run`).  DEFINES: class ProfileRunner (run).  USED BY:
                                                                #   application/engine/session (message_service); composition_root/application_services;
                                                                #   scripts/run_profile.  TESTS: 2 test file(s) import it. SIZE: 47 lines.
            state_inputs.py                                     # WHAT: What a new run starts with besides the user's message: the fields the profile
                                                                #   fills itself (`initial_state` of its file, Q13-7 A: it was checked and never applied)
                                                                #   and the checked `inputs` of the request, which win over it. A client's input is DATA:
                                                                #   it fills a field of the state and is never added to a prompt as text.  DEFINES: class
                                                                #   StateInputs (initial_values, apply, announce_movements).  USED BY:
                                                                #   application/engine/profile (profile_runner); composition_root/application_services.
                                                                #   TESTS: 3 test file(s) import it. SIZE: 70 lines.
        session/                                                # [4 files]
            __init__.py                                         # Package marker of `session/` (empty): makes the folder importable; holds no code.
            message_service.py                                  # WHAT: One message of a session, from the request to the answer: the request must be
                                                                #   valid, the session must exist, the profile must be allowed, the waiting question (if
                                                                #   any) is resolved, the `inputs` are read, the profile runs, the exchange is remembered,
                                                                #   and the question the run left (if any) is kept with a new id. It is made ONCE (D5):
                                                                #   what belongs to one message (its metrics, the run) is made inside `handle`.  DEFINES:
                                                                #   class MessageService (handle).  USED BY: application/engine/session (session_service);
                                                                #   composition_root/application_services.  TESTS: 1 test file(s) import it. SIZE: 177
                                                                #   lines.
            session_registry.py                                 # WHAT: The started sessions, in memory (lost when the service restarts). The HTTP layer
                                                                #   serves the messages from a pool of threads, so the dictionary is behind a lock (the
                                                                #   old one was a plain dict). A session holds the user's words and personal data: nothing
                                                                #   here logs one.  DEFINES: class SessionRegistry (add, get, remove).  USED BY:
                                                                #   application/engine/session (message_service, session_service);
                                                                #   composition_root/application_services.  TESTS: 2 test file(s) import it. SIZE: 32
                                                                #   lines.
            session_service.py                                  # WHAT: What the HTTP layer calls: start and end a session, send a message, and whether
                                                                #   the service can attempt one. Starts and ends sessions itself and hands each message to
                                                                #   the `MessageService`. A session is made from the plain values of the request, so the
                                                                #   domain decides what a valid username or email is: a request it refuses is
                                                                #   `INVALID_REQUEST` (Q13-3 A), not a failure of the service.  DEFINES: class
                                                                #   SessionService (start_session, end_session, message_received, is_available).  USED BY:
                                                                #   composition_root/application_services.  TESTS: 2 test file(s) import it. SIZE: 81
                                                                #   lines.
        steps/                                                  # [18 files]
            __init__.py                                         # Package marker of `steps/` (empty): makes the folder importable; holds no code.
            step_builder.py                                     # WHAT: A domain `Step` turned into what a flow runs. A step that calls a model once is
                                                                #   run by `_llm_function`; a code step is the function the caller gives for it (the flow
                                                                #   builder makes those: they need the tools, the metrics and the scope); a step run once
                                                                #   per action is not a position of a flow, it is run by the action executor, so a flow
                                                                #   that lists one is refused. It was `build_step_function` of `runtime/step/build.py`.
                                                                #   DEFINES: class StepBuilder (build).  USED BY: application/engine/flow (flow_builder).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 78 lines.
            code/                                               # [12 files]
                __init__.py                                     # Package marker of `code/` (empty): makes the folder importable; holds no code.
                action_asker.py                                 # WHAT: One call to a model for ONE action: it is told the action and what its step adds
                                                                #   (`{"action": ..., **extra}`, written by `ModelInputText`) and it answers with the
                                                                #   actions schema; the output and the error of the first action of its answer are what
                                                                #   come back. It was `_ask`.  DEFINES: class ActionAsker (ask).  USED BY:
                                                                #   application/engine/steps (action_executor, operator_attempts, tool_result_cleaner).
                                                                #   TESTS: 4 test file(s) import it. SIZE: 38 lines.
                action_executor.py                              # WHAT: Runs the planned actions in dependency order, one call each. An action is ready
                                                                #   when everything it needs is settled; it is told their results. Its type picks the way:
                                                                #   a tool call (the operator, or code when the plan is complete; then the result is
                                                                #   cleaned) or any other work (the worker). A failed action does not stop the others: it
                                                                #   fails the ones that need it, and the writer reads the reason from the action.
                                                                #   DEFINES: class ActionExecutor (run); def inputs_needed_by(); def is_action_ready();
                                                                #   def settle_ready_actions().  USED BY: application/engine/steps (code_steps).  TESTS: 3
                                                                #   test file(s) import it. SIZE: 212 lines.
                code_step_context.py                            # WHAT: Everything a code step may need to run, given by the flow builder: the caller of
                                                                #   the models, the servers the step may use and the tools port it sees (both already
                                                                #   limited by its scope), the channel the MCP adapter reports into, the metrics of the
                                                                #   message, the settings (tries, tool calls, speech) and the text writer, the
                                                                #   declarations of the steps the action executor runs (`cognitive_worker`,
                                                                #   `mcp_operator`,...  DEFINES: class CodeStepContext.  USED BY: application/engine/flow
                                                                #   (flow_builder); application/engine/steps (action_executor, gesture_builder,
                                                                #   code_steps, motion_validator, +1).  TESTS: 1 test file(s) import it. SIZE: 37 lines.
                gesture_builder.py                              # WHAT: Makes the arm gesture that goes with a spoken reply, from the emotion the reader
                                                                #   found. Plain code, no model: the movements are random, shaped by the emotion
                                                                #   (`operations/gesture`), and the generator comes from the random port (seeded when
                                                                #   `AI_AGENT_EXPRESSION_SEED` says so). The rule that checks a movement sequence checks
                                                                #   the result as a safety net;  DEFINES: class GestureBuilder (run).  USED BY:
                                                                #   application/engine/steps (code_steps).  TESTS: 1 test file(s) import it. SIZE: 54
                                                                #   lines.
                mcp_action.py                                   # WHAT: An action that calls a tool. In order: the plan must not need a confirmation
                                                                #   that was not given; at most `AI_AGENT_MAX_MCP_CALLS_PER_MESSAGE` tool actions run in a
                                                                #   message (a retry of the same action does not count; the profile's number wins over the
                                                                #   variable); an independent action whose tool and arguments are in the plan is called by
                                                                #   CODE, so no model rewrites the answer (ADR-019);  DEFINES: class McpAction (begin,
                                                                #   run).  USED BY: application/engine/steps (action_executor).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 104 lines.
                motion_validator.py                             # WHAT: Checks that the movement sequence the planner wrote can be done. Plain code, no
                                                                #   model, so it is cheap and always gives the same answer. One bad movement refuses the
                                                                #   whole sequence: half of a choreography is never sent. A refusal carries a sentence the
                                                                #   robot can say out loud. The rule and its sentences are `operations/movement`.
                                                                #   DEFINES: class MotionValidator (run).  USED BY: application/engine/steps (code_steps).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 29 lines.
                operator_attempts.py                            # WHAT: The MCP operator asked again while it gives nothing, up to
                                                                #   `AI_AGENT_MAX_ATTEMPTS` times. Each try is watched: the tool calls the adapter reports
                                                                #   are recorded in the metrics even when the try raised, and a failure that asking again
                                                                #   cannot fix (a timeout, a tool error that is not worth a retry) stops the loop, because
                                                                #   asking the model again would call the tool again. It was the loop of `_run_mcp`.
                                                                #   DEFINES: class OperatorAttempts (run).  USED BY: application/engine/steps
                                                                #   (action_executor, mcp_action).  TESTS: 2 test file(s) import it. SIZE: 67 lines.
                tool_caller.py                                  # WHAT: The fast flow (ADR-019, T-08.5): calls, in code, the tool the tool selector
                                                                #   chose and keeps its answer as the output of the action. No model runs here and the
                                                                #   answer is not rewritten. It runs at most ONE tool call and only a read-only tool: the
                                                                #   fast path has no safety gate step, so the check is here.  DEFINES: class ToolCaller
                                                                #   (run).  USED BY: application/engine/steps (code_steps).  TESTS: 1 test file(s) import
                                                                #   it. SIZE: 72 lines.
                tool_result_cleaner.py                          # WHAT: The raw result of a tool is cleaned before other actions use it. An answer that
                                                                #   already starts with the `key: value` lines of the tool contract is clean: no model
                                                                #   copies it again (T-08.3). Otherwise the data engineer cleans it, and the raw result is
                                                                #   kept when the engineer gives nothing. It was `_normalize`.  DEFINES: class
                                                                #   ToolResultCleaner (clean).  USED BY: application/engine/steps (action_executor,
                                                                #   mcp_action).  TESTS: 2 test file(s) import it. SIZE: 30 lines.
                helpers/                                        # [2 files]
                    __init__.py                                 # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                    code_steps.py                               # WHAT: The names a `kind: code` declaration may give as its `function`.  DEFINES: def
                                                                #   code_step_names(); def build_code_step().  USED BY: application/engine/assembly
                                                                #   (check_known_names); application/engine/flow (flow_builder).  TESTS: 1 test file(s)
                                                                #   import it. SIZE: 44 lines.
            helpers/                                            # [2 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                named_functions.py                              # WHAT: The user message with the earlier turns before it and the answers the user gave
                                                                #   after it (the triage and the motion planner).  DEFINES: def message_with_history();
                                                                #   def planner_input(); def safety_input(); def exchange_text(); def selector_input();
                                                                #   def worker_extra().  USED BY: application/engine/assembly (check_known_names);
                                                                #   application/engine/steps (action_executor, step_builder).  TESTS: 4 test file(s)
                                                                #   import it. SIZE: 150 lines.
            runtime_prompts/                                    # [2 files]
                __init__.py                                     # Package marker of `runtime_prompts/` (empty): makes the folder importable; holds no
                                                                #   code.
                answer_checker_prompt.py                        # WHAT: The prompt the runtime runs itself when the user replied to a question of the
                                                                #   assistant: was it the answer, a yes or a no, a reply that does not answer, or a
                                                                #   request to stop? Any flow that pauses uses it. It has models (the model sets name it)
                                                                #   and a prompt file but no `step_defs` file, and a profile cannot change its prompt
                                                                #   (`operations/assembly/runtime_steps.py`). It was `make_answer_checker`, a `PhaseSpec`.
                                                                #   DEFINES: class AnswerCheckerPrompt (default_models, intent, response_format,
                                                                #   user_message).  USED BY: application/engine/flow (answer_checker, flow_builder).
                                                                #   TESTS: 1 test file(s) import it. SIZE: 71 lines.
    gateways/                                                   # [27 files] every call to the outside, through a port, apart from the agent itself
        __init__.py                                             # Package marker of `gateways/` (empty): makes the folder importable; holds no code.
        clock/                                                  # [2 files]
            __init__.py                                         # Package marker of `clock/` (empty): makes the folder importable; holds no code.
            current_date_text.py                                # WHAT: The current date and time as the system prompt says it, for example `Monday,
                                                                #   2026-09-21, 14:03 (UTC+02:00)` (it was `now_text` of `support/clock.py`).  DEFINES:
                                                                #   class CurrentDateText (now_text).  USED BY: application/engine/flow (flow_builder);
                                                                #   application/engine/llm (system_prompt_builder).  TESTS: 6 test file(s) import it.
                                                                #   SIZE: 19 lines.
        files/                                                  # [6 files]
            __init__.py                                         # Package marker of `files/` (empty): makes the folder importable; holds no code.
            config_loader.py                                    # WHAT: Reads everything the agent is made of, once, through the configuration source:
                                                                #   the profiles, flows, step declarations and model sets, and the catalog of the fields
                                                                #   of the state, as plain data in a `ConfigSnapshot`. A file that cannot be used (it
                                                                #   could not be read, or its `schema_version` is not supported) is kept in `errors` by
                                                                #   kind and name instead of stopping the load: the assembler decides what that means.
                                                                #   DEFINES: class ConfigLoader (load, mcp_servers).  USED BY: application/engine/assembly
                                                                #   (agent_assembler); composition_root/application_services.  TESTS: 6 test file(s)
                                                                #   import it. SIZE: 69 lines.
            file_existence_check.py                             # WHAT: Every file of `schema/response/` a step names exists, is JSON, and has the key
                                                                #   the step takes from it (the pieces of an answer, and the actions schema of a step run
                                                                #   once per action). The domain keeps the names; whether the files are there is a thing
                                                                #   only the application can see. The prompt files are read by `PromptReader`, which fails
                                                                #   on a missing one. It was `_check_pieces` and `_schema_file` of the old assembly.
                                                                #   DEFINES: class FileExistenceCheck (check).  USED BY: application/engine/assembly
                                                                #   (agent_assembler); composition_root/application_services.  TESTS: 4 test file(s)
                                                                #   import it. SIZE: 60 lines.
            price_list_loader.py                                # WHAT: What every model the service knows costs (USD per 1M tokens), read from the
                                                                #   price files of `config/` through the resource port. A file that is missing or has a
                                                                #   bad entry is left out with a warning (the old loader skipped it silently): the calls
                                                                #   of its models then have no cost (None), not a free one.  DEFINES: class
                                                                #   PriceListLoader (load).  USED BY: composition_root/application_services;
                                                                #   scripts/run_profile.  TESTS: 2 test file(s) import it. SIZE: 30 lines.
            prompt_reader.py                                    # WHAT: Reads the prompt texts at start, through the configuration source: the prompt of
                                                                #   each step that calls a model (`step_defs/<name>.json` names a file) and what each
                                                                #   profile does to the prompt of a step (`overrides.<step>.prompt_replace` and
                                                                #   `prompt_append`: a file under `prompts/` or a text written in the profile). A file
                                                                #   that cannot be read is a problem of the step or of the profile that names it, which is
                                                                #   not used.  DEFINES: class PromptReader (of_steps, of_profiles).  USED BY:
                                                                #   application/engine/assembly (agent_assembler); composition_root/application_services.
                                                                #   TESTS: 4 test file(s) import it. SIZE: 76 lines.
            schema_loader.py                                    # WHAT: A file of `schema/response/` through the resource port, read once. Each call
                                                                #   returns its own copy, so a step that changes it (the server names of the actions)
                                                                #   never changes what the next step reads.  DEFINES: class SchemaLoader (load).  USED BY:
                                                                #   application/engine/flow (flow_builder); application/engine/llm (answer_schema).
                                                                #   TESTS: 5 test file(s) import it. SIZE: 27 lines.
        model/                                                  # [6 files]
            __init__.py                                         # Package marker of `model/` (empty): makes the folder importable; holds no code.
            fallback_caller.py                                  # WHAT: The next models of the list of a step, once each and in order, ONLY after the
                                                                #   chosen model was out of capacity (429, any 5xx, a timeout, no connection; ADR-014).
                                                                #   Any other failure never goes to another model (the same prompt and the user's data
                                                                #   would go to another provider for nothing). A fallback model sees the same request as
                                                                #   the one it replaces. Each failure is logged by model id and error type only.  DEFINES:
                                                                #   class FallbackCaller (ask).  USED BY: application/engine/flow (flow_builder);
                                                                #   application/gateways/model (model_caller).  TESTS: 2 test file(s) import it. SIZE: 60
                                                                #   lines.
            model_answer.py                                     # WHAT: What a call to a model came to: the response, the model that really answered
                                                                #   (the chosen one, or a fallback model) and when the call started and ended (wall clock,
                                                                #   nanoseconds) and how long it took (retries, waits and fallback included). It is data:
                                                                #   whoever asked decides what to record.  DEFINES: class ModelAnswer.  USED BY:
                                                                #   application/gateways/model (model_caller).  TESTS: 0 test file(s) import it. SIZE: 18
                                                                #   lines.
            model_caller.py                                     # WHAT: The call of ONE step to a model with everything around it: the retries of the
                                                                #   chosen model, then the fallback models after a lack of capacity, and its time
                                                                #   (retries, waits and fallback included). It records nothing: it gives back a
                                                                #   `ModelAnswer` and the caller decides. When nothing answers, an `AgentFailure` says
                                                                #   what happened to the chosen model and in which step. It was `PhaseRunner.send`.
                                                                #   DEFINES: class ModelCaller (send).  USED BY: application/engine/flow (flow_builder);
                                                                #   application/engine/llm (recording_model_caller).  TESTS: 2 test file(s) import it.
                                                                #   SIZE: 82 lines.
            retry_wait.py                                       # WHAT: Waits before the next try of an LLM call. Only a lack of capacity is waited for,
                                                                #   the wait doubles on every try up to eight times the base (`operations/failure`), and a
                                                                #   base of 0 means no wait. The sleep goes through the clock port, so a test takes no
                                                                #   real time.  DEFINES: class RetryWait (wait).  USED BY: application/engine/flow
                                                                #   (flow_builder); application/gateways/model (retrying_caller).  TESTS: 3 test file(s)
                                                                #   import it. SIZE: 29 lines.
            retrying_caller.py                                  # WHAT: Asks ONE model, again after a failure that can get better: up to
                                                                #   `AI_AGENT_MAX_ATTEMPTS` tries in all, waiting a little after a lack of capacity. It
                                                                #   does not ask again when the error cannot get better (a bad request, a refused key, an
                                                                #   unknown model) or when the quota of the DAY is gone. **An answer the domain refuses
                                                                #   (`InvalidValue`, a `ValueError`) is retried like any other, then fails** (Q13-1 A).
                                                                #   DEFINES: class RetryingCaller (ask).  USED BY: application/engine/flow (flow_builder);
                                                                #   application/gateways/model (model_caller).  TESTS: 2 test file(s) import it. SIZE: 55
                                                                #   lines.
        settings/                                               # [2 files]
            __init__.py                                         # Package marker of `settings/` (empty): makes the folder importable; holds no code.
            agent_settings.py                                   # WHAT: Every setting the agent reads from the variables, in one place, through the
                                                                #   settings port: how many requests a session remembers (`history_limit`), the tries and
                                                                #   the wait between them (`max_attempts`, `retry_wait_seconds`), the speech of the robot
                                                                #   for its gestures (`speech_rate`, `gesture_seed`) and the tool actions of a message
                                                                #   (`max_mcp_calls`, `parallel_actions`).  DEFINES: class AgentSettings (history_limit,
                                                                #   max_attempts, retry_wait_seconds, speech_rate, gesture_seed, ...).  USED BY:
                                                                #   application/engine/flow (flow_builder, step_attempts); application/engine/profile
                                                                #   (state_inputs); application/engine/session (message_service); application/engine/steps
                                                                #   (action_executor, code_step_context, gesture_builder, mcp_action, +1);
                                                                #   application/gateways/model (retry_wait, retrying_caller);
                                                                #   composition_root/application_services.  TESTS: 11 test file(s) import it. SIZE: 142
                                                                #   lines.
        tools/                                                  # [8 files]
            __init__.py                                         # Package marker of `tools/` (empty): makes the folder importable; holds no code.
            context_tool_activity.py                            # WHAT: What the MCP adapter tells the step that is running, kept in two context
                                                                #   variables (D8). A step wraps one attempt in `watch_attempt()` and the run of a message
                                                                #   in `wait_budget(seconds)`; the adapter reports into them from the same context. A
                                                                #   thread the executor starts must be started with `contextvars.copy_context().run`: it
                                                                #   then shares the same objects. Nothing happens when nobody is watching.  DEFINES: class
                                                                #   ContextToolActivity (watch_attempt, wait_budget, report_call, report_final_failure,
                                                                #   remaining_wait_seconds, ...).  USED BY: application/engine/flow (flow_builder);
                                                                #   application/engine/steps (action_executor, code_step_context, mcp_action,
                                                                #   operator_attempts, +1); composition_root/application_services;
                                                                #   composition_root/create_app; scripts/run_profile.  TESTS: 8 test file(s) import it.
                                                                #   SIZE: 73 lines.
            direct_tool_call.py                                 # WHAT: A tool call whose tool and arguments are already decided is made by code, not by
                                                                #   a model that rewrites the answer (ADR-019, T-08.3). The action executor uses it for
                                                                #   every independent tool action and the fast flow for its one. It names no server and no
                                                                #   tool: it works on what an action says and on what a tool answers. It was
                                                                #   `call_directly` of `support/tools/direct_call.py`.  DEFINES: class DirectToolCall
                                                                #   (call).  USED BY: application/engine/steps (mcp_action, tool_caller).  TESTS: 1 test
                                                                #   file(s) import it. SIZE: 39 lines.
            scoped_tools.py                                     # WHAT: The tools port a step sees: only the tools its scope allows. A call goes through
                                                                #   the scope of the step, so a tool it does not allow is refused by the adapter and no
                                                                #   server is called; the `scope` a caller passes is ignored on purpose (the step's own
                                                                #   scope always applies).  DEFINES: class ScopedTools (list_tools, call_tool).  USED BY:
                                                                #   application/gateways/tools (tool_scopes).  TESTS: 2 test file(s) import it. SIZE: 30
                                                                #   lines.
            tool_scopes.py                                      # WHAT: The tools a step of a flow may use for one profile (PR-005 section 5, T-05.13):
                                                                #   those that EVERY level that is set allows. The levels, in order: the profile's
                                                                #   `tools`, its `flows.<flow>.tools`, the flow file's `tools`, the `tools` of the step in
                                                                #   the flow file, and the profile's `overrides.<step>.tools`. A level that sets nothing
                                                                #   adds no limit.  DEFINES: class ToolScopes (scope_of, server_names, tools_for).  USED
                                                                #   BY: application/engine/flow (flow_builder); scripts/tables/profile_tables.  TESTS: 1
                                                                #   test file(s) import it. SIZE: 53 lines.
            tool_servers.py                                     # WHAT: The MCP servers a step may use and how they are shown to the model (it was
                                                                #   `mcp_servers.py`). `server_names` are the servers the step's scope allows; `tools` is
                                                                #   the port the step sees (already scoped). Without a port every server is named and
                                                                #   shown with no tools; with one, a server that offers no tools (it is down, or none of
                                                                #   its tools is allowed) is left out for this message.  DEFINES: class ToolServers
                                                                #   (names, describe, offered_tool, all_tools).  USED BY: application/engine/flow
                                                                #   (flow_builder); application/engine/steps (action_executor, code_step_context,
                                                                #   mcp_action, tool_caller, +2); application/gateways/tools (direct_tool_call).  TESTS: 3
                                                                #   test file(s) import it. SIZE: 78 lines.
            tool_wait_limit.py                                  # WHAT: no docstring; see what it defines.  DEFINES: values TOOL_WAIT_SECONDS.  USED BY:
                                                                #   application/engine/steps (action_executor, tool_caller).  TESTS: 2 test file(s) import
                                                                #   it. SIZE: 3 lines.
            wait_budget_holder.py                               # WHAT: The budget of one message, shared by the threads that call tools: the domain
                                                                #   budget is immutable, so a lock guards the one that is current.  DEFINES: class
                                                                #   WaitBudgetHolder (remaining, spend).  USED BY: application/gateways/tools
                                                                #   (context_tool_activity).  TESTS: 0 test file(s) import it. SIZE: 25 lines.
        usage/                                                  # [2 files]
            __init__.py                                         # Package marker of `usage/` (empty): makes the folder importable; holds no code.
            usage_report.py                                     # WHAT: Hands every call to the usage reporter, when there is one. Reporting is
                                                                #   optional: a reporter that fails never breaks a call (the exception is swallowed on
                                                                #   purpose, and not logged: its text could hold what was reported).  DEFINES: class
                                                                #   UsageReport (report_request, report_tool_call).  USED BY: application/engine/metrics
                                                                #   (message_metrics); application/engine/session (message_service);
                                                                #   composition_root/application_services; scripts/run_profile.  TESTS: 7 test file(s)
                                                                #   import it. SIZE: 34 lines.
    mappers/                                                    # [4 files] turn a run's result into the answer of /message
        __init__.py                                             # Package marker of `mappers/` (empty): makes the folder importable; holds no code.
        inbound/                                                # [3 files]
            __init__.py                                         # Package marker of `inbound/` (empty): makes the folder importable; holds no code.
            helpers/                                            # [2 files]
                __init__.py                                     # Package marker of `helpers/` (empty): makes the folder importable; holds no code.
                message_response_mapper.py                      # WHAT: The answer of /session/message from the result of a run. It converts; the
                                                                #   service decides. `pause_id` and `output` are None when they do not apply. It was
                                                                #   `MessageResponseMapper.of`: it stores nothing, so it is a function.  DEFINES: def
                                                                #   message_response_of().  USED BY: application/engine/session (message_service).  TESTS:
                                                                #   1 test file(s) import it. SIZE: 31 lines.
    ports/                                                      # [14 files] abstract interfaces for everything outside the process; infrastructure implements them
        __init__.py                                             # Package marker of `ports/` (empty): makes the folder importable; holds no code.
        inbound/                                                # [3 files]
            __init__.py                                         # Package marker of `inbound/` (empty): makes the folder importable; holds no code.
            session_port.py                                     # WHAT: What the HTTP layer calls: the three operations of a session and whether the
                                                                #   service can attempt a message.  DEFINES: class SessionInboundPort (start_session,
                                                                #   end_session, message_received, is_available).  USED BY: application/engine/session
                                                                #   (session_service); composition_root/inbound_adapters;
                                                                #   infrastructure/inbound/http/health_routes; infrastructure/inbound/http/session_routes.
                                                                #   TESTS: 2 test file(s) import it. SIZE: 33 lines.
            tool_activity_port.py                               # WHAT: What the MCP adapter tells the step that is running while a tool is called, and
                                                                #   what it asks it: the calls made, a failure that asking again cannot fix, and how long
                                                                #   the message may still wait for tools. The Vercel SDK runs the tool loop INSIDE
                                                                #   `ask()`, so a step cannot see the tool answers any other way. Nothing happens when no
                                                                #   step is watching. It never carries an argument or an answer of a tool.  DEFINES: class
                                                                #   ToolActivityPort (report_call, report_final_failure, remaining_wait_seconds,
                                                                #   spend_wait_seconds).  USED BY: application/gateways/tools (context_tool_activity);
                                                                #   composition_root/mcp_adapters; infrastructure/outbound/mcp/execution/tool_executor.
                                                                #   TESTS: 3 test file(s) import it. SIZE: 34 lines.
        outbound/                                               # [10 files]
            __init__.py                                         # Package marker of `outbound/` (empty): makes the folder importable; holds no code.
            clock_port.py                                       # WHAT: Time, and the wait. The application never reads the system clock or sleeps
                                                                #   itself, so a test can run a retry with no real time.  DEFINES: class ClockPort (now,
                                                                #   monotonic, time_ns, sleep).  USED BY: application/engine/flow (flow_builder);
                                                                #   application/gateways/clock (current_date_text); application/gateways/model
                                                                #   (model_caller, retry_wait); composition_root/mcp_adapters;
                                                                #   composition_root/outbound_adapters; infrastructure/outbound/clock/system_clock;
                                                                #   infrastructure/outbound/mcp/execution/tool_executor.  TESTS: 1 test file(s) import it.
                                                                #   SIZE: 32 lines.
            config_source_port.py                               # WHAT: What the agent is made of: its profiles, flows, step declarations, model sets,
                                                                #   MCP servers and prompts. They are read once at start. The data is plain (no Python
                                                                #   inside a file); today they are files, later they may come from another source. A file
                                                                #   that cannot be read is named in `Loaded.errors`.  DEFINES: class ConfigSourcePort
                                                                #   (load_profiles, load_flows, load_step_defs, load_model_sets, load_mcp_servers, ...).
                                                                #   USED BY: application/gateways/files (config_loader, prompt_reader);
                                                                #   composition_root/outbound_adapters; infrastructure/outbound/config/file_config_source.
                                                                #   TESTS: 3 test file(s) import it. SIZE: 44 lines.
            ids_port.py                                         # WHAT: Makes the ids the service hands out, so a test can know them.  DEFINES: class
                                                                #   IdsPort (new_session_id, new_pause_id, new_trace_id, new_request_id).  USED BY:
                                                                #   application/engine/metrics (message_metrics); application/engine/session
                                                                #   (message_service, session_service); composition_root/outbound_adapters;
                                                                #   infrastructure/outbound/ids/uuid_ids.  TESTS: 1 test file(s) import it. SIZE: 27
                                                                #   lines.
            llm_port.py                                         # WHAT: no docstring; see what it defines.  DEFINES: class LLMOutboundPort (ask,
                                                                #   is_available).  USED BY: application/engine/flow (flow_builder);
                                                                #   application/engine/session (session_service); application/gateways/model
                                                                #   (fallback_caller, retrying_caller); composition_root/outbound_adapters;
                                                                #   infrastructure/outbound/llm/vercel/adapter; scripts/mock_llm.  TESTS: 3 test file(s)
                                                                #   import it. SIZE: 22 lines.
            mcp_tools_port.py                                   # WHAT: What the agent needs from the MCP servers: which tools each one offers and a way
                                                                #   to call one.  DEFINES: class McpToolsPort (list_tools, call_tool).  USED BY:
                                                                #   application/engine/flow (flow_builder); application/engine/llm
                                                                #   (recording_model_caller, step_caller); application/engine/steps (action_asker,
                                                                #   code_step_context, mcp_action, operator_attempts, +1); application/gateways/model
                                                                #   (fallback_caller, model_caller, retrying_caller); application/gateways/tools
                                                                #   (direct_tool_call, scoped_tools, tool_scopes, tool_servers); application/ports
                                                                #   (llm_port); infrastructure/outbound/llm/shared/tools/handlers; +6 more places.  TESTS:
                                                                #   4 test file(s) import it. SIZE: 24 lines.
            random_port.py                                      # WHAT: Where randomness comes from (the arm gestures). The domain takes the generator
                                                                #   as an argument.  DEFINES: class RandomPort (generator).  USED BY:
                                                                #   application/engine/flow (flow_builder); application/engine/steps (code_step_context,
                                                                #   gesture_builder); composition_root/outbound_adapters;
                                                                #   infrastructure/outbound/random/system_random.  TESTS: 1 test file(s) import it. SIZE:
                                                                #   16 lines.
            resource_port.py                                    # WHAT: The files that ship with the project (prompts, JSON schemas, price files), read
                                                                #   by a path relative to the project root, written with `/`. The application never opens
                                                                #   a file itself.  DEFINES: class ResourcePort (read_text, read_json).  USED BY:
                                                                #   application/engine/flow (flow_builder); application/engine/llm
                                                                #   (system_prompt_builder); application/gateways/files (file_existence_check,
                                                                #   price_list_loader, schema_loader); composition_root/outbound_adapters;
                                                                #   infrastructure/outbound/config/file_resources.  TESTS: 2 test file(s) import it. SIZE:
                                                                #   23 lines.
            settings_port.py                                    # WHAT: The settings of a run (today environment variables). The application never reads
                                                                #   the environment itself.  DEFINES: class SettingsPort (get).  USED BY:
                                                                #   application/gateways/settings (agent_settings); composition_root/mcp_adapters;
                                                                #   composition_root/outbound_adapters;
                                                                #   infrastructure/outbound/config/environment_settings;
                                                                #   infrastructure/outbound/config/file_config_source;
                                                                #   infrastructure/outbound/llm/shared/providers/config;
                                                                #   infrastructure/outbound/mcp/catalog/availability; +4 more places.  TESTS: 2 test
                                                                #   file(s) import it. SIZE: 18 lines.
            usage_reporter_port.py                              # WHAT: Receives every LLM call and every tool call of a message. It must never raise.
                                                                #   DEFINES: class UsageReporterPort (report, report_tool_call).  USED BY:
                                                                #   application/gateways/usage (usage_report); composition_root/outbound_adapters;
                                                                #   infrastructure/outbound/usage/langfuse.  TESTS: 2 test file(s) import it. SIZE: 21
                                                                #   lines.

```
