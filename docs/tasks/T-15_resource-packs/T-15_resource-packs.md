# T-15 — Resource packs: the configuration is a set of self-contained plugins

| | |
|---|---|
| Status | **planned 2026-12-21; decisions taken the same day (T-15.1, Q16 answered, ADR-025 accepted); nothing is built** |
| Kind | epic |
| Parent | project |
| Depends on | the state of `feature_resources` (cut from `origin/feature`, `3da2e08`) |
| Blocks | a later epic: the store (catalog, installer, trust model) |
| Branch | `feature_resources`; **nothing is committed until the maintainer asks** |

> Source: the maintainer's requests of 2026-12-21 (the conversation); decisions in [ADR-025](../../decisions/ADR-025-resource-packs.md) (proposed).

## Goal

Replace the one `resources/` folder organized by type with **packs organized by feature**: `default`, `dynamics` and so on. A pack has the layout `resources/` has today and is fully self-contained. All packs found are loaded; profile names become `<pack>-<profile>`; a broken pack stops the service. In a second stage a pack is a pip package from its own git repo, installed from `requirements.txt` through the entry-point group `ai_agent.packs`.

## Rules of the epic

- **The decisions are in [T-15.1](T-15.1_decisions.md)** (35 rows and three confirmed points). ADR-025 is *Accepted*.
- **No change to what a profile does.** Prompts, schemas, flows and steps move, they are not edited; the only content change is the profile name. The golden file changes on purpose, once, for the names (read the diff first: only profile names, hashes that include them, and nothing in models, retries, order or tool calls).
- **The old layout keeps working until T-15.6 moves `default`**: each task leaves the suite green.
- The Python rules of `CLAUDE.md` apply (readable explicit code, `call_layout --write`, one class per file, `describe_class_usage.py --write`; the architecture tests of the three modules stay strict). Every change updates the documents of the table in `CLAUDE.md` in the same task.
- **No real model is run without asking first** (`--mock` costs nothing). Never print or copy `.env` values.
- A pack's own repo and CI (T-15.10, T-15.11) is outside this repository: the task prepares it, the maintainer creates the repos.

## Order and size

Sizes: S = under half a day, M = about a day, L = more than a day.

| Order | Task | Name | Kind | State | Depends on | Size |
|---|---|---|---|---|---|---|
| 1 | [T-15.1](T-15.1_decisions.md) | Decisions: Q16 answered, ADR-025 accepted | decision | done (2026-12-21) | — | S |
| 2 | [T-15.2](T-15.2_pack-model.md) | First, recreate the `windows` venv. Pack model: `Pack` declaration with the minimal `pack.json` (`requires_env`) in `engine/domain`, the names local to a pack, profile name `<pack>-<profile>`, duplicate-profile check | code | done (2026-12-21) | T-15.1 | M |
| 3 | [T-15.3](T-15.3_loader.md) | Loader: `FileConfigSource` reads one pack root; a source that finds the packs in `packs/` and merges the profiles | code | done (2026-12-21) | T-15.2 | L |
| 4 | [T-15.4](T-15.4_assembly-and-startup.md) | Assembly and start-up (the engine side: `PackAssembler`, `PackedAssembly`, a missing `requires_env` variable, empty packs and a broken pack stop start-up and refuse a reload; the runtime side and `PROFILE_REQUIRED` moved to T-15.14), each pack assembled with the existing checks, a broken pack stops start-up and refuses a reload, `default` required | code | done (2026-12-21; the engine side) | T-15.3 | M |
| 5 | [T-15.14](T-15.14_runtime-per-pack.md) | The runtime holds one configuration per pack, serves from the packs, and the profile is compulsory (`PROFILE_REQUIRED`) (found in T-15.4, decided by the maintainer) | code | done (2026-12-22) | T-15.4 | L |
| 6 | [T-15.5](T-15.5_definitions-and-admin.md) | Definitions service and admin routes: the pack in a definition's address, the write path found where the file lives, the reload fingerprint over all packs, the watcher | code | done 2026-12-22 | T-15.14 | L |
| 7 | [T-15.6](T-15.6_move-default.md) | Move `default` into `packs/default/` (`git mv`), its profiles renamed, prompt paths made pack-relative | code | done 2026-12-22 (with T-15.7) | T-15.14 | M |
| 8 | [T-15.7](T-15.7_move-dynamics-and-robot.md) | Move the Dynamics profiles (and `special`), flows, MCP server and prompts into `packs/dynamics/`, and `movement` and `gesture` into `packs/robot/`; copy what they share; the unused MCP servers and `_unverified` are left out | code | done 2026-12-22 (with T-15.6) | T-15.6 | M |
| 9 | [T-15.8](T-15.8_global-config-and-scripts.md) | Prices, budget and measured runs stay global; `state_fields.json` in each pack; the scripts follow (`check_agent.py`, `model_tables.py`, `split_schemas.py`, `describe_layers.py`, `check_docs.py`) | code | done 2026-12-22 | T-15.7 | L |
| 10 | [T-15.9](T-15.9_names-in-every-consumer.md) | Names in every consumer: the tests, the golden file (on purpose), `run_profile.py`, `web_ui/` fixtures plus the Dashboard pack column and filter, no alias for old names. **Stop here for the maintainer's review before T-15.10** | test | done 2026-12-22 | T-15.8, T-15.5 | L |
| 11 | [T-15.10](T-15.10_packs-as-packages.md) | Packs as packages (every pack except `default`, which stays in `packs/default/`; the loader refuses a package called `default`): `pyproject.toml` and package data per pack, entry-point discovery (`ai_agent.packs`) next to `packs/`, read-only packs, an example pack repo | code | done 2026-12-22 | T-15.9 | L |
| 12 | [T-15.11](T-15.11_delivery.md) | Delivery: `requirements.txt` git lines, the token for private repos in the build, the Dockerfile and workflows, `DEPLOY` documents | docs | done 2026-12-22 | T-15.10 | M |
| 13 | [T-15.12](T-15.12_documentation.md) | Documentation: `architecture.md`, `engine.md`, `README.md`, `api.md`, `environment-variables.md`, `requirements.md`, `deployment.md`, `schemas-and-prompts.md`, `CLAUDE.md`, ADR-025 accepted | docs | done 2026-12-22 | T-15.11 | M |
| 15 | [T-15.15](T-15.15_packs-hold-only-what-they-use.md) | A pack holds only what it uses (`dynamics` and `robot`; `default` keeps every basic step): the catalog of fields and `robot`'s `general` schema cut, a test that keeps it so | code | done 2026-12-22 | T-15.7, T-15.14 | S |
| 14 | [T-15.13](T-15.13_verification.md) | Verification: suite, `check_agent.py` per pack, `check_docs.py`, `npm run check`, `--mock` runs; a real run only if the maintainer approves | test | done 2026-12-22 | T-15.12 | M |

## Points confirmed

Three points found while processing Q16 were confirmed by the maintainer the same day and are at the end of [T-15.1](T-15.1_decisions.md): the minimal `pack.json`, `default` always present and living in this project (not its own repository), and the error `PROFILE_REQUIRED`. Nothing is open.

## Exit criteria

Every task is done; the Python suite and `npm run check` in `web_ui/` are green; the golden diff is exactly the names; the service starts with `default` and `dynamics` as packs from `packs/` and, in stage two, from installed packages; a deliberately broken pack stops start-up with its name and file in the message and a refused reload keeps the old snapshot; the documents of the table of `CLAUDE.md` are true; the report of T-15.13 says what was and was not checked.
