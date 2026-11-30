# T-09 — The domain layer as base objects, written from scratch

| | |
|---|---|
| Status | done (2026-11-17; planned 2026-11-16; T-09.1, T-09.13, T-09.2, T-09.3, T-09.4, T-09.5, T-09.6, T-09.7, T-09.8, T-09.9, T-09.11 and T-09.12 done, [ADR-020](../../decisions/ADR-020-domain-base-objects.md) accepted; every layer is written; nothing is left but the pull request and the `application/` redesign) |
| Kind | epic |
| Parent | project |
| Depends on | — |
| Blocks | the redesign of `application/` and `infrastructure/` (an epic T-10 is written when this one is done) |
| Branch | `feature_full_reorganitzation` (from `origin/feature`, 2026-11-16) |

> Source: the maintainer wants to reorganize most of the project, starting with `domain/`, and on 2026-11-16 moved `application/`, `composition_root/`, `domain/` and `infrastructure/` into `old/` so the new code starts in a fresh place. Before that move `domain/` held 55 files grouped by *kind* (`entities/`, `value_objects/`, `errors/`) and by the LLM call, while the objects the service is about (profile, flow, step, prompt, model set, MCP server, session, user) were dataclasses in `application/`. The agreed layout is [domain-layout.md](domain-layout.md); the decisions are in [T-09.1](T-09.1_decisions.md) ([Q12](../../setup/questionnaires/Q12_domain-base-objects.md)).

## Goal

`domain/` is `base_objects/<object>/` plus `operations/`, **written new, with `old/` as the only reference**:

- Each base object has its **root file named after the folder** (`profile/profile.py`, `agent_configuration/agent_configuration.py`) and **both `value_objects/` and `entities/`, even when empty** (an empty one holds only its `__init__.py`); `helpers/` and `errors/` when it has them.
- Every object of `llm/response/` is `<object>/<object>.py` plus `value_objects/`, with **one value object per property of `schema/response/general/full.schema.json`**; `llm/request/` has the same shape for every object, including the single-value ones.
- **Dependencies go one way** (the layers of [domain-layout.md](domain-layout.md)), checked by a test.
- The domain keeps **data and pure rules only**: no file, no variable, no logging, no sleep. `Flow`, `Step` and `Profile` are declarations that run nothing; what builds and runs them is written with `application/` later.
- A domain object may have `to_dict` and `from_dict` for its own fields (pure). Reading the JSON files is not done here.
- **The data folders are a contract**: `config/`, `flows/`, `profiles/`, `step_defs/`, `model_sets/`, `prompts/`, `schema/`, `mcps/` do not change; every real file loads into its typed object.

## What exists and what changes

| Before | After T-09 |
|---|---|
| `domain/{entities,value_objects,errors}/` by kind; `llm_request/` and `llm_response/` (now in `old/domain/`) | `domain/base_objects/<object>/` by concept (14 folders, layers L0 to L7) |
| `Flow`, `PhaseSpec`/`Step`, `AssembledProfile`, `Agent`, `FlowState`, `PausedRun`, `UserSession`, `PromptOverride`, `SchemaRef`, `ConfigSnapshot` live in `old/application/` | the data of each is a domain object; running them is for the `application/` redesign |
| `FlowState` holds seven responsibilities | data in `flow/entities/flow_state.py`; one helper file per responsibility |
| `failure.py` mixes pure rules with `os.environ` and `sleep` | rules in `operations/failure/`; variable readers and waits are not ported |
| `Payload.intent` imports a response object; `Payload.model` needs the model set | `Intent` and `SelectedModel` are in `llm/_shared` so `llm/request` never imports `llm/response` |
| Some schema properties have no class (`confidence`, `tone`, `length`, `required_servers`...) | every property has a value object |
| No test checks the direction of imports inside `domain/` | `tests/domain/test_layers.py`, `test_shape.py`, `test_schema.py`, `test_purity.py` |

## Subtasks

| Order | Task | Kind | Status |
|---|---|---|---|
| 1 | [T-09.1 Decisions](T-09.1_decisions.md) | decision | done (2026-11-16) |
| 2 | [T-09.13 Fresh-start preparation](T-09.13_fresh-start-preparation.md) | code | done (2026-11-16) |
| 3 | [T-09.2 The guard tests](T-09.2_layer-and-shape-test.md) | test | done (2026-11-16) |
| 4 | [T-09.3 `_shared`, `user`, `llm/_shared`, `prompt`, `movement`](T-09.3_foundation-layers.md) | code | done (2026-11-17) |
| 5 | [T-09.4 `llm/request` and `llm/response`](T-09.4_llm-request-response.md) | code | done (2026-11-17) |
| 6 | [T-09.5 `model_set` and `mcp`](T-09.5_model-set-and-mcp.md) | code | done (2026-11-17) |
| 7 | [T-09.6 `step` and `flow`](T-09.6_step-and-flow.md) | code | done (2026-11-17) |
| 8 | [T-09.7 `profile` and `agent_configuration`](T-09.7_profile-and-agent.md) | code | done (2026-11-17) |
| 9 | [T-09.8 `session`](T-09.8_session.md) | code | done (2026-11-17) |
| 10 | [T-09.9 `operations`](T-09.9_operations.md) | code | done (2026-11-17) |
| — | [T-09.10 Remove the shims](T-09.10_remove-shims.md) | code | cancelled (no shims exist) |
| 11 | [T-09.11 Documentation and ADR](T-09.11_documentation.md) | docs | done (2026-11-17) |
| 12 | [T-09.12 Verification](T-09.12_verification.md) | test | done (2026-11-17) |

## Exit criteria

`domain/` has no folder or file outside [domain-layout.md](domain-layout.md); the four guard tests pass; every file of `old/tests` that touched the old domain is in the inventory of T-09.12 as ported, not applicable or left for the redesign; every real data file loads; `domain/` imports nothing of `application/`, `infrastructure/`, `composition_root/`, `old/`, `shared_logging`, `os` or `time`; the documents are true.

## Rules that bind every task of this epic

- **`old/` is read, never edited or run, and never imported.** Copy a pure rule's body and adapt names, imports and shape; rewrite what mixed responsibilities (Q12-10, to be refined later).
- **No shims.** There is nothing at an old path. The check of a task is the new tests of its objects (`tests/domain/<object>/`), not the old suite, which cannot run.
- **Dependencies go one way** (layers in [domain-layout.md](domain-layout.md)); a rule needing two objects of the same layer goes to `operations/`.
- Package names use underscores (`base_objects`, `value_objects`, `model_set`, `agent_configuration`); every object folder re-exports its root class in `__init__.py`.
- **The data folders and the JSON schema do not change.** If an object seems to need a change there, stop and ask.
- **A new rule stricter than the schema or the old code is listed** in T-09.12 *Notes* with a test (T-09.3 adds some: see [T-09.1](T-09.1_decisions.md), "Consequence of 11").
- No log line, metric or span holds a tool argument or a tool answer; `Email`, `Username` and `HistoryEntry` hold personal data and the user's words and are never logged.
- **Nothing runs until `application/`, `infrastructure/` and `composition_root/` exist again.** No real call to a model or to the real service. Commit and push only when the maintainer asks.
- Use dated notes in history; correct documents that describe the present. Never describe as working something that is not.

## Open points

- **What the service does when the domain rejects a model answer** (for example a primary intent outside the schema's six, which the old code accepted): fail the call, clamp the value or retry. Not decided here; it belongs to the `application/` redesign (T-10), which is not planned yet.
- The `old/` reference may be refined later (Q12-10, "on the future will have refinement").
