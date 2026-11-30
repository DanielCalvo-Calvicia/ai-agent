# Q13 — The application layer: what the service does when the stricter domain says no, and how to run the rewrite

**Asked on 2026-11-18, answered by the maintainer and processed the same day** into [ADR-021](../../decisions/ADR-021-application-layer.md) (accepted). Answers: 1 to 4 and 6 to 9 took the default (1 A, 2 C, 3 A, 4 A, 6 A, 7 A, 9 A) except 8 (A: no real run until the maintainer asks); 5 C, read as: keep `old/` until all the checks pass, then delete it; 10: stay on this branch, no pull and no push. It decides [T-10.1](../../tasks/T-10_application-layer/T-10_application-layer.md) and the open points that [T-09.12](../../tasks/T-09_domain-base-objects/T-09.12_verification.md) left for `application/`. The proposal it comes from is [application-layout.md](../../tasks/T-10_application-layer/application-layout.md) (tree, layers, old -> new, tests). **I decided everything that is not yours** (sync code, ports for the clock and the ids, no registry, keep "infrastructure never imports domain"... the list is section 1 of that document); only what changes what the service does, what it costs or how you work is asked here.

Same format as Q01 to Q12: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question says why it matters and has my **default**, the answer I assume if you do not answer. **Answering `Default` to every question is valid.**

Previous questionnaire: [Q12](Q12_domain-base-objects.md).

---

## A. What the service does when the stricter domain refuses something

The new domain checks sensible values (Q12-11 B). The old service accepted some things the new domain refuses (a primary intent outside the schema's six, a blank username, a tool with a blank name...). The domain only raises `InvalidValue` or `ConfigError`; **what the service does with it is yours**.

1. **A model answer that the domain refuses** (for example `intent.primary` is not one of the six). Today every `ValueError` is classified `bad_answer`, retried like any other failure up to `AI_AGENT_MAX_ATTEMPTS` (3) with the same prompt, and then the user hears an apology (`old/application/support/llm/failure.py`, `runner.py` `send`). Nobody decided that for domain errors; it just happened.
   - [ ] A: keep it: retry the same model up to the attempts, then the apology (no fallback model: the fallback is only for a lack of capacity, ADR-014)
   - [ ] B: A, and after the attempts the **fallback models** of the step are tried too (a different model may answer well; costs one more call per model)
   - [ ] C: a **repair retry**: the second try tells the model in a sentence what was refused ("`intent.primary` must be one of ...") without repeating its answer
   - [ ] D: **clamp or default** silently (an unknown intent becomes `unknown`...). I do not recommend it: it hides a model that is not following the schema, and it needs a rule per field
   Why it matters: every call already costs tokens; B and C spend more on a bad answer, D hides it.
   *Default: A. The schema is sent to the provider as a strict format, so a refused answer should be rare; if the first real run shows it is not, we change to B or C with data.*
   A: Default

2. **A file of the configuration that the domain refuses at start** (a profile with a bad key, a flow that lists a step twice...). Today "a profile with a problem is disabled and logged, the others serve" and the strict mode is for the tests and `check_agent.py` (`old/application/assembly/assemble.py`).
   - [ ] A: the same: disable only what uses the bad file, log it, serve the rest
   - [ ] B: strict: any problem stops the start (a broken file never reaches production)
   - [ ] C: A, but **the service does not start when the `default` profile is unusable** (a request with no profile runs `default`; Orchestrator asks `default` today, so the robot would be mute with no sign of it)
   Why it matters: with A a typo in `profiles/default.json` deploys a service that answers every message with `INVALID_PROFILE` and still says `/health` is fine.
   *Default: C. The pod then fails to start and the deploy shows it; the other profiles still degrade gracefully.*
   A:Default

3. **A request field the domain refuses** (an empty `message`, an empty `username`, a bad email, a blank `session_id`). The old service accepted a blank message and ran it. The new `HistoryEntry` refuses a blank message, so the run would fail **after** the models were paid; and the old `classify` would give the error code `BAD_ANSWER`, which is wrong for a bad request.
   - [ ] A: a **new `error_code` `INVALID_REQUEST`** (success `false`, an apology to say, the technical reason in `message`); the models are not called. This changes `docs/api/api.md` and `requirements.md` (one new code); Orchestrator must treat it like any other failure
   - [ ] B: no new code: a blank message is trimmed and refused with the existing `INVALID_INPUT`; a bad username or email on `start` is refused with `INVALID_INPUT` too
   - [ ] C: keep accepting blanks: a blank message runs and is not remembered; a blank username starts a session named by its id. Nothing changes for the client; the domain is not used as the rule
   *Default: A. A blank message is probably a failed speech-to-text; running a model on it costs money and says something odd.*
   A:Default

## B. What the models are told

4. **The text of the input of each step.** The old code sent `str({"user_goal": <object>, ...})`: **the Python `repr` of the domain classes**, for example `UserGoal(summary=Summary(value='goal summary'), expected_outcome=...)` and `<Domains.SYSTEM: 'system'>` (`old/tests/golden/flow_golden.json`). The prompts were written against that by accident. The new objects have another `repr`, so the text must be written on purpose (T-09.12 open point). The golden file changes either way.
   - [ ] A: **JSON of `to_dict()`** (`{"user_goal": {"summary": "...", "expected_outcome": "..."}, ...}`): the same shape the model is asked to write, short, stable, no class names
   - [ ] B: `str()` of the same plain data (Python look with single quotes): closest to the old text, no JSON
   - [ ] C: reproduce the old `repr` exactly: not possible (the classes are different) and I would not
   Why it matters: A and B change what every model reads. The prompts say nothing about a "Python dict" that I know of (I read no prompt for this), but the quality is proven only by a real run (Q13-8).
   *Default: A.*
   A:Default

## C. How we work

5. **What happens to `old/`** (it holds the only copy of the old behaviour and the golden file).
   - [ ] A: delete it in the last task (T-10.19), after the first real run passed; it stays in the git history
   - [ ] B: delete it when the scripted checks pass (T-10.16), before the first real run
   - [ ] C: keep it in the repository (not run, not imported)
   *Default: A.*
   A:C, will be deleted after all checks

6. **A script that makes the description of the layers.** `docs/architecture/domain.md` was made "by a script that is not in the repository" (T-09.12), so it will drift. For `application.md` I propose `scripts/describe_layers.py` that writes the tree sections of `domain.md` and `application.md` from the real files (the first sentence of each docstring), and a test that fails when a document differs from the files.
   - [ ] A: yes, for both documents
   - [ ] B: yes, only for `application.md`; `domain.md` stays as it is
   - [ ] C: no, hand-written
   *Default: A.*
   A:Default

7. **Two settings of a profile that were never applied.** `settings.history_turns` and `settings.max_mcp_calls_per_message`, and `initial_state`, are valid keys of `profiles/*.json` and are **checked**, but nothing reads them when a message runs (`old/application/assembly/assemble.py`; `SessionService` uses only `AI_AGENT_HISTORY_TURNS` and `max_mcp_calls()` only the variable). No profile uses them, so applying them changes nothing today. The format of the files cannot change (Q12-13).
   - [ ] A: apply them: the profile's number wins over the variable, `initial_state` goes into the state before the first step
   - [ ] B: keep them reserved (checked, not applied) and say so in `docs/`
   *Default: A. A key that is accepted and ignored is how a mistake stays hidden.*
   A:Default

8. **The first real run (T-10.18) costs money** (T-06.2 gave 14 messages with tickable points). I run nothing against a model without your yes; this fixes how far to go when the application is ready.
   - [ ] A: none until you ask; the scripted tests are the only proof
   - [ ] B: one message per profile on the model set the profile names (9 profiles), and the same message before and after only for the steps whose input text changed (Q13-4)
   - [ ] C: the 14 messages of `tests/manual/profile_messages.json` on every profile, before and after
   *Default: B.*
   A:A

9. **A tool that the stricter domain refuses** (an MCP server lists a tool with a blank name or with parameters that are not an object). The old code passed whatever the server said.
   - [ ] A: skip that tool, log its server and a count (never its text), and go on with the others
   - [ ] B: skip the whole server for this message
   - [ ] C: fail the message
   *Default: A.*
   A:Default

10. **Branch and pull request.** T-09 is one pull request to `feature` when you ask (decision 16 of T-09.1) and sits on `feature_full_reorganitzation`. T-10 is about 19 tasks and nothing runs until T-10.14.
    - [ ] A: the same branch, one pull request for T-09 and T-10 together at the end
    - [ ] B: open the T-09 pull request now; T-10 on a new branch from it
    - [ ] C: one pull request per layer of T-10
    *Default: B. T-09 is finished and tested; a review of 196 files should not wait for the rest.*
    A:Dont pull or push, just continue working on this branch

---

## Not asked (decided; shout if you disagree)

Sync code; ports for the clock, ids and randomness; constructor injection instead of module globals; no step registry; `ToolActivityPort` instead of module-level functions; the tools of a call passed to `ask`; one `Request` builder; no `TextRequestDTO`; the correlation id read by the HTTP adapter; no `os.chdir`; the rule "`infrastructure` never imports `domain`" is kept (four re-export files); `SessionRegistry` with a lock; a request with no profile still runs `default`; `/available` still only checks that a provider is configured. The reasons are in section 1 of [application-layout.md](../../tasks/T-10_application-layer/application-layout.md).
