# Old to new, as built (T-10.19)

The two tables of [application-layout.md](application-layout.md) were the PLAN of 2026-11-18; some places were built under another name. This is the table of what exists, one row for each of the 66 files of `old/application` and the 67 of `old/tests`; `python tests/session_runtime/golden/old_map.py` checks that every file of `old/` has a row and that every path named here exists. A path that starts with `domain/` is in the new domain (epic T-09); one without a prefix is under `application/`.

## `old/application` (66 files)

| Old file | New place |
|---|---|
| `assembly/assemble.py` | `engine/application/assembly/agent_assembler.py`, `build_config_objects.py`, `prompt_reader.py`, `file_existence_check.py`, `check_known_names.py`, `profile_hash_book.py`, `dependent_problems.py`; the checks over objects are `engine/domain/operations/assembly/` |
| `assembly/config_snapshot.py` | `engine/application/services/files/config_loader.py`, `schema_version_check.py`; the data is `engine/domain/base_objects/_shared/value_objects/config_snapshot.py` |
| `assembly/flow_file.py` | dropped: `Flow.from_dict` (`engine/domain/base_objects/flow/flow.py`) |
| `dtos/inbound/base_request.py` | `session_runtime/application/dtos/inbound/base/base_request_dto.py`, `base_response_dto.py` |
| `dtos/inbound/message.py` | dropped (D6): `TextRequestDTO` copied fields; the message DTOs are `session_runtime/application/dtos/inbound/message/message_received_request_dto.py` and `message_received_response_dto.py` |
| `dtos/inbound/session.py` | `session_runtime/application/dtos/inbound/start_session/start_session_request_dto.py`, `start_session_response_dto.py`, `end_session_request_dto.py`, `end_session_response_dto.py` |
| `dtos/outbound/config.py` | `engine/application/dtos/outbound/config.py` |
| `dtos/outbound/llm.py` | `engine/application/dtos/outbound/llm.py` |
| `dtos/outbound/tools.py` | `engine/application/dtos/outbound/tools.py` |
| `dtos/outbound/usage.py` | `engine/application/dtos/outbound/usage.py` |
| `mappers/inbound/message_mapper.py` | `session_runtime/application/mappers/inbound/message/message_response_mapper.py` |
| `mappers/outbound/response_mapper.py` | `Response.from_model_json` and `from_sections` in `session_runtime/domain/base_objects/default_response/response.py` |
| `ports/inbound/message_flow_ports.py` | dropped: `MessageFlowService` is `session_runtime/application/runtime/session/message_service.py`, called only by `SessionService` |
| `ports/inbound/session.py` | `session_runtime/application/ports/inbound/session_port.py` |
| `ports/outbound/config_ports.py` | `engine/application/ports/outbound/config_source_port.py` |
| `ports/outbound/environment_ports.py` | `engine/application/ports/outbound/resource_port.py`, `settings_port.py` |
| `ports/outbound/llm_ports.py` | `engine/application/ports/outbound/llm_port.py` |
| `ports/outbound/mcp_ports.py` | `engine/application/ports/outbound/mcp_tools_port.py` |
| `ports/outbound/tool_failures.py` | `engine/application/ports/inbound/tool_activity_port.py` and `session_runtime/application/runtime/tools/context_tool_activity.py`; the data is `engine/domain/base_objects/mcp/entities/tool_failures.py` |
| `ports/outbound/tool_wait_budget.py` | `engine/application/ports/inbound/tool_activity_port.py`, `session_runtime/application/runtime/tools/wait_budget_holder.py`, `tool_wait_limit.py`; `engine/domain/base_objects/mcp/value_objects/tool_wait_budget.py` |
| `ports/outbound/usage_ports.py` | `engine/application/ports/outbound/usage_reporter_port.py` |
| `runtime/flow/conditions.py` | `engine/domain/base_objects/flow/value_objects/pause_condition_name.py`; `session_runtime/application/runtime/flow/pause_maker.py` |
| `runtime/flow/flow.py` | `engine/domain/base_objects/flow/flow.py`; `session_runtime/domain/base_objects/session_objects/flow_run/value_objects/built_flow.py` |
| `runtime/flow/hooks.py` | `engine/domain/base_objects/flow/value_objects/hook_name.py`; `session_runtime/domain/operations/flow/`, `session_runtime/application/runtime/flow/flow_runner.py` (result and new state) |
| `runtime/flow/pause/answer_check.py` | `session_runtime/application/runtime/flow/answer_checker.py`, `resume_handler.py`; `session_runtime/domain/base_objects/session_objects/flow_run/value_objects/answer_check.py` |
| `runtime/flow/pause/clarification.py` | `session_runtime/application/runtime/flow/clarifier.py`, `pause_maker.py`; the prompt is `session_runtime/domain/operations/prompting/clarification_prompt.py` |
| `runtime/flow/pipeline.py` | `session_runtime/application/runtime/flow/flow_runner.py`, `flow_builder.py`, `step_attempts.py` |
| `runtime/profile/access.py` | `session_runtime/application/selector/profile_gate.py`; `engine/domain/base_objects/profile/value_objects/token_hash.py` |
| `runtime/profile/assembled.py` | `engine/domain/base_objects/agent_configuration/value_objects/assembly_result.py`; `engine/domain/base_objects/agent_configuration/agent_configuration.py` |
| `runtime/profile/inputs.py` | `session_runtime/domain/operations/inputs/inputs_reader.py`, `session_runtime/application/selector/state_inputs.py`; `engine/domain/base_objects/profile/value_objects/input_needs.py` |
| `runtime/profile/runner.py` | `session_runtime/application/runtime/profile/profile_runner.py` |
| `runtime/state/expression_state.py` | `session_runtime/domain/base_objects/session_objects/flow_run/entities/expression_flow_state.py` |
| `runtime/state/flow_state.py` | `session_runtime/domain/base_objects/session_objects/flow_run/entities/flow_state.py` |
| `runtime/state/history.py` | `session_runtime/domain/base_objects/session_objects/session/entities/history.py` |
| `runtime/state/motion_state.py` | `session_runtime/domain/base_objects/session_objects/flow_run/entities/motion_flow_state.py` |
| `runtime/state/paused_run.py` | `session_runtime/domain/base_objects/session_objects/flow_run/entities/paused_run.py`, `flow_result.py` |
| `runtime/state/response_json.py` | `Response.to_dict` in `session_runtime/domain/base_objects/default_response/response.py` |
| `runtime/step/build.py` | `session_runtime/application/selector/step_builder.py`, `named_functions.py`, `session_runtime/application/runtime/steps/code/helpers/code_steps.py` |
| `runtime/step/catalog.py` | dropped (D2: no registry): `engine/domain/base_objects/agent_configuration/agent_configuration.py` holds the steps |
| `runtime/step/declared.py` | `session_runtime/application/selector/step_builder.py` (it holds the LLM step since T-11.3), `plain_input.py`, `plain_apply.py` |
| `runtime/step/functions.py` | `session_runtime/application/runtime/steps/helpers/named_functions.py` (the input and extra functions are in the same file since T-11.3) and `session_runtime/domain/operations/flow/` (the apply functions, T-11.2) |
| `runtime/step/library/common/answer_checker.py` | `session_runtime/application/runtime/steps/runtime_prompts/answer_checker_prompt.py` |
| `runtime/step/library/common/user_clarification.py` | `session_runtime/domain/operations/prompting/clarification_prompt.py` |
| `runtime/step/library/expression/gesture_builder.py` | `session_runtime/application/runtime/steps/code/gesture_builder.py`; `session_runtime/domain/operations/gesture/build_gesture.py` |
| `runtime/step/library/fast/tool_caller.py` | `session_runtime/application/runtime/steps/code/tool_caller.py`; `session_runtime/application/runtime/tools/direct_tool_call.py` |
| `runtime/step/library/movement/motion_validator.py` | `session_runtime/application/runtime/steps/code/motion_validator.py`; `session_runtime/domain/operations/movement/` |
| `runtime/step/library/special/action_executor.py` | `session_runtime/application/runtime/steps/code/action_executor.py` (with the readiness rule, the scheduling and the worker action, T-11.3), `action_results.py`, `action_asker.py`, `mcp_action.py`, `operator_attempts.py`, `tool_result_cleaner.py` |
| `runtime/step/metrics.py` | `session_runtime/application/runtime/metrics/message_metrics.py`, `log_llm_call.py`, `usage_report.py`, `reported_texts.py`; `session_runtime/domain/base_objects/session_objects/session/entities/session_metrics.py`, `engine/domain/operations/metrics/` |
| `runtime/step/model_selection.py` | `session_runtime/domain/operations/models/model_chooser.py`; `domain/operations/models/` |
| `runtime/step/registry.py` | dropped (D2): `session_runtime/application/runtime/steps/code/helpers/code_steps.py` and `named_functions.py` are tables of names |
| `runtime/step/runner.py` | `session_runtime/application/runtime/llm/step_caller.py`, `model_caller.py`, `request_builder.py`, `retrying_caller.py`, `fallback_caller.py`, `call_recorder.py`, `retry_wait.py` |
| `runtime/step/spec.py` | `engine/domain/base_objects/step/step.py`; `session_runtime/domain/base_objects/session_objects/flow_run/value_objects/runnable_step.py` |
| `runtime/step/system_prompt.py` | `session_runtime/application/runtime/llm/system_prompt_builder.py`, `current_date_text.py`; `session_runtime/domain/operations/prompting/build_system_prompt.py` |
| `service/message_flow_service.py` | `session_runtime/application/runtime/session/message_service.py`, `resolve_waiting_question.py`, `failure_answers.py` |
| `service/session_service.py` | `session_runtime/application/runtime/session/session_service.py`, `session_registry.py` |
| `service/user_session.py` | `session_runtime/domain/base_objects/session_objects/session/session.py`, `session_runtime/domain/base_objects/session_objects/user/user.py` |
| `support/clock.py` | `engine/application/ports/outbound/clock_port.py`, `engine/application/services/clock/current_date_text.py`; `engine/infrastructure/outbound/clock/system_clock.py` |
| `support/environment.py` | `engine/application/ports/outbound/resource_port.py`, `settings_port.py`; `engine/infrastructure/outbound/config/file_resources.py`, `environment_settings.py` |
| `support/expression_settings.py` | `engine/application/services/settings/agent_settings.py` |
| `support/llm/failure.py` | `session_runtime/domain/operations/failure/`; `session_runtime/application/runtime/messages/helpers/failure_answers.py` |
| `support/llm/prompt_overrides.py` | `engine/domain/base_objects/prompt/value_objects/prompt_override.py`; `engine/application/services/files/prompt_reader.py` |
| `support/llm/schemas.py` | `session_runtime/application/runtime/llm/schemas/schema_loader.py`, `answer_schema.py` |
| `support/tools/action_tree.py` | `session_runtime/application/runtime/steps/code/action_executor.py`; `session_runtime/domain/base_objects/default_response/action/` |
| `support/tools/direct_call.py` | `session_runtime/application/runtime/tools/direct_tool_call.py`; `session_runtime/domain/base_objects/session_objects/tool_call/value_objects/direct_call.py` |
| `support/tools/mcp_servers.py` | `session_runtime/application/runtime/tools/tool_servers.py`, `tool_scopes.py`; `scripts/tables/profile_tables.py` |
| `support/tools/scoped_tools.py` | `session_runtime/application/runtime/tools/scoped_tools.py` |

## `old/tests` (67 files)

| Old file | New place |
|---|---|
| `test_agent_behavior.py` | `tests/session_runtime/application/runtime/session/test_conversation_memory.py`, `tests/engine/infrastructure/outbound/system/`, `tests/engine/infrastructure/outbound/llm/shared/providers/test_routes.py`, `test_threads.py`, `tests/engine/infrastructure/outbound/llm/` |
| `test_anthropic_schema.py` | `tests/engine/infrastructure/outbound/llm/shared/schemas/test_anthropic_schema.py` |
| `test_assemble.py` | `tests/engine/domain/base_objects/mcp/`; `tests/scripts/test_check_agent.py` |
| `test_budget_table.py` | `tests/scripts/test_budget_table.py` |
| `test_clean_architecture.py` | `tests/architecture/test_clean_architecture.py`, `tests/architecture/application_guard/test_layers.py` |
| `test_config_source.py` | `tests/engine/infrastructure/outbound/config/test_file_config_source.py`, `tests/engine/domain/base_objects/mcp/` |
| `test_cost_estimate.py` | `tests/scripts/test_cost_estimate.py` |
| `test_direct_call.py` | `tests/engine/application/services/tools/`, `tests/engine/domain/base_objects/mcp/` |
| `test_duration_ms.py` | `tests/session_runtime/application/runtime/metrics/`, `tests/scripts/test_model_table_helpers.py` |
| `test_expression.py` | `tests/session_runtime/application/runtime/steps/`, `tests/session_runtime/application/runtime/profile/test_every_profile.py`, `tests/session_runtime/application/runtime/steps/test_prompt_rules.py` |
| `test_failures.py` | `tests/engine/infrastructure/outbound/system/`, `tests/session_runtime/application/runtime/session/test_message_service.py`, `tests/session_runtime/domain/operations/flow/` |
| `test_fallback.py` | `tests/engine/infrastructure/outbound/system/`, `tests/session_runtime/application/test_data_contracts.py` |
| `test_fast_flow.py` | `tests/session_runtime/application/runtime/profile/test_every_profile.py`, `test_fast_pause.py`, `tests/session_runtime/application/runtime/steps/code/` |
| `test_fast_module_is_generic.py` | `tests/session_runtime/application/runtime/steps/code/` |
| `test_fast_triage_profile.py` | `tests/session_runtime/application/runtime/profile/test_fast_pause.py`, `test_every_profile.py` |
| `test_flow_golden.py` | `tests/session_runtime/golden/test_flow_golden.py`, `test_golden_against_old.py` |
| `test_flow_objects.py` | `tests/engine/infrastructure/outbound/mcp/`, `tests/session_runtime/domain/base_objects/session_objects/flow_run/` (the debug tool it tested is not ported) |
| `test_flows.py` | `tests/engine/domain/base_objects/flow/test_flow.py` |
| `test_history.py` | `tests/session_runtime/domain/base_objects/session_objects/session/` |
| `test_http_addr.py` | `tests/client_connection/infrastructure/inbound/rest/helpers/test_http_address.py` |
| `test_llm_layout.py` | `tests/architecture/test_clean_architecture.py` |
| `test_mcp_availability.py` | `tests/engine/infrastructure/outbound/mcp/test_catalog.py` |
| `test_mcp_call_cap.py` | `tests/engine/application/services/settings/`, `tests/session_runtime/application/runtime/steps/code/` |
| `test_mcp_config.py` | `tests/engine/infrastructure/outbound/config/test_file_config_source.py`, `tests/engine/infrastructure/outbound/mcp/test_support.py` |
| `test_mcp_dynamics_flow.py` | `tests/session_runtime/application/runtime/profile/test_every_profile.py`, `test_tool_answer_is_data.py`, `tests/session_runtime/application/runtime/steps/test_prompt_wording.py`, `tests/engine/infrastructure/outbound/mcp/test_dynamics_contract.py` |
| `test_mcp_job_follow_up.py` | `tests/engine/infrastructure/outbound/mcp/test_job_follow_up.py` |
| `test_mcp_job_protocol.py` | `tests/engine/infrastructure/outbound/mcp/test_job_protocol.py` |
| `test_mcp_job_protocols.py` | `tests/engine/infrastructure/outbound/mcp/test_job_protocols.py` |
| `test_mcp_masking.py` | `tests/engine/infrastructure/outbound/mcp/test_support.py` |
| `test_mcp_server_and_results.py` | `tests/engine/infrastructure/outbound/mcp/test_support.py` |
| `test_mcp_sse_integration.py` | `tests/engine/infrastructure/outbound/mcp/test_manager_and_servers.py` |
| `test_mcp_step_retry.py` | `tests/session_runtime/application/runtime/steps/code/`, `tests/engine/application/services/tools/` |
| `test_mcp_streamable_http_integration.py` | `tests/engine/infrastructure/outbound/mcp/test_manager_and_servers.py`, `test_executor.py` |
| `test_metrics_and_hash.py` | `tests/session_runtime/application/runtime/metrics/`, `tests/engine/domain/base_objects/mcp/`, `tests/engine/infrastructure/outbound/usage/` |
| `test_model_config.py` | `tests/session_runtime/application/test_data_contracts.py`, `tests/engine/infrastructure/outbound/system/`, `tests/scripts/test_model_table_helpers.py` |
| `test_motion_flow.py` | `tests/session_runtime/application/runtime/steps/code/test_motion_validator.py`, `tests/session_runtime/application/runtime/profile/test_every_profile.py` |
| `test_orchestration_layout.py` | `tests/architecture/application_guard/test_layers.py`, `test_shape.py`, `test_purity.py` |
| `test_parallel_actions.py` | `tests/session_runtime/application/runtime/steps/code/`, `tests/engine/infrastructure/outbound/usage/test_langfuse_metadata.py` |
| `test_phase_structure.py` | `tests/engine/domain/base_objects/step/`, `tests/session_runtime/application/runtime/steps/code/` |
| `test_plug_and_play.py` | `tests/session_runtime/application/runtime/profile/test_plug_and_play.py` |
| `test_profile_api.py` | `tests/session_runtime/application/runtime/session/`, `tests/engine/infrastructure/outbound/llm/shared/providers/test_routes.py` |
| `test_profile_own_steps.py` | `tests/session_runtime/application/runtime/profile/test_every_profile.py`, `test_fast_pause.py` |
| `test_profile_tools.py` | `tests/scripts/test_profile_tables.py`, `tests/engine/application/services/tools/` |
| `test_profiles.py` | `tests/session_runtime/application/runtime/profile/test_every_profile.py`, `tests/session_runtime/domain/base_objects/session_objects/profile_access/` |
| `test_profiles_mock.py` | `tests/session_runtime/application/runtime/profile/test_every_profile.py` |
| `test_prompt_overrides.py` | `tests/session_runtime/application/runtime/steps/test_prompt_rules.py`, `tests/engine/infrastructure/outbound/system/` |
| `test_read_only_tools.py` | `tests/session_runtime/application/runtime/steps/code/`, `tests/engine/domain/base_objects/mcp/` |
| `test_resume.py` | `tests/engine/infrastructure/outbound/mcp/`, `tests/session_runtime/application/runtime/session/test_conversation_memory.py` |
| `test_router.py` | `tests/session_runtime/golden/scenarios.py`, `tests/session_runtime/application/runtime/steps/test_prompt_rules.py` (the router is gone) |
| `test_schema_tree.py` | `tests/scripts/test_schema_tree.py`, `tests/session_runtime/application/test_data_contracts.py` |
| `test_session_fastapi.py` | `tests/engine/infrastructure/outbound/llm/shared/providers/test_routes.py` |
| `test_step_declarations.py` | `tests/engine/domain/base_objects/step/`, `tests/session_runtime/application/runtime/profile/test_plug_and_play.py` |
| `test_strip_markup.py` | `tests/session_runtime/domain/base_objects/default_response/` |
| `test_tool_parameters_as_text.py` | `tests/engine/infrastructure/outbound/llm/shared/schemas/test_anthropic_schema.py`, `tests/session_runtime/domain/base_objects/default_response/` |
| `test_tool_scoping.py` | `tests/engine/application/services/tools/`, `tests/engine/infrastructure/outbound/mcp/test_executor.py` |
| `test_tracing.py` | `tests/composition_root/test_tracing.py` |
| `test_units.py` | `tests/engine/infrastructure/outbound/llm/test_provider_models.py`, `tests/session_runtime/application/test_data_contracts.py`, `tests/architecture/domain_guard/` |
| `test_usage_report.py` | `tests/engine/infrastructure/outbound/usage/test_langfuse.py`, `tests/session_runtime/application/runtime/metrics/` |
| `brain_chain.py` | `tests/session_runtime/golden/scenarios.py` and `golden_run.py` (the client's chain) |
| `budget_table.py` | `scripts/tables/budget_table.py` |
| `conftest.py` | `tests/conftest.py` |
| `cost_estimate.py` | `scripts/tables/cost_estimate.py` |
| `flow_files.py` | replaced by `Flow.from_dict` (`engine/domain/base_objects/flow/flow.py`) |
| `flow_trace.py` | not ported: the debug tool is replaced by `docs/operations/debugging-the-flow.md` |
| `model_table.py` | `scripts/tables/model_table.py` |
| `profile_tables.py` | `scripts/tables/profile_tables.py` |
| `step_specs.py` | replaced by `session_runtime/application/selector/step_builder.py` |
