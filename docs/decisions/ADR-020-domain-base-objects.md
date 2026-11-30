# ADR-020 — The domain layer is a set of base objects (`domain/base_objects/<object>/`) with one-way layers, plus `operations/`, written from scratch

**Status:** Accepted (2026-11-16, by the maintainer in [Q12](../setup/questionnaires/Q12_domain-base-objects.md); epic [T-09](../tasks/T-09_domain-base-objects/T-09_domain-base-objects.md)). **Built on 2026-11-16 and 2026-11-17** (T-09.1 to T-09.9; see *What was built* below). It changes where objects live and splits some classes by responsibility; the data folders and the JSON schema do not change. The layout is [domain-layout.md](../tasks/T-09_domain-base-objects/domain-layout.md).

## Context

`domain/` held 55 files grouped by kind (`entities/`, `value_objects/`, `errors/`) and by the LLM call (`llm_request`, `llm_response`). The objects the service is about were not there: `Flow`, `Step`, `AssembledProfile`, `Agent`, `FlowState`, `PausedRun`, `UserSession`, `PromptOverride`, `SchemaRef` and the model-set data lived in `application/`, mixed with the code that runs them. Reading the code for this decision found:

- `Flow` and `Step` hold functions bound to `PhaseRunner` and `McpToolsPort`, so they could not be domain objects as they were.
- `FlowState` has seven responsibilities (data, load, convert, confirm, pause rules, prompt text, reply).
- `failure.py` and `model_selection.py` mix pure rules with `os.environ` and `sleep`.
- `Payload` imports a response object (`Intent`) and needs `SelectedModel` and `ToolDefinition`, so a layout that puts models or tools above the LLM objects would be circular.
- Several schema properties (`confidence`, `tone`, `length`, `required_servers`...) have no class.

The first plan moved the code piece by piece with a shim at every old path. On 2026-11-16 the maintainer moved `application/`, `composition_root/`, `domain/` and `infrastructure/` into `old/` instead, to start from a fresh place.

## Decision

1. The domain is `domain/base_objects/<object>/` and `domain/operations/`. Each base object has its **root file named after the folder** and **both `value_objects/` and `entities/`, even when empty**; `helpers/` and `errors/` when needed. The objects of `llm/response/` have one value object per schema property; every object of `llm/request/` has the same shape.
2. **Layers go one way**, checked by a test: `_shared` < `llm/_shared`, `prompt`, `movement`, `user` < `llm/request`, `llm/response` < `model_set`, `mcp` < `step` < `flow` < `profile` < `agent_configuration`, `session` < `operations`. `llm/request` and `llm/response` never import each other; `Intent`, `SelectedModel` and the provider ids are in `llm/_shared`.
3. **The domain is data and pure rules.** `Flow`, `Step` and `Profile` are declarations that run nothing; what builds and runs them is written with `application/` later. No file, variable, logging or sleep in the domain.
4. A domain object may have `to_dict` and `from_dict` for its own fields (pure, no I/O); reading JSON files stays outside.
5. A rule that needs two objects of the same layer goes to `operations/`. A class that mixes responsibilities is split by responsibility, one file each.
6. `session` and `user` are base objects; the pause of a session (id, profile, run) is one object with its own rule, `resolve_pause`.
7. The request object is `Request`; the registry of the configured service is `AgentConfiguration` (folder `agent_configuration/`).
8. **Written from scratch, `old/` as reference.** The body of a pure rule is copied and adapted; what mixed responsibilities is rewritten. There are no shims. The old code is read, never edited, run or imported.
9. **The data folders are a contract** (`config/`, `flows/`, `profiles/`, `step_defs/`, `model_sets/`, `prompts/`, `schema/`, `mcps/`): their format and the schema do not change; every real file loads into its typed object.
10. **New value objects check sensible ranges, not only the schema.** The rules of T-09.3 that are stricter than the old code are listed in T-09.1, "Consequence of 11" (a primary intent is one of the schema's six, an email has the shape name@domain, a count of tokens or a cost is not negative...). *Corrected 2026-11-17:* the first text named `confidence` between 0 and 1, but the schema already says so and the old `Intent` already checked it.

## Consequences

- `old/` is the only copy of the working behaviour. Nothing runs (service, scripts, Docker image) until `application/`, `infrastructure/` and `composition_root/` exist again; `old/tests` is a list of behaviours to preserve, not code to repair. New tests are written per object under `tests/domain/`.
- The four guard tests (layers, shape, schema, purity) are the checklist of the work.
- **Decision 10 makes the domain stricter than the old service in the places T-09.1 lists** (for example a primary intent outside the schema's six, which the old code accepted). What the service does with a rejected model answer is not decided here: it is an open point of the `application/` redesign (T-10, not planned yet).
- Package names use underscores; the new file names are the final ones (`action_id`, `task_domain`, `next_step_status`...), nothing is renamed later.
- The documents of the other layers keep a "code in `old/`" note until their redesign.

## What was built (2026-11-17)

The domain had 218 modules (198 in 14 base objects, 20 in `operations/`) and has 196 since the helpers tied to one object became methods (176 and 20) and 1968 tests under `tests/domain/`; every real file of the data folders loads into its typed object and is written back exactly as it is. Described in [docs/architecture/domain.md](../architecture/domain.md). What differs from the plan above, each in its task file:

- **`Flow`, `Step` and `Profile` are declarations**, as decided; a profile that lists its own steps holds an anonymous `Flow` named like the profile (T-09.7). `FlowState` is data only and its seven responsibilities are nine functions in `flow/helpers/` (T-09.6).
- **`SessionMetrics` is in `session/entities/` as data only**; the roll-ups are `operations/metrics` (T-09.8, T-09.9).
- **Ids are not made in the domain** (`SessionId`, `PauseId`): the application makes them.
- **`operations/` returns reports instead of raising:** the assembly checks give an `AssemblyReport`, so one wrong profile disables only itself; `raise_on_errors` is the strict mode (T-09.9).
- **`check_response_schema` stayed a test tool** (`tests/architecture/domain_guard/layout_rules.py`): it reads files, which an operation may not do.
- **Cross-object checks live in `operations/assembly`**, not in the objects: a flow lists declared steps, a model set names steps that have a model, a profile's overrides name steps of its flow, and so on (T-09.6, T-09.7, T-09.9).
- **`session` may import `mcp`** (`SessionMetrics` holds `ToolCallRecord`), and `step` may import `model_set` and `mcp`: the table of layers in `layout_rules.py` was widened in T-09.6 and T-09.8.
- **The rules stricter than the old code** are listed in each task file and gathered in T-09.12.
- **`entities/` is optional (2026-11-17, after T-09.12).** Decision 1 said `value_objects/` and `entities/` exist even when empty. An empty `entities/` is clutter (`user` and `step` have none), so the guard now requires only `value_objects/`; `entities/`, `helpers/` and `errors/` exist when the object has something for them.
- **A function tied to one object is its method (2026-11-17, after T-09.12).** The first plan put the rules of `FlowState`, the reading of a `Response`, the token and input checks, the profile hash and the pause rule in `helpers/` files. Each of them works on ONE value object or entity, so it moved into it (`FlowState.confirm`, `Response.from_model_json`, `TokenHash.matches`, `InputNeeds.accepted`, `Profile.compute_hash`, `Session.resolve_pause`, `PromptOverride.apply`, `SpeechRate.seconds_for`, `ModelSet.from_file`, `Action.block_mcp_calls`, `DirectCall.of_action`, `FlowResult.as_response`, `PauseConditionName.holds`, `Email`). `helpers/` keeps only what is not attached to one object: a function over plain data or a collection (`strip_markup`, `with_outputs`, `has_contract_shape`), over a possibly missing object (`read_only_refusal`, `decide_access`) or over several objects (`new_state`, `result_builders`). This replaces the sentence of decision 5 that said a class that mixes responsibilities is split into files by responsibility: it is split by responsibility inside the class when the pieces are small and tied to it, and in `helpers/` only when they are not.

Dropped from the first plan: `StepDefinition`, `StepInfo`, `retry_rule`, `result_source` (a step is a `Step`, `retry_on_status` is a bool of `StepRef`, `result_from` a `StepName`), `step_activity` as an object (a table of `operations/failure`).

## Open points

The `old/` reference may be refined later (Q12-10). The redesign of `application/` and `infrastructure/` is a later epic.

*Note 2026-11-18 (T-10.20):* the domain has 197 modules and 1992 tests: the application asked for `ToolAnswer`, `FlowState.items_to_ask` and `take_inputs`, `Movement.from_model_item` and `Request.for_step` (requests R1 to R5 of the layout of T-10); `Response.to_dict` was proved to be the sections only (R6).
