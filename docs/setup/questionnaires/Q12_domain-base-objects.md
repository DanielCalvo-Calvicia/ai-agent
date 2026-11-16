# Q12 — The domain layer as base objects, written from scratch: names, declarations and how to work with `old/`

**Asked on 2026-11-16, rewritten the same day for a fresh start; answered by the maintainer and processed on 2026-11-16** into [T-09.1](../../tasks/T-09_domain-base-objects/T-09.1_decisions.md), [ADR-020](../../decisions/ADR-020-domain-base-objects.md) (accepted) and the rewritten T-09 tasks. Fifteen answers took the default; four did not: 6 (B), 8 (B, `AgentConfiguration`), 10 (default, to be refined later) and 11 (B, sensible ranges). It decides [T-09.1](../../tasks/T-09_domain-base-objects/T-09.1_decisions.md) and whether [ADR-020](../../decisions/ADR-020-domain-base-objects.md) (proposed) is accepted. **The first version of this questionnaire assumed a move with a shim at every old path and the suite green after every task. That changed:** the same day `application/`, `composition_root/`, `domain/` and `infrastructure/` were moved into `old/` (staged with `git mv`, not committed), so the new code starts in an empty place. Nothing imports from the new paths yet, and the old code cannot run from `old/` as it is.

Same format as Q01 to Q11: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question says why it matters and has my **default**, the answer I assume if you do not answer. **Answering `Default` to every question is valid.**

The agreed layout is [domain-layout.md](../../tasks/T-09_domain-base-objects/domain-layout.md); the plan is epic [T-09](../../tasks/T-09_domain-base-objects/T-09_domain-base-objects.md), which still describes the move version and **will be rewritten when you answer** (no shims, no "tests green after every task", a new way to check each object).

Previous questionnaire: [Q11](Q11_fast-tool-path.md).

How T-09.1 maps to this file: its questions 1 to 10 become Q12-1 to Q12-9 (the ones that still apply; the file-rename question disappeared because nothing is renamed any more) plus the new ones below.

---

## A. Names and shapes (the domain itself)

1. **The request object: `Request` or `Payload`?** `Payload` is the class in `old/`. Nothing has to be renamed now, so the name is free. The HTTP DTOs end in `DTO` (`MessageReceivedRequestDTO`), so the clash I worried about before is small.
   - [ ] A: `Request` (file `llm/request/request.py`, the name of the layout)
   - [ ] B: keep `Payload`
   - [ ] C: another name (write it)
   *Default: A.*
   A:Default

2. **`Intent` in `llm/_shared`.** The request and the response both carry an `Intent`, so it cannot live inside `llm/response` without `llm/request` importing `llm/response`. The JSON schema does not change.
   - [ ] A: yes, `llm/_shared/intent/`
   - [ ] B: no: keep it in `llm/response/intent/` and let `llm/request` import it
   *Default: A.*
   A:Default

3. **`Flow` and `Step` as declarations.** In `old/` they hold functions tied to the runner (`build_steps`, `jump_after`) and to the MCP port. In the new domain they are only names, lists and limits; the part that builds and runs them is written later with `application/`. Before, this needed an adapter in the old `application/`; now there is nothing to adapt, so it costs nothing.
   - [ ] A: yes, declarations only
   - [ ] B: no: `Flow` and `Step` also carry what runs them (then they cannot live in the domain; the layout changes)
   *Default: A.*
   A:Default

4. **Typed objects and serialization.** The domain holds typed objects (`StepDefinition`, `Profile`, `Flow`...), never a raw `dict`. Something has to turn a JSON file or a model answer into those objects, and back (`to_dict`, `to_openai_dict`).
   - [ ] A: the domain has no `from_dict` or `to_dict`; mappers in `application/` do it (the domain stays pure data; the old `Payload.to_dict` and `ToolDefinition.to_openai_dict` move to a mapper)
   - [ ] B: a domain object may have `to_dict` and `from_dict` for its own fields (pure, no I/O); the JSON file reading stays in `application/`
   Why it matters: it decides whether `llm/response/helpers/from_model_json.py` stays in the domain (B) or goes out (A).
   *Default: B. It is pure code, and the schema is part of the domain's meaning.*
   A:Default

5. **Which object holds `SessionMetrics`?** It records every LLM call. In `old/` it is not a field of the user session, and I have not found its holder.
   - [ ] A: `session/entities/` until the new session service says otherwise
   - [ ] B: `llm/_shared/` (one metrics object shared by every session)
   - [ ] C: you know where it belongs (write it)
   *Default: A.*
   A:Default

6. **Single-value objects.** `temperature`, `top_p` and `max_tokens` are one number each.
   - [ ] A: only `<object>/<object>.py`, no empty `value_objects/` folder
   - [ ] B: the same folder shape as every other object, with an empty `value_objects/`
   *Default: A.*
   A:B

7. **`ProfileMismatch` and the pause refusal.** In `old/`, the runner raises `ProfileMismatch` when the waiting run belongs to another flow. The session check returns a refusal `profile_mismatch` when the pause id matches but the profile differs.
   - [ ] A: two things: the exception in `profile/errors`, the refusal value in `session/value_objects`
   - [ ] B: one: the same `ProfileMismatch` everywhere
   *Default: A.*
   A:Default

8. **The name `Agent`.** It is the registry of profiles, flows, step definitions and prompts, plus the assembly report. Nothing has to be renamed now, so this is free too.
   - [ ] A: keep `Agent` (the folder is `agent/`)
   - [ ] B: `AgentConfiguration`
   - [ ] C: `ServiceCatalog`
   - [ ] D: another name (write it)
   *Default: A.*
   A:B

9. **`mcp_context` parts.** It has three: `server_id`, `tool_name`, `parameters`.
   - [ ] A: flat: `mcp_context.py` plus `mcp_server_id.py`, `mcp_tool_name.py`, `mcp_parameters.py`
   - [ ] B: nested: a `value_objects/mcp_context/` folder holds the three
   *Default: A.*
   A:Default

## B. How to work from a fresh start

10. **How code comes over from `old/`.** `old/` is the only copy of the working behaviour. The pure rules (the motion validator's limits, failure classification, the pause check, the token check, the gesture builder, the action tree) are tested and correct.
    - [ ] A: copy a pure rule's body from `old/` into its new file and adapt only the names, imports and shape; `old/` stays the reference of behaviour
    - [ ] B: rewrite every file from the layout, using `old/` only to read
    - [ ] C: A for pure rules, B for anything that mixed responsibilities (`FlowState`, `failure.py`, `model_selection.py`)
    *Default: C.*
    A:Default, on the future will have refinement

11. **How strict the new value objects are.** Some schema properties have no class in `old/` (`confidence`, `tone`, `length`, `required_servers`...).
    - [ ] A: only what the schema says (enums, types); no rule of my own
    - [ ] B: also sensible ranges (for example `confidence` between 0 and 1)
    Why it matters: B can later reject a model answer that the old service accepted, so behaviour would differ from `old/`.
    *Default: A.*
    A:B

12. **The tests.** `tests/` (about 1,600 tests) still imports `application`, `domain` and `infrastructure`, so it fails at import today.
    - [ ] A: move `tests/` to `old/tests/` as a reference, and write new tests under `tests/` next to each new object (`tests/domain/<object>/`), porting the cases that still apply; the layer, shape and schema tests of T-09.2 come first
    - [ ] B: keep `tests/` where it is and fix its imports object by object as the new code appears
    - [ ] C: leave it broken until the whole rewrite exists
    *Default: A. The old test cases are a list of behaviours to preserve, not code to repair.*
    A:Default

13. **The data folders at the root.** `config/`, `flows/`, `profiles/`, `step_defs/`, `model_sets/`, `prompts/`, `schema/`, `mcps/` stay where they are.
    - [ ] A: they are a contract: their format and the schema do not change in T-09 (the new domain must read the same files); a change goes to a later epic
    - [ ] B: they may change when the new objects need it (say which)
    *Default: A, so the profile hashes and the golden file stay comparable.*
    A:Default

14. **Does anything need to run during the rewrite?** Today nothing can run: the service, the scripts and the Docker image all import from the old paths. The deployment is switched off (`DEPLOY_ENABLED` is `false`).
    - [ ] A: nothing runs until the new `application/`, `infrastructure/` and `composition_root/` exist; `old/` is only read
    - [ ] B: `old/` must stay runnable as a reference (I would put it on the Python path under its own name; the imports inside `old/` would need a prefix)
    Why it matters: B needs a change to every import inside `old/`; A is the cleanest break.
    *Default: A.*
    A:Default

15. **The documents that now describe code that is not there.** `CLAUDE.md`, `README.md` and `docs/architecture/` describe the old layout, and their commands (`composition_root\main.py`, `pytest tests`) cannot run.
    - [ ] A: add a short dated note at the top of `CLAUDE.md` and `README.md` ("fresh start, code in `old/`, new layout in T-09") and rewrite the rest at the end of each layer (T-09.11)
    - [ ] B: leave them until the end of T-09
    - [ ] C: rewrite them now
    *Default: A, so nobody follows a command that no longer works.*
    A:Default

## C. Commits, branches and the rest

16. **Commits and the pull request.** The move to `old/` is staged, not committed; the branch is `feature_full_reorganitzation` (from `origin/feature`).
    - [ ] A: commit the move to `old/` first as its own commit (so the history shows "everything is in `old/`"), then one commit per task; one pull request to `feature` when T-09 is done
    - [ ] B: as A, but a pull request per group of tasks
    - [ ] C: you commit yourself; I only prepare
    *Default: A. I commit only when you ask.*
    A:Default

17. **The uncommitted edits of T-08.4.** `direct_call.py` (now `old/application/support/tools/direct_call.py`), the T-08.4 task file, `test_fast_flow.py` and `test_read_only_tools.py` are modified and not committed.
    - [ ] A: commit them in the move commit, as part of `old/` (they are the last state of the old code)
    - [ ] B: commit them first, on their own, before the move, so the old code is complete in history
    - [ ] C: discard them (say so explicitly)
    *Default: B.*
    A:Default

18. **The redesign of `application/`.** You said it comes after the domain.
    - [ ] A: not planned now; I write its epic (T-10) when T-09 is done
    - [ ] B: write a stub epic T-10 now so the dependency is on the board
    *Default: A.*
    A:Default

---

When you finish: say "Q12 answered". I write the answers into the *Resolution* of T-09.1, set ADR-020 to accepted, **rewrite the T-09 tasks for the fresh start** and mark the row of the [index](00_README.md) as processed.
