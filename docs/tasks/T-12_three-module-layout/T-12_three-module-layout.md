# T-12 — Three modules: `engine`, `session_runtime` and `client_connection`

| | |
|---|---|
| Status | planned 2026-11-24; nothing is built; **T-12.1 done: Q14 answered on 2026-11-24**, the chain is free from T-12.2 |
| Kind | epic |
| Parent | project |
| Depends on | T-11 (done) |
| Blocks | — |
| Branch | `feature_full_reorganitzation`; **one commit per task, no push** (Q14-14 B) |

> Source: [PR-006](../../proposals/PR-006_engine-and-session-runtime-tree.md), the full tree with what every folder and file is, what it is for and who uses it, and [old-to-new.md](old-to-new.md), the table of the 339 files that move. `old/` stays untouched.

## Goal

The project is three modules that behave like three projects, each with `domain`, `application` and `infrastructure/{inbound,outbound}` (ports, dtos and mappers in `application`), joined by plain code, and plugged together by `composition_root` in the layout of the Go project:

- **engine**: what the agent IS and CAN DO (the loaded configuration, the assembly, the catalog, the LLM and MCP clients, files, clock, ids). It imports nothing of the others.
- **session_runtime**: what the agent DOES for a session (sessions, messages, the selector, the runner). It reads the engine through its own ports.
- **client_connection**: what the client touches (HTTP). It reads the runtime through its own port.

New behaviour that comes with it: profiles, flows, steps, model sets, MCP servers, prompts and prices can be added, edited and removed WHILE the service runs (the catalog, the reload, the definitions door), and the runtime selects from the current snapshot.

## Numbers of the plan (2026-11-24, from the files of that day)

339 existing files move and 117 new files are written (engine 56, session_runtime 53, client_connection 8; the `__init__.py` files travel with their folder); 4 imports of the engine into the runtime must be removed (T-12.11, T-12.12); 80 imports in 32 files of the runtime and the client must be redirected to a door (T-12.15 to T-12.19).

## Order and size

Sizes: S = under half a day, M = about a day, L = more than a day. Every task keeps the suite green and the golden file unchanged; T-12.2 to T-12.12 are tools, moves or decouplings (no behaviour change), T-12.13 to T-12.20 add the doors and the reload.

| Order | Task | Name | Kind | State | Depends on | Size |
|---|---|---|---|---|---|---|
| 1 | [T-12.1](T-12.1_decisions.md) | Decisions | decision | done (2026-11-24) | — | S |
| 2 | [T-12.2](T-12.2_guard-tests.md) | The guard tests of the plan | test | todo | T-12.1 | M |
| 3 | [T-12.3](T-12.3_layout-tools.md) | The tools: `check_layout.py` and `move_layout.py` | code | todo | T-12.2 | M |
| 4 | [T-12.4](T-12.4_engine-domain.md) | Move: `engine/domain` | code | done | T-12.3 | L |
| 5 | [T-12.5](T-12.5_runtime-domain.md) | Move: `session_runtime/domain` | code | done | T-12.4 | L |
| 6 | [T-12.6](T-12.6_engine-application.md) | Move: `engine/application` | code | done | T-12.5 | M |
| 7 | [T-12.7](T-12.7_runtime-application.md) | Move: `session_runtime/application` | code | done | T-12.6 | L |
| 8 | [T-12.8](T-12.8_infrastructure-moves.md) | Move: the adapters | code | done | T-12.7 | M |
| 9 | [T-12.9](T-12.9_resources-to-root.md) | `resources/` at the root | code | done | T-12.8 | M |
| 10 | [T-12.10](T-12.10_composition-root.md) | `composition_root` in the layout of the Go project | code | todo | T-12.9 | L |
| 11 | [T-12.11](T-12.11_decouple-names-and-pauses.md) | `KnownNames` and the pause conditions | code | todo | T-12.10 | S |
| 12 | [T-12.12](T-12.12_generic-response.md) | `GenericResponse`, the engine's one call and the default response | code | todo | T-12.11 | L |
| 13 | [T-12.13](T-12.13_engine-catalog-and-reload.md) | Engine: the catalog and the reload | code | todo | T-12.12 | L |
| 14 | [T-12.14](T-12.14_engine-inbound-doors.md) | Engine: the inbound doors | code | todo | T-12.13 | L |
| 15 | [T-12.15](T-12.15_runtime-outbound-platform.md) | Runtime: the platform ports | code | todo | T-12.14 | M |
| 16 | [T-12.16](T-12.16_runtime-outbound-model.md) | Runtime: the model port | code | todo | T-12.15 | M |
| 17 | [T-12.17](T-12.17_runtime-outbound-tools-and-usage.md) | Runtime: the tools and usage ports | code | todo | T-12.16 | L |
| 18 | [T-12.18](T-12.18_selector-and-snapshot.md) | The selector reads the current snapshot | code | todo | T-12.17 | L |
| 19 | [T-12.19](T-12.19_client-link.md) | The link client to runtime | code | todo | T-12.18 | L |
| 20 | [T-12.20](T-12.20_definitions-and-admin.md) | Definitions that change while running, and the admin door | code | todo | T-12.19 | L |
| 21 | [T-12.21](T-12.21_tests-and-golden.md) | Tests tree and golden file | test | todo | T-12.20 | M |
| 22 | [T-12.22](T-12.22_scripts-and-usage-comments.md) | Scripts and the usage comments | code | todo | T-12.21 | M |
| 23 | [T-12.23](T-12.23_documentation.md) | Documentation and ADR | docs | todo | T-12.22 | M |
| 24 | [T-12.24](T-12.24_verification.md) | Verification | test | todo | T-12.23 | M |

## Rules for every task

- The baseline of the [tasks README](../README.md) section 3 and the rules of `CLAUDE.md` (readable explicit code, one class per file, no singleton, the three comment lines above each class, no log line with a tool argument or answer).
- A move changes no behaviour: if the golden file differs, stop and find out why.
- When a task is done and verified it is committed on its own (`T-12.n: <name>`, with the attribution lines of the session), never pushed (Q14-14 B).
- Do not run anything on the real models or the real service without asking (Q14-15 A: ask again at T-12.24).
- After a move step run `python scripts/check_docs.py` and fix the document lines it prints (`move_layout.py` rewrites dotted names and file paths, not folder names).
- The Go project is read-only.

## Exit criteria

`check_layout.py`: 0 hard violations, empty rewire list, 0 unmapped files; the suite is green; the documents are true; the maintainer has ticked the verification report.
