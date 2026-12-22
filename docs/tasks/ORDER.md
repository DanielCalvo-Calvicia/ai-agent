# Task order

The order in which the tasks must be done, with the state of each one and the date its file was last updated. It follows the execution protocol of the [tasks README](README.md) (section 2): the first task that is `todo` and whose dependencies are `done`.

**Keep this file true:** every change to a task (a status, a dependency, a new task, an order change) updates this table, the board of the [tasks README](README.md) section 5 and the task file itself.

## States

| State | Meaning |
|---|---|
| Done | Implemented and verified (or, for a decision, taken and recorded) |
| In progress | Some of its subtasks are done and some are not |
| Todo | Ready to start when its dependencies are done |
| Awaiting user | A decision needs an answer; it stops the chain |
| Blocked | Waits for another task or for a decision |
| Cancelled | Not going to be done; its file stays as a record (an ID is never reused) |

Written on 2026-10-27.

## A. T-01 Use the dynamics_microservice MCP tools

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 1 | [T-01](T-01_dynamics-mcp/T-01_dynamics-mcp.md) | Use the dynamics_microservice MCP tools (epic) | epic | Done | T-01.9 ran on 2026-10-29; its open findings are in its notes | — | 2026-10-28 |
| 2 | [T-01.1](T-01_dynamics-mcp/T-01.1_decisions.md) | Decisions | decision | Done | decided in Q01 and Q02 (2026-10-27) | — | 2026-10-27 |
| 3 | [T-01.2](T-01_dynamics-mcp/T-01.2_streamable-http-transport.md) | Streamable HTTP transport in the MCP client | code | Done | built 2026-10-27, closed 2026-10-28 | — | 2026-10-28 |
| 4 | [T-01.4](T-01_dynamics-mcp/T-01.4_mcp-timeouts.md) | Timeouts and retries that fit a slow query | code | Done | built 2026-10-27, closed 2026-10-28 | T-01.2 | 2026-10-28 |
| 5 | [T-01.3](T-01_dynamics-mcp/T-01.3_server-config-and-settings.md) | Server config and settings | code | Done | built 2026-10-27, closed 2026-10-28 | T-01.2 | 2026-10-28 |
| 6 | [T-01.10](T-01_dynamics-mcp/T-01.10_server-availability.md) | Server availability: hide, cache, check, log | code | Done | built 2026-10-27, closed 2026-10-28 | T-01.2, T-01.3 | 2026-10-28 |
| 7 | [T-01.11](T-01_dynamics-mcp/T-01.11_tool-call-cap.md) | Cap of MCP tool calls per message | code | Done | built 2026-10-27, closed 2026-10-28 | T-01.2 | 2026-10-28 |
| 8 | [T-01.12](T-01_dynamics-mcp/T-01.12_tool-call-metrics.md) | Tool call metrics | code | Done | built 2026-10-27, closed 2026-10-28 | T-01.2, T-01.4 | 2026-10-28 |
| 9 | [T-01.5](T-01_dynamics-mcp/T-01.5_capabilities-and-triage-prompts.md) | Tell the agent it has Business Central data | code | Done | built 2026-10-27, closed 2026-10-28 | T-01.3 | 2026-10-28 |
| 10 | [T-01.6](T-01_dynamics-mcp/T-01.6_planner-guidance-and-jobs.md) | Planner: guidance, jobs and answers | code | Done | built 2026-10-27, closed 2026-10-28 | T-01.5, T-01.10, T-01.11 | 2026-10-28 |
| 11 | [T-01.7](T-01_dynamics-mcp/T-01.7_verification.md) | Verification with scripted LLMs | test | Done | built 2026-10-27, closed 2026-10-28 | T-01.2 to T-01.6, T-01.10 to T-01.12 | 2026-10-28 |
| 12 | [T-01.8](T-01_dynamics-mcp/T-01.8_documentation.md) | Documentation and ADR | docs | Done | built 2026-10-27, closed 2026-10-28 | T-01.2 to T-01.6, T-01.10 to T-01.12 | 2026-10-28 |
| 13 | [T-01.9](T-01_dynamics-mcp/T-01.9_first-real-run.md) | First real run | manual | Done | run on 2026-10-29: real data, speakable replies in the user's language, personal data masked; the open findings are limits of the Go service or not scheduled | T-01.7, T-01.8 | 2026-10-28 |

## B. T-02 Model catalog refresh

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 14 | [T-02](T-02_model-catalog-refresh/T-02_model-catalog-refresh.md) | Model catalog refresh: no GitHub Models, Google free tier by default (epic) | epic | Done | all subtasks done; closed by the maintainer on 2026-10-30 (two exit criteria reworded in its closing note) | — | 2026-10-28 |
| 15 | [T-02.1](T-02_model-catalog-refresh/T-02.1_decisions.md) | Decisions | decision | Done | decided in PR-004 section 8 (2026-10-27) | — | 2026-10-27 |
| 16 | [T-02.2](T-02_model-catalog-refresh/T-02.2_profile-google-free.md) | Profile `google_free` | code | Done | verified with the suite | T-02.1 | 2026-10-28 |
| 17 | [T-02.3](T-02_model-catalog-refresh/T-02.3_confirm-ids.md) | Confirm the ids with the real key | manual | Done | run on 2026-10-28: 4 free-tier Google ids answered, `gemini-3.8-flash` 503, `gemini-2.5-*` 404; the paid-only Google ids dropped; the six Anthropic ids answered | T-02.1 | 2026-10-28 |
| 18 | [T-02.4](T-02_model-catalog-refresh/T-02.4_catalog.md) | Catalog | code | Done | the suite found and fixed one bug | T-02.1, T-02.3 | 2026-10-28 |
| 19 | [T-02.5](T-02_model-catalog-refresh/T-02.5_defaults-and-routing.md) | Defaults and routing | code | Done | verified with the suite | T-02.4 | 2026-10-28 |
| 20 | [T-02.6](T-02_model-catalog-refresh/T-02.6_prices-ratings-tokens.md) | Prices, ratings and token files | code | Done | verified with the suite | T-02.1, T-02.3, T-02.4 | 2026-10-28 |
| 21 | [T-02.7](T-02_model-catalog-refresh/T-02.7_tests-and-golden.md) | Tests and golden file | test | Done | golden regenerated; 890 passed, 3 known CRLF failures | T-02.4, T-02.5, T-02.6 | 2026-10-28 |
| 22 | [T-02.8](T-02_model-catalog-refresh/T-02.8_generated-documents.md) | Generated documents | docs | Done | regenerated; `proven` active | T-02.2, T-02.6, T-02.7 | 2026-10-28 |
| 23 | [T-02.9](T-02_model-catalog-refresh/T-02.9_documentation.md) | Documentation and ADR | docs | Done | ADR-012 written; PR-004 renamed | T-02.4 to T-02.8 | 2026-10-28 |
| 24 | [T-02.10](T-02_model-catalog-refresh/T-02.10_first-real-run.md) | First real run (on Claude since 2026-10-28) | manual | Done | the three messages ran on `claude_haiku` and `claude_mixed` (T-03.6); the Google runs stay in the notes | T-02.7, T-02.9 | 2026-10-28 |

## C. T-03 Claude as a provider

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 25 | [T-03](T-03_claude-provider/T-03_claude-provider.md) | Claude as a provider (epic) | epic | Done | all subtasks done; closed by the maintainer on 2026-10-30 | T-02 | 2026-10-28 |
| 26 | [T-03.1](T-03_claude-provider/T-03.1_decisions.md) | Decisions | decision | Done | in the conversation of 2026-10-28 | — | 2026-10-28 |
| 27 | [T-03.2](T-03_claude-provider/T-03.2_sanitizer-and-wiring.md) | The schema sanitizer and its wiring | code | Done | `anthropic_schema.py`, `vercel.py` | T-03.1 | 2026-10-28 |
| 28 | [T-03.3](T-03_claude-provider/T-03.3_tests.md) | Tests of the sanitizer and the wiring | test | Done | 23 tests | T-03.2 | 2026-10-28 |
| 29 | [T-03.4](T-03_claude-provider/T-03.4_profile-and-price-notes.md) | The profile, the Claude notes in the price file and the generated tables | code | Done | `claude_haiku`, not active | T-03.2 | 2026-10-28 |
| 30 | [T-03.5](T-03_claude-provider/T-03.5_documentation.md) | Documentation and ADR-013 | docs | Done | ADR-013 | T-03.2 to T-03.4 | 2026-10-28 |
| 31 | [T-03.6](T-03_claude-provider/T-03.6_first-real-run-on-claude.md) | First real run on Claude | manual | Done | all four kinds of message correct on Claude; six greetings on `claude_haiku` all right; closed 2026-10-30 | T-03.2 to T-03.5 | 2026-10-28 |
| 32 | [T-03.7](T-03_claude-provider/T-03.7_prices-of-the-other-claude-ids.md) | Prices of the other Claude ids | code | Done | the three ids priced from Anthropic's page of 2026-10-29 | T-03.4 | 2026-10-29 |

## D. T-04 A model out of capacity does not stop the message

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 33 | [T-04](T-04_llm-resilience/T-04_llm-resilience.md) | A model out of capacity does not stop the message (epic) | epic | Done | not provoked with a real 503 | T-02 | 2026-10-29 |
| 34 | [T-04.1](T-04_llm-resilience/T-04.1_decisions.md) | Decisions | decision | Done | taken by the assistant, the maintainer asked for the feature | — | 2026-10-29 |
| 35 | [T-04.2](T-04_llm-resilience/T-04.2_wait-and-fallback.md) | Wait, fallback models and the runner | code | Done | `failure.py`, `model_selection.py`, `phase_runner.py` | T-04.1 | 2026-10-29 |
| 36 | [T-04.3](T-04_llm-resilience/T-04.3_tests-and-documentation.md) | Tests and documentation | test | Done | 30 tests, ADR-014 | T-04.2 | 2026-10-29 |

## E. T-05 Structure: profiles, flows and steps (added 2026-11-02)

The order follows the stages of [PR-005](../proposals/PR-005-flows-steps-profiles.md) section 11; one pull request per stage (S1: T-05.2 and T-05.3; S2: T-05.4 to T-05.11; S3: T-05.12; S4: T-05.13; S5: T-05.14; S6: T-05.15; S7: T-05.16 and T-05.17).

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 37 | [T-05](T-05_profiles-flows-steps/T-05_profiles-flows-steps.md) | Structure: profiles, flows and steps (epic) | epic | Done | T-05.1 to T-05.18 done (2026-11-04) | — | 2026-11-02 |
| 38 | [T-05.1](T-05_profiles-flows-steps/T-05.1_decisions.md) | Decisions | decision | Done | Q05 to Q09, PR-005, ADR-015 | — | 2026-11-02 |
| 39 | [T-05.2](T-05_profiles-flows-steps/T-05.2_step-registry.md) | Step registry | code | Done | S1; 1003 passed, golden untouched | T-05.1 | 2026-11-02 |
| 40 | [T-05.3](T-05_profiles-flows-steps/T-05.3_folder-layout.md) | Folder layout | code | Done | S1; 1004 passed, golden untouched | T-05.2 | 2026-11-02 |
| 41 | [T-05.4](T-05_profiles-flows-steps/T-05.4_config-source.md) | Config source port and file loader | code | Done | S2; 1027 passed; a bad file goes to `errors`, not an exception | T-05.3 | 2026-11-02 |
| 42 | [T-05.5](T-05_profiles-flows-steps/T-05.5_model-sets-and-resolution.md) | Model sets, profile files and model resolution | code | Done | S2; 1034 passed; the model environment variables are gone | T-05.2, T-05.4 | 2026-11-02 |
| 43 | [T-05.6](T-05_profiles-flows-steps/T-05.6_assemble.md) | assemble() and its checks | code | Done | S2; 1099 passed | T-05.2, T-05.4, T-05.5 | 2026-11-02 |
| 44 | [T-05.7](T-05_profiles-flows-steps/T-05.7_profiles-of-todays-flows.md) | The profiles of today's flows | code | Done | S2; 1137 passed; the service stops routing and runs `default` until T-05.9 | T-05.5, T-05.6 | 2026-11-02 |
| 45 | [T-05.8](T-05_profiles-flows-steps/T-05.8_session-responses.md) | Session list of Response | code | Done | S2; 1161 passed; the prompts and the golden file are unchanged | T-05.3 | 2026-11-02 |
| 46 | [T-05.9](T-05_profiles-flows-steps/T-05.9_api.md) | API: profile, token, inputs, return, pause_id | code | Done | S2; 1212 passed; a request with none of the new fields gets today's answer | T-05.6, T-05.7, T-05.8 | 2026-11-02 |
| 47 | [T-05.10](T-05_profiles-flows-steps/T-05.10_tests-and-golden.md) | Tests and golden of the profiles | test | Done | S2; 1245 passed; the 14 old golden blocks are unchanged, five profile blocks added | T-05.7 to T-05.9 | 2026-11-02 |
| 48 | [T-05.11](T-05_profiles-flows-steps/T-05.11_first-real-run.md) | First real run: the `special` profile | manual | Done | S2; real run passed 2026-11-03 (8 calls, 41,513 tokens, Dynamics up); log of the LLM calls without profile fields waits for T-05.15 | T-05.10 | 2026-11-02 |
| 49 | [T-05.12](T-05_profiles-flows-steps/T-05.12_flows-as-json.md) | Flows as JSON | code | Done | S3; golden byte-identical; the files keep the old flow names | T-05.10 | 2026-11-02 |
| 50 | [T-05.13](T-05_profiles-flows-steps/T-05.13_tool-scoping.md) | Tool scoping | code | Done | S4; scope per step, the executor refuses what is outside | T-05.12 | 2026-11-02 |
| 51 | [T-05.14](T-05_profiles-flows-steps/T-05.14_prompts-per-profile.md) | Prompts per profile | code | Done | S5; no profile uses an override yet | T-05.12 | 2026-11-02 |
| 52 | [T-05.15](T-05_profiles-flows-steps/T-05.15_metrics-and-hash.md) | Metrics, profile hash and reserved data fields | code | Done | S6; the log of every LLM call carries the run | T-05.12 | 2026-11-02 |
| 53 | [T-05.16](T-05_profiles-flows-steps/T-05.16_steps-as-json.md) | Steps as JSON declarations | code | Done | S7; ten LLM steps are declarations, golden byte-identical | T-05.12 | 2026-11-02 |
| 54 | [T-05.17](T-05_profiles-flows-steps/T-05.17_commands-and-tables.md) | Commands and generated tables | code | Done | S7; `--explain`, `run_profile.py`, `model_tables.py`, `docs/models/profiles.md` | T-05.15, T-05.16 | 2026-11-02 |
| 55 | [T-05.18](T-05_profiles-flows-steps/T-05.18_documentation.md) | Documentation and ADR-015 | docs | Done | closes the epic; the audit of every document | T-05.13 to T-05.17 | 2026-11-02 |

## F. T-06 Redesign (added 2026-11-02)

Starts only after T-05 is done and the maintainer has written the specification of T-06.1.

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 56 | [T-06](T-06_redesign/T-06_redesign.md) | Redesign: the new flows, steps, prompts and profiles (epic) | epic | Awaiting user | the maintainer reads the prompts and ticks the points | T-05 | 2026-11-02 |
| 57 | [T-06.1](T-06_redesign/T-06.1_specification.md) | Specification of the new flows | decision | Done | table accepted 2026-11-04 | T-05 | 2026-11-02 |
| 58 | [T-06.2](T-06_redesign/T-06.2_message-set.md) | The fixed set of messages | test | Done | mock only; no real run yet | T-05.17 | 2026-11-02 |
| 59 | [T-06.3](T-06_redesign/T-06.3_new-steps.md) | New steps | code | Done | no new step needed | T-06.1, T-05.16 | 2026-11-02 |
| 60 | [T-06.4](T-06_redesign/T-06.4_refine-prompts.md) | Refine the prompts, one step at a time | code | In progress | 6 changes made; the maintainer reads the prompts | T-06.1, T-06.2, T-05.14 | 2026-11-02 |
| 61 | [T-06.5](T-06_redesign/T-06.5_new-flows-and-profiles.md) | The new flows and profiles | code | Done | no new flow or profile needed | T-06.1, T-06.3, T-06.4 | 2026-11-02 |
| 62 | [T-06.6](T-06_redesign/T-06.6_real-run-and-comparison.md) | Real run and comparison | manual | Awaiting user | runs done; the maintainer ticks the points | T-06.5 | 2026-11-02 |
| 63 | [T-06.7](T-06_redesign/T-06.7_documentation.md) | Documentation | docs | Done | the final read is the maintainer's | T-06.6 | 2026-11-02 |
| 64 | [T-06.8](T-06_redesign/T-06.8_runtime-folder-layout.md) | Runtime folder layout | code | Done | ADR-016; 1379 tests, golden untouched | T-06.7 | 2026-11-09 |

## G. T-07 The follow-up of an MCP job is code, chosen per server (added 2026-11-11)

Plan and reasons: [ADR-018](../decisions/ADR-018-mcp-job-follow-up-per-server.md) (accepted 2026-11-11, answers of [Q10](../setup/questionnaires/Q10_mcp-job-follow-up.md)). T-07.3 to T-07.7 are done (2026-11-11). T-07.10 (the shipment tools) is done too. Every task is done (T-07.9 with a gap: no job occurred). The epic waits for the maintainer: see the open points of T-07.9. T-07.2 (the contract) is in progress: the Go session's answer is still to come, the contract itself is read from its repository.

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 65 | [T-07](T-07_mcp-job-follow-up/T-07_mcp-job-follow-up.md) | The follow-up of an MCP job is code, chosen per server (epic) | epic | Awaiting user | every task done; closing it is the maintainer's call (no real job seen) | T-01 | 2026-11-11 |
| 66 | [T-07.1](T-07_mcp-job-follow-up/T-07.1_decisions.md) | Decisions | decision | Done | Q10: defaults, except all or nothing for two jobs and the shipment tools in the epic | — | 2026-11-11 |
| 67 | [T-07.2](T-07_mcp-job-follow-up/T-07.2_dynamics-contract.md) | Ask the Dynamics service for its contract | manual | Done | the Dynamics session answered on 2026-11-11 (its answer in the task notes) | — | 2026-11-11 |
| 68 | [T-07.3](T-07_mcp-job-follow-up/T-07.3_protocol-interface.md) | The protocol interface, `none` and the `job_protocol` field | code | Done | no change in behaviour; 1410 passed, golden untouched | T-07.1 | 2026-11-11 |
| 69 | [T-07.4](T-07_mcp-job-follow-up/T-07.4_follow-up-engine.md) | The follow-up engine | code | Done | reads, budget, one job per table (all or nothing), cancel; 1428 passed | T-07.3 | 2026-11-11 |
| 70 | [T-07.5](T-07_mcp-job-follow-up/T-07.5_dynamics-protocols.md) | The protocols `dynamics_pending` and `dynamics_v1` | code | Done | the two shapes seen; the server file declares `dynamics_pending`; 1472 passed | T-07.4 | 2026-11-11 |
| 71 | [T-07.6](T-07_mcp-job-follow-up/T-07.6_operator-prompt.md) | The operator prompt without job rules | code | Done | golden changed on purpose (only the phase 5 prompt, 5 calls); 1472 passed | T-07.5 | 2026-11-11 |
| 72 | [T-07.7](T-07_mcp-job-follow-up/T-07.7_tests.md) | Tests with a fake server per protocol | test | Done | the scenarios through the flow and the fixtures; 1482 passed | T-07.5 | 2026-11-11 |
| 73 | [T-07.8](T-07_mcp-job-follow-up/T-07.8_documentation.md) | Documentation | docs | Done | ADR-018 says what was built; the documents true; markdown lint not run locally | T-07.6, T-07.7, T-07.10 | 2026-11-11 |
| 74 | [T-07.9](T-07_mcp-job-follow-up/T-07.9_first-real-run.md) | First real run | manual | Done | real run on 2026-11-11, orders and shipments right; no job occurred (the follow-up was not exercised against the real service); `.env` points at an old service | T-07.8, T-07.2 | 2026-11-11 |
| 75 | [T-07.10](T-07_mcp-job-follow-up/T-07.10_shipment-tools.md) | Offer the shipment tools | code | Done | added after Q10-11; the answers were read from `local-dynamics`; 1493 passed, golden changed on purpose (capabilities) | T-07.5 | 2026-11-11 |
| 76 | [T-07.11](T-07_mcp-job-follow-up/T-07.11_recall-tools.md) | Tools that are called again, not read as a job | code | Done | the shipment tools are composed: their job is called again, never read; 1502 passed | T-07.4, T-07.5, T-07.10 | 2026-11-11 |

## H. T-08 A fast tool path as a common module (added 2026-11-11)

Plan and reasons: [ADR-019](../decisions/ADR-019-fast-tool-path.md) (proposed). T-08.1 is done (Q11 answered); T-08.2, T-08.3, T-08.4 and T-08.10 are done; T-08.5 is done too; T-08.6 is done; T-08.11 is done too; T-08.7, T-08.8 and T-08.9 are done; the epic is closed except for the maintainer's reading of the reports and the open points of T-08.9 (the fast flow and its profile).

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 77 | [T-08](T-08_fast-tool-path/T-08_fast-tool-path.md) | A fast tool path as a common module; profiles choose its MCP servers and steps (epic) | epic | In progress | T-08.1 done, ADR-019 accepted; nothing built; the target is 20 s at most | T-07 | 2026-11-11 |
| 78 | [T-08.1](T-08_fast-tool-path/T-08.1_decisions.md) | Decisions | decision | Done | Q11: defaults, except two profiles (`dynamics_fast`, `dynamics_fast_triage`) and a profile's own steps | — | 2026-11-11 |
| 79 | [T-08.2](T-08_fast-tool-path/T-08.2_duration-ms.md) | `duration_ms` in the LLM call record | code | Done | `duration_ms` in the record, the log and the report; the real "before" still to measure (ask first) | — | 2026-11-11 |
| 80 | [T-08.3](T-08_fast-tool-path/T-08.3_direct-tool-call.md) | The direct tool call and the executor | code | Done | the direct call, also in the executor of `special` and `dynamics`; 1551 passed; golden untouched; measured: 39 s to 23 s (median of 3); Claude's strict schema forced `parameters` to `{}`: fixed | T-08.2 | 2026-11-11 |
| 81 | [T-08.4](T-08_fast-tool-path/T-08.4_read-only-tools.md) | Read-only tools | code | Done | `readOnlyHint` into `ToolDefinition`; the check is at run time; `cancel_job` is the one tool of Dynamics that is not read-only; 1563 passed | T-08.1 | 2026-11-11 |
| 82 | [T-08.5](T-08_fast-tool-path/T-08.5_fast-flow-and-profile.md) | The fast flow, its steps and the profile | code | Done | the flow `fast`, three steps, the profile `dynamics_fast` | T-08.3, T-08.4 | 2026-11-11 |
| 83 | [T-08.6](T-08_fast-tool-path/T-08.6_tests-and-golden.md) | Tests and the golden file | test | Done | scripted tests, the module has no server name, the golden file | T-08.5 | 2026-11-11 |
| 84 | [T-08.7](T-08_fast-tool-path/T-08.7_tuning-on-real-models.md) | Tuning on the real models | manual | Done | real models, ask first, one change at a time | T-08.6 | 2026-11-11 |
| 85 | [T-08.8](T-08_fast-tool-path/T-08.8_documentation.md) | Documentation | docs | Done | ADR-019 says what was built; the documents true | T-08.7, T-08.11 | 2026-11-11 |
| 86 | [T-08.9](T-08_fast-tool-path/T-08.9_first-real-run.md) | First real run of the profile | manual | Done | real run of the fixed messages, compared with `dynamics`; ask first | T-08.8 | 2026-11-11 |
| 87 | [T-08.10](T-08_fast-tool-path/T-08.10_profile-own-steps.md) | A profile's own steps run | code | Done | a profile's own steps run like a flow file with the same steps; 1580 passed | T-08.1 | 2026-11-11 |
| 88 | [T-08.11](T-08_fast-tool-path/T-08.11_triage-profile.md) | The profile with the triage (`dynamics_fast_triage`) | code | Done | for a client that sends only the message; its own steps | T-08.5, T-08.10 | 2026-11-11 |

## I. T-09 The domain layer as base objects (added 2026-11-16)

Plan and reasons: [ADR-020](../decisions/ADR-020-domain-base-objects.md) (accepted 2026-11-16); the layout is [domain-layout.md](T-09_domain-base-objects/domain-layout.md). Branch `feature_full_reorganitzation`. The code was moved to `old/` and the domain is written from scratch.

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 89 | [T-09](T-09_domain-base-objects/T-09_domain-base-objects.md) | The domain layer as base objects, written from scratch (epic) | epic | Done | the domain is written (218 modules, 1972 tests, `docs/architecture/domain.md`); the rest of the code is in `old/` until T-10; branch `feature_full_reorganitzation`, pull request not opened | — | 2026-11-17 |
| 90 | [T-09.1](T-09_domain-base-objects/T-09.1_decisions.md) | Decisions | decision | Done | Q12 answered 2026-11-16; four answers not the default | — | 2026-11-16 |
| 91 | [T-09.13](T-09_domain-base-objects/T-09.13_fresh-start-preparation.md) | Fresh-start preparation | code | Done | three commits (T-08.4 edits, the move to `old/`, `tests/` to `old/tests/` and the new skeleton) | T-09.1 | 2026-11-16 |
| 92 | [T-09.2](T-09_domain-base-objects/T-09.2_layer-and-shape-test.md) | The guard tests (layers, shape, schema, purity) | test | Done | 128 tests in 4 files, about 1 s; rules run on an in-memory tree; each rule also proved on a synthetic domain | T-09.13 | 2026-11-16 |
| 93 | [T-09.3](T-09_domain-base-objects/T-09.3_foundation-layers.md) | `_shared`, `user`, `llm/_shared`, `prompt`, `movement` | code | Done | `_shared`, `user`, `llm/_shared`, `prompt`, `movement`: 34 modules, 281 new tests; the schema range of `confidence` was already in the schema (docs corrected) | T-09.2 | 2026-11-16 |
| 94 | [T-09.4](T-09_domain-base-objects/T-09.4_llm-request-response.md) | `llm/request` and `llm/response` | code | Done | `llm/request` and `llm/response`: 481 new tests, conformance with the real schema; 8 rules stricter than the old code listed in its notes | T-09.3 | 2026-11-16 |
| 95 | [T-09.5](T-09_domain-base-objects/T-09.5_model-set-and-mcp.md) | `model_set` and `mcp` | code | Done | `model_set` and `mcp`: 11 model sets, 20 prices and 4 servers load as a contract; 230 new tests; a text-split-into-letters bug found and fixed (also in T-09.3 and T-09.4 code) | T-09.4 | 2026-11-16 |
| 96 | [T-09.6](T-09_domain-base-objects/T-09.6_step-and-flow.md) | `step` and `flow` | code | Done | `Step` and `Flow` as declarations: 16 step files and 6 flow files load and round-trip; `FlowState` is data, its rules are 9 helper files; 276 new tests | T-09.5 | 2026-11-17 |
| 97 | [T-09.7](T-09_domain-base-objects/T-09.7_profile-and-agent.md) | `profile` and `agent_configuration` | code | Done | `Profile` (flow name or own steps), access decision, input checks, profile hash equal to the old algorithm, `AgentConfiguration`; the nine real profiles round-trip; 236 new tests; a trailing-newline regex bug found and fixed | T-09.6 | 2026-11-17 |
| 98 | [T-09.8](T-09_domain-base-objects/T-09.8_session.md) | `session` | code | Done | `Session`, `History`, `Pause`, `resolve_pause` with the five cases of the old `_question`; `SessionMetrics` as data; 56 new tests | T-09.3, T-09.7 | 2026-11-17 |
| 99 | [T-09.9](T-09_domain-base-objects/T-09.9_operations.md) | `operations` | code | Done | 20 modules: gesture, movement, failure, models, prompting, metrics, assembly checks that return an `AssemblyReport`; the real files pass every check; 231 new tests; `check_response_schema` stays a test tool | T-09.6, T-09.7, T-09.8 | 2026-11-17 |
| 100 | [T-09.11](T-09_domain-base-objects/T-09.11_documentation.md) | Documentation and ADR | docs | Done | `docs/architecture/domain.md` made from the real files; ADR-020 says what was built; the old paths carry `old/` | T-09.9 | 2026-11-17 |
| 101 | [T-09.12](T-09_domain-base-objects/T-09.12_verification.md) | Verification | test | Done | the 67 old test files inventoried; data contract over the real files and the schema; 41 tests for the rules stricter than the old code; 1972 tests pass | T-09.9, T-09.11 | 2026-11-17 |
| 102 | [T-09.10](T-09_domain-base-objects/T-09.10_remove-shims.md) | Remove the shims | code | Cancelled | no shims exist (the code is in `old/`); the ID is not reused | — | 2026-11-16 |

## J. T-10 The application layer, infrastructure and composition root (added 2026-11-18)

Plan: [ADR-021](../decisions/ADR-021-application-layer.md) (accepted); the tree is [application-layout.md](T-10_application-layer/application-layout.md). Same branch, no pull and no push. No real run until the maintainer asks.

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 103 | [T-10](T-10_application-layer/T-10_application-layer.md) | The application layer (epic) | epic | Planned | 20 tasks written | T-09 | 2026-11-18 |
| 104 | [T-10.1](T-10_application-layer/T-10.1_decisions.md) | Decisions | decision | Done | size S | T-09 | 2026-11-18 |
| 105 | [T-10.20](T-10_application-layer/T-10.20_domain-additions.md) | Domain additions (requests R1 to R6) | code | Done | 24 new tests, 1992 in tests/domain | T-10.1 | 2026-11-18 |
| 106 | [T-10.2](T-10_application-layer/T-10.2_guard-tests.md) | The guard tests and the empty skeleton | test | Done | 158 new tests, 27 empty packages | T-10.1 | 2026-11-18 |
| 107 | [T-10.3](T-10_application-layer/T-10.3_dtos-ports-settings.md) | L0 to L2: `dtos`, `ports`, `settings`, `messages`, `mappers` | code | Done | 105 new tests, 10 fakes | T-10.2, T-10.20 | 2026-11-18 |
| 108 | [T-10.4](T-10_application-layer/T-10.4_tools-and-metrics.md) | L3: `tools` and `metrics` | code | Done | 79 new tests, 12 files | T-10.3 | 2026-11-18 |
| 109 | [T-10.5](T-10_application-layer/T-10.5_llm-call.md) | L4: `llm_call` | code | Done | 103 new tests, 13 files | T-10.4 | 2026-11-18 |
| 110 | [T-10.6](T-10_application-layer/T-10.6_llm-steps.md) | L5 part 1: `steps` that call a model | code | Done | 88 new tests, 19 files | T-10.5 | 2026-11-18 |
| 111 | [T-10.7](T-10_application-layer/T-10.7_code-steps.md) | L5 part 2: `steps/code` | code | Done | 103 new tests, 14 files | T-10.6 | 2026-11-18 |
| 112 | [T-10.8](T-10_application-layer/T-10.8_flow-run.md) | L6: `flow_run` | code | Done | 74 new tests, 8 files | T-10.7 | 2026-11-18 |
| 113 | [T-10.9](T-10_application-layer/T-10.9_assembly.md) | L6: `assembly` | code | Done | 89 new tests, 11 files | T-10.6 | 2026-11-18 |
| 114 | [T-10.10](T-10_application-layer/T-10.10_profile-run.md) | L7: `profile_run` | code | Done | 34 new tests, 2 files | T-10.8 | 2026-11-18 |
| 115 | [T-10.11](T-10_application-layer/T-10.11_service.md) | L8: `service` and `inspection` | code | Done | 85 new tests, 9 files | T-10.10, T-10.9 | 2026-11-18 |
| 116 | [T-10.12](T-10_application-layer/T-10.12_infra-outbound-core.md) | `infrastructure/outbound`: config, clock, ids, random, LLM, usage | code | Done | 97 new tests, 32 files | T-10.3 | 2026-11-18 |
| 117 | [T-10.13](T-10_application-layer/T-10.13_infra-mcp.md) | `infrastructure/outbound/mcp` | code | Done | 215 new tests, 15 files | T-10.4, T-10.12 | 2026-11-18 |
| 118 | [T-10.14](T-10_application-layer/T-10.14_infra-inbound-and-composition.md) | `infrastructure/inbound` and `composition_root` | code | Done | 79 new tests, 16 files | T-10.11, T-10.12, T-10.13 | 2026-11-18 |
| 119 | [T-10.15](T-10_application-layer/T-10.15_scripts.md) | Scripts | code | Done | 103 new tests, 14 files | T-10.14 | 2026-11-18 |
| 120 | [T-10.16](T-10_application-layer/T-10.16_golden-and-behaviour.md) | The golden file and the behaviour check | test | Done | the golden file + about 117 new tests | T-10.14, T-10.15 | 2026-11-19 |
| 121 | [T-10.17](T-10_application-layer/T-10.17_documentation.md) | Documentation | docs | Done | check_docs.py, 14 documents | T-10.14 | 2026-11-19 |
| 122 | [T-10.18](T-10_application-layer/T-10.18_first-real-run.md) | The first real run | test | Done | 9 profiles, 75 messages, about $1.28 | T-10.15, T-10.16 | 2026-11-20 |
| 123 | [T-10.19](T-10_application-layer/T-10.19_verification.md) | Verification and the end of `old/` | test | Checks done; `old/` waits for the maintainer | old-to-new.md, 3,519 tests | T-10.16, T-10.17, T-10.18 | 2026-11-20 |
| 124 | [T-11.1](T-11_application-regroup/T-11.1_engine-and-gateways.md) | `application/` regrouped in `engine/`, `gateways/` and `service/` | code | Done | 168 files moved, golden unchanged | T-10.19 | 2026-11-23 |
| 125 | [T-11.2](T-11_application-regroup/T-11.2_pure-objects-to-domain.md) | What is pure in `application/` goes to `domain/` | code | Done | 15 files moved, 9 test files moved, golden unchanged | T-11.1 | 2026-11-23 |
| 126 | [T-11.3](T-11_application-regroup/T-11.3_fewer-objects.md) | Fewer objects in `application/` (low-risk merges) | code | Done | 106 to 87 files, golden unchanged | T-11.2 | 2026-11-23 |
| 127 | [T-11.4](T-11_application-regroup/T-11.4_readable-code.md) | Readable explicit code enforced on `application/` and `domain/` | code | Done | 247 problems in 113 files fixed, one guard test | T-11.3 | 2026-11-23 |
| 128 | [T-11.5](T-11_application-regroup/T-11.5_class-usage-comments.md) | Where each class is used, written above it | code | Done | 317 classes, generated and checked by a test | T-11.4 | 2026-11-23 |
| 129 | [T-11.6](T-11_application-regroup/T-11.6_no-service-folder.md) | No `service/` folder: each file in the folder that fits | code | Done | 6 files and their tests moved, golden unchanged | T-11.5 | 2026-11-23 |
| 130 | [T-11.7](T-11_application-regroup/T-11.7_functions-not-objects.md) | An object only where something is stored: functions in `application/` | code | Done | 9 stateless classes became functions | T-11.6 | 2026-11-23 |
| 131 | [T-11.8](T-11_application-regroup/T-11.8_helpers-folders.md) | The modules of functions are in `helpers/` folders | code | Done | 9 modules moved, one guard rule | T-11.7 | 2026-11-23 |
| 132 | [T-11.9](T-11_application-regroup/T-11.9_helper-function-comments.md) | The usage comment above each helper function | code | Done | 22 functions, generated and checked by a test | T-11.8 | 2026-11-24 |

## K. T-12 Three modules: engine, session_runtime and client_connection (added 2026-11-24)

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 133 | [T-12](T-12_three-module-layout/T-12_three-module-layout.md) | Three modules (epic) | epic | In progress | plan in PR-006; 339 files move, 117 new | T-11 | 2026-11-24 |
| 134 | [T-12.1](T-12_three-module-layout/T-12.1_decisions.md) | Decisions | decision | Done | Q14 answered 2026-11-24; plan aligned | — | 2026-11-24 |
| 135 | [T-12.2](T-12_three-module-layout/T-12.2_guard-tests.md) | The guard tests of the plan | test | Done | 42 tests (+2 skipped on purpose), suite 3,598 passed | T-12.1 | 2026-11-24 |
| 136 | [T-12.3](T-12_three-module-layout/T-12.3_layout-tools.md) | The tools: `check_layout.py` and `move_layout.py` | code | Done | 29 new tests, suite 3,627 passed; dry runs only | T-12.2 | 2026-11-24 |
| 137 | [T-12.4](T-12_three-module-layout/T-12.4_engine-domain.md) | Move: `engine/domain` | code | Done | 117 files moved, suite 3,631 passed, golden identical; not committed | T-12.3 | 2026-11-24 |
| 138 | [T-12.5](T-12_three-module-layout/T-12.5_runtime-domain.md) | Move: `session_runtime/domain` | code | Done | 97 files moved, golden identical | T-12.4 | 2026-11-24 |
| 139 | [T-12.6](T-12_three-module-layout/T-12.6_engine-application.md) | Move: `engine/application` | code | Done | 30 files moved, suite 3,633 passed, golden identical | T-12.5 | 2026-11-24 |
| 140 | [T-12.7](T-12_three-module-layout/T-12.7_runtime-application.md) | Move: `session_runtime/application` | code | Done | 55 files moved, suite 3,633 passed, golden identical | T-12.6 | 2026-11-24 |
| 141 | [T-12.8](T-12_three-module-layout/T-12.8_infrastructure-moves.md) | Move: the adapters | code | Done | 40 files moved, old folders gone, suite 3,631 passed, golden identical | T-12.7 | 2026-11-24 |
| 142 | [T-12.9](T-12_three-module-layout/T-12.9_resources-to-root.md) | `resources/` at the root | code | Done | 149 files moved, suite 3,631 passed, golden identical; Dockerfile not built | T-12.8 | 2026-11-24 |
| 143 | [T-12.10](T-12_three-module-layout/T-12.10_composition-root.md) | `composition_root` in the layout of the Go project | code | Done | composition_root reshaped, root main.py, suite 3,631 passed, golden identical; Dockerfile not built | T-12.9 | 2026-11-24 |
| 144 | [T-12.11](T-12_three-module-layout/T-12.11_decouple-names-and-pauses.md) | `KnownNames` and the pause conditions | code | Done | KnownNames and the pause rule, 1 hard import left, suite 3,647 passed, golden identical | T-12.10 | 2026-11-24 |
| 145 | [T-12.12](T-12_three-module-layout/T-12.12_generic-response.md) | `GenericResponse` and the default response | code | Done | GenericResponse, one-call service, default response mapper, 0 hard imports, golden identical | T-12.11 | 2026-11-25 |
| 146 | [T-12.13](T-12_three-module-layout/T-12.13_engine-catalog-and-reload.md) | Engine: the catalog and the reload | code | Done | catalog, reloader, service, watcher (off by default); the runtime does not use it yet | T-12.12 | 2026-11-25 |
| 147 | [T-12.14](T-12_three-module-layout/T-12.14_engine-inbound-doors.md) | Engine: the inbound doors | code | Done | five ports, DTOs, mappers and adapters, tested through the adapters; the runtime does not use them yet | T-12.13 | 2026-11-25 |
| 148 | [T-12.15](T-12_three-module-layout/T-12.15_runtime-outbound-platform.md) | Runtime: the platform ports | code | Done | five runtime ports, adapters over the platform door, RuntimeSettings; rewire imports 82 to 58 | T-12.14 | 2026-11-25 |
| 149 | [T-12.16](T-12_three-module-layout/T-12.16_runtime-outbound-model.md) | Runtime: the model port | code | Done | ModelPort, DTOs, mappers and ModelLinkAdapter; rewire imports 58 to 42 | T-12.15 | 2026-11-25 |
| 150 | [T-12.17](T-12_three-module-layout/T-12.17_runtime-outbound-tools-and-usage.md) | Runtime: the tools and usage ports | code | Done | ToolsPort, UsagePort and their adapters; six classes moved to the runtime; rewire imports 42 to 2 | T-12.16 | 2026-11-25 |
| 151 | [T-12.18](T-12_three-module-layout/T-12.18_selector-and-snapshot.md) | The selector reads the current snapshot | code | Done | a message pins the current snapshot, a question keeps its own; profile added or removed at runtime served by the next message | T-12.17 | 2026-11-25 |
| 152 | [T-12.19](T-12_three-module-layout/T-12.19_client-link.md) | The link client to runtime | code | Done | SessionRuntimePort, SessionRuntimeAdapter and SessionLinkAdapter; rewire list empty; HTTP contract unchanged | T-12.18 | 2026-11-25 |
| 153 | [T-12.20](T-12_three-module-layout/T-12.20_definitions-and-admin.md) | Definitions that change while running, and the admin door | code | Done | eight kinds added, changed and removed through /admin, checked with the assembly before any file is written; price list read per message | T-12.19 | 2026-11-25 |
| 154 | [T-12.21](T-12_three-module-layout/T-12.21_tests-and-golden.md) | Tests tree and golden file | test | Done | 105 files moved to the tree of the modules, tests/support for the shared fakes and builders, the guards in tests/architecture; readable-code rules now cover the three modules; golden file identical | T-12.20 | 2026-11-25 |
| 155 | [T-12.22](T-12_three-module-layout/T-12.22_scripts-and-usage-comments.md) | Scripts and the usage comments | code | Done | usage comments over the three modules (259 files), one tree document per module, --help on every script | T-12.21 | 2026-11-26 |
| 156 | [T-12.23](T-12_three-module-layout/T-12.23_documentation.md) | Documentation and ADR | docs | Done | ADR-022, composition-root.md, the architecture documents per module, PR-006 marked built | T-12.22 | 2026-11-26 |
| 157 | [T-12.24](T-12_three-module-layout/T-12.24_verification.md) | Verification | test | Done | pytest 4,066, npm 329, 3 Playwright journeys on Chrome, live run on real models (8 calls, $0.0039) and with every switch off | T-12.23 | 2026-11-24 |

## L. T-13 `web_ui`: a developer web project to see the configuration and follow every message live (added 2026-11-30)

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 158 | [T-13](T-13_web-ui/T-13_web-ui.md) | `web_ui`: a developer web project (epic) | epic | In progress | plan in PR-007; the service switches, trace and dashboard, then the web project | T-12 | 2026-11-30 |
| 159 | [T-13.1](T-13_web-ui/T-13.1_decisions.md) | Decisions | decision | Done | Q15 answered and PR-007 approved 2026-11-30 | — | 2026-11-30 |
| 160 | [T-13.2](T-13_web-ui/T-13.2_service-switches.md) | The switches of the service | code | Done | four switches, production refusal, /docs and /admin switched; suite 3,847 passed, golden identical | T-13.1 | 2026-11-30 |
| 161 | [T-13.3](T-13_web-ui/T-13.3_trace-model-and-store.md) | The trace: events, port and store | code | Done | ports, redaction, bounded in-memory store, read door; nothing emits yet; suite 3,910 passed, golden identical | T-13.2 | 2026-11-30 |
| 162 | [T-13.4](T-13_web-ui/T-13.4_trace-emission.md) | Emission in the runner | code | Done | the runner writes its events through FlowTrace; answers, prompts and model calls identical with the trace on and off; suite 3,934 passed, golden identical | T-13.3 | 2026-11-30 |
| 163 | [T-13.5](T-13_web-ui/T-13.5_trace-routes.md) | The trace routes | code | Done | list, read, live stream (server-sent events), forget; only with the switch and the token; suite 3,972 passed, golden identical | T-13.3 | 2026-11-30 |
| 164 | [T-13.6](T-13_web-ui/T-13.6_dashboard-views.md) | The dashboard views of the service | code | Done | ten read-only views, one entry by name, the prompt preview, session and usage counters; only with the switch and the token; golden identical | T-13.2 | 2026-11-30 |
| 165 | [T-13.7](T-13_web-ui/T-13.7_admin-versions.md) | Admin routes: create-only and dependents | code | Done | create-only `If-None-Match: *` (409), the dependents route, profile names accept `-`; golden unchanged | T-13.2 | 2026-11-30 |
| 166 | [T-13.8](T-13_web-ui/T-13.8_web-scaffold.md) | `web_ui/`: the project and its guards | code | Done | project, guards, launcher, settings, production 404 and the shell; `npm run check` green | T-13.1 | 2026-11-30 |
| 167 | [T-13.9](T-13_web-ui/T-13.9_web-domain-and-application.md) | `web_ui/`: domain and application | code | Done | trace tree, use cases and screen services on fakes; `npm run check` green (172 tests) | T-13.8 | 2026-11-30 |
| 168 | [T-13.10](T-13_web-ui/T-13.10_web-contracts-and-bff.md) | `web_ui/`: contracts, handlers, clients and composition roots | code | Done | sixteen routes, gateways, browser clients and live stream; 259 tests; checked live without a model | T-13.9, T-13.5, T-13.6, T-13.7 | 2026-11-30 |
| 169 | [T-13.11](T-13_web-ui/T-13.11_dashboard-screens.md) | `web_ui/`: the Dashboard screens | code | Done | ten tabs, one table component, collapsible tables, switch-off line, prompt preview; seen on screen against the real service; 284 tests | T-13.10 | 2026-11-30 |
| 170 | [T-13.12](T-13_web-ui/T-13.12_testing-screens.md) | `web_ui/`: the Testing screens | code | Done | client form, exchange panel, live and finished flow tree, session traces; no real model called; 302 tests; Playwright journeys go with T-13.15 | T-13.10, T-13.4 | 2026-11-30 |
| 171 | [T-13.13](T-13_web-ui/T-13.13_definition-forms.md) | `web_ui/`: new tagged versions of definitions | code | Done | Definitions tab, a structured form per kind, tag typed, chain with rollback, removal of tagged versions, admin-off line; 329 tests; created and removed a version live | T-13.10, T-13.7 | 2026-11-30 |
| 172 | [T-13.14](T-13_web-ui/T-13.14_deployment-and-documents.md) | Deployment files, scripts, CI and documents | docs | Done | verify-web-ui workflow, path filters, Super-Linter skips web_ui, every repository document true again; 4,066 Python tests pass | T-13.11, T-13.12, T-13.13 | 2026-11-30 |
| 173 | [T-13.15](T-13_web-ui/T-13.15_verification.md) | Verification | test | Todo | planned | T-13.14 | 2026-11-30 |

## M. T-14 `user_goal.agent_response`: the reply gets its own field (added 2026-12-02)

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 174 | [T-14](T-14_agent-response/T-14_agent-response.md) | `user_goal.agent_response`: the reply gets its own field (epic) | epic | Done | the writers and the editor write the reply into `agent_response`; `expected_outcome` stays as the triage outcome; the golden file changed on purpose; real runs: 16 messages and one traced message (see T-14.8) | T-13 | 2026-12-03 |
| 175 | [T-14.1](T-14_agent-response/T-14.1_decisions.md) | Decisions | decision | Done | the maintainer chose the two names; the other four rows were taken from the analysis | — | 2026-12-02 |
| 176 | [T-14.2](T-14_agent-response/T-14.2_domain-and-schema.md) | Domain object, schema and the place the reply is read | code | Done | `AgentResponse`, `UserGoal`, `final_text()` (no fallback), `full.schema.json`, the domain guard; every flow has a writer; two tests of the shared builders fail until T-14.3 | T-14.1 | 2026-12-02 |
| 177 | [T-14.3](T-14_agent-response/T-14.3_scripts-and-tests.md) | `mock_llm.py` and the tests that build a goal | code | Done | shared builders, `mock_llm.py`, golden scenarios; suite 4,076 passed, only the 19 golden comparisons fail until T-14.5 | T-14.2 | 2026-12-02 |
| 178 | [T-14.4](T-14_agent-response/T-14.4_prompts.md) | The prompts | code | Done | triage, draft writer, answer writer and editor in chief changed; the four reader prompts and the appends need no change; no real model run | T-14.2 | 2026-12-02 |
| 179 | [T-14.5](T-14_agent-response/T-14.5_golden-file.md) | The golden file | test | Done | diff read first (only schema and prompt hashes of four steps and the text sent to the steps that read `user_goal`), regenerated on purpose; the comparison with `old/` learned one narrow kind; suite 4,098 passed, 0 failed | T-14.3, T-14.4 | 2026-12-02 |
| 180 | [T-14.6](T-14_agent-response/T-14.6_web-ui-fixtures.md) | `web_ui/`: the recorded contract fixtures | code | Done | re-recorded with the scripted app (no model); 8 fixtures with real changes kept, 21 timestamp-only ones restored; `npm run check` 345 tests passed | T-14.5 | 2026-12-02 |
| 181 | [T-14.7](T-14_agent-response/T-14.7_documentation.md) | Documentation and ADR | docs | Done | ADR-024 and the live documents; decision 6 of T-14.1 corrected (`output.user_goal` gains a key); trees regenerated | T-14.5, T-14.6 | 2026-12-02 |
| 182 | [T-14.8](T-14_agent-response/T-14.8_verification.md) | Verification | test | Done | suite 4,098 passed, `npm run check` 345 passed; `--mock` runs; one real run (`chat` + `special`, 16 messages, $0.52, asked first) and one real message traced on `default` (the triage left `agent_response` empty, `expected_outcome` kept; an editor that rewrites the draft not observed); on 2026-12-03 all five Claude profiles ran for real (42 messages, $1.29) | T-14.7 | 2026-12-03 |

## N. T-15 Resource packs: the configuration is a set of self-contained plugins (added 2026-12-21)

| # | Task | Name | Kind | State | Detail | Depends on | Last updated |
|---|---|---|---|---|---|---|---|
| 183 | [T-15](T-15_resource-packs/T-15_resource-packs.md) | Resource packs (epic) | epic | Todo | planned; [ADR-025](../decisions/ADR-025-resource-packs.md) accepted; tasks T-15.1 to T-15.13 are the rows of the epic's table (decisions, pack model, loader, assembly and start-up, admin routes, move `default`, move `dynamics`, global prices, names in every consumer, packs as packages, delivery, documents, verification); nothing built | — | 2026-12-21 |
| 184 | [T-15.1](T-15_resource-packs/T-15.1_decisions.md) | Decisions | decision | Done | Q16 answered (26 questions, 20 default): three packs `default`, `dynamics`, `robot`; the profile is compulsory; a minimal `pack.json` with `requires_env`; per-pack tokens; the three follow-up points confirmed (`pack.json`, `default` stays in this project, `PROFILE_REQUIRED`) | — | 2026-12-21 |
| 185 | [T-15.2](T-15_resource-packs/T-15.2_pack-model.md) | Pack model | code | Done | `Pack`, `PackName`, `LocalProfileName`, `RequiredEnv`, `ProfileName.of_pack`, `ProblemKind.PACKS`, guard registered; venv recreated; 4,171 passed, `check_docs.py` ok | T-15.1 | 2026-12-21 |
| 186 | [T-15.3](T-15_resource-packs/T-15.3_loader.md) | Loader: one pack, then all the packs | code | Done | `PackConfigSource` and `PackSourcePort`, `PackListing`, `ConfigSnapshot.packs`, `ConfigLoader.load_packs`, `AI_AGENT_PACKS_DIR` (planned); 4,203 passed; the service does not read packs yet | T-15.2 | 2026-12-21 |
| 187 | [T-15.4](T-15_resource-packs/T-15.4_assembly-and-startup.md) | Assembly and start-up | code | Done | the engine side: `PackAssembler`, `PackedAssembly`, `requires_env`, start-up and reload rules; the runtime side and `PROFILE_REQUIRED` moved to T-15.14; 4,226 passed | T-15.3 | 2026-12-21 |
| 188 | [T-15.5](T-15_resource-packs/T-15.5_definitions-and-admin.md) | Definitions service and admin routes | code | Done | the pack is part of the address (`/admin/definitions/{pack}/{kind}/{name}`), `PACK_NOT_FOUND`, `PACK_READ_ONLY`, prices under `/admin/prices`; `web_ui/` still calls the old paths (T-15.9) | T-15.14 | 2026-12-22 |
| 189 | [T-15.6](T-15_resource-packs/T-15.6_move-default.md) | Move default into packs/default | code | Done | `packs/default/` with the profiles `default`, `identification`, `chat`; done together with T-15.7, notes in T-15.6 | T-15.14 | 2026-12-22 |
| 190 | [T-15.7](T-15_resource-packs/T-15.7_move-dynamics-and-robot.md) | Move the Dynamics and robot packs | code | Done | `packs/dynamics/` and `packs/robot/`; `resources/` is only `config/` now; 4,265 tests green, scripts partly adapted (the rest is T-15.8) | T-15.6 | 2026-12-22 |
| 191 | [T-15.8](T-15_resource-packs/T-15.8_global-config-and-scripts.md) | Global prices, the scripts and the tools | code | Done | prices global in `resources/config/`; `check_agent.py`, `split_schemas.py`, `model_tables.py` and `run_profile.py` follow the packs; no real model run | T-15.7 | 2026-12-22 |
| 192 | [T-15.9](T-15_resource-packs/T-15.9_names-in-every-consumer.md) | The new names in every consumer (stop for review after this) | test | Done | tests, `web_ui/` and docs on the pack names; golden file unchanged; the first stage ends here, stop for review | T-15.8, T-15.5 | 2026-12-21 |
| 193 | [T-15.10](T-15_resource-packs/T-15.10_packs-as-packages.md) | Packs as packages | code | Done | packs as pip packages through the entry point `ai_agent.packs`: read-only, clashes and a package `default` refused; the skeleton script; the real pip install and the workflow not run | T-15.9 | 2026-12-21 |
| 194 | [T-15.11](T-15_resource-packs/T-15.11_delivery.md) | Delivery: requirements, tokens and the image | docs | Done | requirements line format, BuildKit secret `pack_tokens` from the `PACK_TOKEN_*` Secrets, `AI_AGENT_PACKS_DIR` everywhere; written, never run | T-15.10 | 2026-12-21 |
| 195 | [T-15.12](T-15_resource-packs/T-15.12_documentation.md) | Documentation | docs | Done | CLAUDE.md, README, architecture, api, requirements, security and deployment on the packs; history left as it is | T-15.11 | 2026-12-21 |
| 196 | [T-15.13](T-15_resource-packs/T-15.13_verification.md) | Verification | test | Done | suite 4,300, web_ui 368 + 3 journeys, mock run of every pack, failure drills; a real run of `default-chat`, `robot-gesture` and `dynamics-dynamics` (about $0.56); the packages from git, the image and Orchestrator not run | T-15.12 | 2026-12-21 |
| 197 | [T-15.14](T-15_resource-packs/T-15.14_runtime-per-pack.md) | The runtime holds one configuration per pack; the profile is compulsory | code | Done | the service runs on packs when a `packs/` folder exists; T-15.6 and T-15.7 are done together next | T-15.4 | 2026-12-21 |
| 198 | [T-15.15](T-15_resource-packs/T-15.15_packs-hold-only-what-they-use.md) | A pack holds only what it uses | code | Done | the catalog of fields cut per pack and `robot`'s `general` tree cut to `next_step`; a test keeps `dynamics` and `robot` to what a profile reaches; `default` unchanged | T-15.14 | 2026-12-22 |
