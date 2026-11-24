# T-10 — The application layer, infrastructure and composition root, written from scratch

| | |
|---|---|
| Status | planned 2026-11-18; **T-10.1 done**; Q13 answered the same day ([ADR-021](../../decisions/ADR-021-application-layer.md) accepted); the 20 task files are written; nothing is built yet |
| Kind | epic |
| Parent | project |
| Depends on | T-09 (done) |
| Blocks | everything that needs the service to run again |
| Branch | `feature_full_reorganitzation` (same as T-09), stays on this branch: no pull, no push (Q13-10) |

> Source: the tree of [application-layout.md](application-layout.md). `old/` stays the only reference of behaviour (read, never edited, run or imported), as in T-09. **Nothing runs until T-10.14.** No real call to a model or to the real MCP service before T-10.18, which asks first.

## Goal

`application/`, `infrastructure/` and `composition_root/` exist again with the layout of [application-layout.md](application-layout.md): 14 packages in 9 layers with a guard test for the imports, ports that are abstract classes only, no file, variable, clock, id or random number touched except through a port, and the behaviour of `old/` (the HTTP API, profiles/flows/steps as data, fallback models, MCP job follow-up, the fast tool path, the metrics with the profile hash) except where Q13 says otherwise.

## Subtasks

Sizes: S = under half a day, M = about a day, L = more than a day. A task is done when its tests pass and `python -m pytest tests/domain tests/application` (and the outer tests that exist by then) is green.

| Order | Task | Name | Kind | State | Depends on | Size |
|---|---|---|---|---|---|---|
| 1 | [T-10.1](T-10.1_decisions.md) | Decisions | decision | done (2026-11-18) | T-09 | S |
| 2 | [T-10.20](T-10.20_domain-additions.md) | Domain additions (requests R1 to R6) | code | done (2026-11-18) | T-10.1 | S |
| 3 | [T-10.2](T-10.2_guard-tests.md) | The guard tests and the empty skeleton | test | done (2026-11-18) | T-10.1 | M |
| 4 | [T-10.3](T-10.3_dtos-ports-settings.md) | L0 to L2: `dtos`, `ports`, `settings`, `messages`, `mappers` | code | done (2026-11-18) | T-10.2, T-10.20 | M |
| 5 | [T-10.4](T-10.4_tools-and-metrics.md) | L3: `tools` and `metrics` | code | done (2026-11-18) | T-10.3 | M |
| 6 | [T-10.5](T-10.5_llm-call.md) | L4: `llm_call` | code | done (2026-11-18) | T-10.4 | L |
| 7 | [T-10.6](T-10.6_llm-steps.md) | L5 part 1: `steps` that call a model | code | done (2026-11-18) | T-10.5 | M |
| 8 | [T-10.7](T-10.7_code-steps.md) | L5 part 2: `steps/code` | code | done (2026-11-18) | T-10.6 | L |
| 9 | [T-10.8](T-10.8_flow-run.md) | L6: `flow_run` | code | done (2026-11-18) | T-10.7 | M |
| 10 | [T-10.9](T-10.9_assembly.md) | L6: `assembly` | code | done (2026-11-18) | T-10.6 | L |
| 11 | [T-10.10](T-10.10_profile-run.md) | L7: `profile_run` | code | done (2026-11-18) | T-10.8 | S |
| 12 | [T-10.11](T-10.11_service.md) | L8: `service` and `inspection` | code | done (2026-11-18) | T-10.10, T-10.9 | M |
| 13 | [T-10.12](T-10.12_infra-outbound-core.md) | `infrastructure/outbound`: config, clock, ids, random, LLM, usage | code | done (2026-11-18) | T-10.3 | L |
| 14 | [T-10.13](T-10.13_infra-mcp.md) | `infrastructure/outbound/mcp` | code | done (2026-11-18) | T-10.4, T-10.12 | L |
| 15 | [T-10.14](T-10.14_infra-inbound-and-composition.md) | `infrastructure/inbound` and `composition_root` | code | done (2026-11-18) | T-10.11, T-10.12, T-10.13 | M |
| 16 | [T-10.15](T-10.15_scripts.md) | Scripts | code | done (2026-11-18) | T-10.14 | M |
| 17 | [T-10.16](T-10.16_golden-and-behaviour.md) | The golden file and the behaviour check | test | done (2026-11-19) | T-10.14, T-10.15 | M |
| 18 | [T-10.17](T-10.17_documentation.md) | Documentation | docs | done (2026-11-19) | T-10.14 | M |
| 19 | [T-10.18](T-10.18_first-real-run.md) | The first real run | test | done (2026-11-20): nine profiles; the ticks are the maintainer's | T-10.15, T-10.16 | S |
| 20 | [T-10.19](T-10.19_verification.md) | Verification and the end of `old/` | test | checks done (2026-11-20); old/ waits for the maintainer | T-10.16, T-10.17, T-10.18 | S |

## Order and parallel work

`T-10.1 -> T-10.20 and T-10.2 (together) -> T-10.3 -> T-10.4 -> T-10.5 -> T-10.6 -> T-10.7 -> T-10.8 -> T-10.10 -> T-10.11 -> T-10.14`, with **T-10.9 beside T-10.8** (it needs T-10.6 only) and **T-10.12 beside T-10.4 to T-10.8** (it needs only the ports of T-10.3), then **T-10.13 after T-10.4 and T-10.12**. Two writers never touch the same files: the three infrastructure tasks and the application tasks use different folders.

## Exit criteria

The six guard tests and `tests/composition_root/test_wiring.py` pass; the table of section 5 of the layout document has no row without a file; the 67 files of `old/tests` are in the inventory of T-10.19 as ported, dropped (with the reason) or covered; every difference of the new golden file against the old one is explained by A1 to A4; the documents are true.

## Rules that bind every task of this epic

The ones of T-09, unchanged: `old/` is read, never edited, run or imported; no shims; one file, one reason to change, one public class per file; file and folder names are final; a function tied to one object is its method (when the domain lacks the method, a request R is written, not code in `domain/`); the data folders and the JSON schema do not change; **no log line, metric or span holds a tool argument, a tool answer, a client's token, an `inputs` value or the user's words**; a new rule stricter than the old behaviour is listed with a test; commit and push only when the maintainer asks; never describe as working what is not.

## Open points

The answers of Q13 (the failure rules, the format of the model input, the start rule, the settings that were never applied, the first real run, what happens to `old/` and the pull request).
