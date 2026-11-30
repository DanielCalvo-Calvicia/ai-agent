# Q14 — Three modules: `engine`, `session_runtime` and `client_connection`

**Asked on 2026-11-24, answered by the maintainer and processed the same day** into [T-12.1](../../tasks/T-12_three-module-layout/T-12.1_decisions.md) (*Resolution*) and, once the work is done, `ADR-022` (written in T-12.23). Answers: 1 to 4, 8, 10, 12, 13 and 15 took the default; 5 and 9 the default with an addition (5: the generic response also returns tokens and metadata; 9: the default C); 6 C (the runtime decides retries and fallbacks); 7 A with the rule that a flow that is executing never changes; 11 the default, with the mount LATER; 14 B (one commit per task, no push); 16 there was no point 3; 17 nothing. The plan [T-12](../../tasks/T-12_three-module-layout/T-12_three-module-layout.md) was aligned the same day.

Same format as Q01 to Q13: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question says why it matters and has my **default**, which I use if you write `Default` or leave it empty.

Previous questionnaire: [Q13](Q13_application-layer.md). The plan is [PR-006](../../proposals/PR-006_engine-and-session-runtime-tree.md); the files that move are in [old-to-new.md](../../tasks/T-12_three-module-layout/old-to-new.md).

---

## A. Where the lines between the modules are

1. **Does `session_runtime` read `engine/domain` directly?** The declaration objects (profile, flow, step, model set, prompt, MCP server, the settings values) are written by the engine and read by the runtime.
   - [ ] A: yes, `engine/domain` is a **shared kernel**: the runtime imports those objects, but never anything else of the engine (its application and infrastructure are reached only through the doors)
   - [ ] B: no: the runtime gets **its own copies** of every declaration object, mapped at the door (about one object and one mapper more per kind, about 15 kinds)
   - [ ] C: A for the values (settings, names, errors) and B for profile, flow and step
   Why it matters: A is a folder move plus imports; B is real new code and every change of a declaration must be written twice. B is the only way the modules are fully separate.
   *Default: A. It is the one place where "three projects in one" bends, and the guard test names it.*
   A:Default

2. **Where do the LLM client and the MCP client live?**
   - [ ] A: in the **engine** (what the agent CAN DO); the runtime asks through its own `ModelPort` and `ToolsPort`
   - [ ] B: in the **runtime**; the engine holds only the declarations of the models and the servers
   - [ ] C: the LLM client in the engine, the MCP client in the runtime (or the reverse)
   Why it matters: with A the retries, the fallback models, the scope of the tools and the job follow-up are the engine's and the runtime never sees them; with B the engine has no technology to call a provider and the catalog cannot check that a model answers.
   *Default: A.*
   A:Default

3. **The name of the layer of `gateways/`** (application code that uses a port and adds a policy: retry, fallback, scope, wait budget; no technology). The Go project calls the same layer `application/services`.
   - [ ] A: rename it `services/` in T-12.6 (a pure rename; `layout_rules.py` and three tests change with it)
   - [ ] B: keep `gateways/`
   - [ ] C: another name: ______
   Why it matters: only readability. The word "gateway" is said to be confusing.
   *Default: A.*
   A:Default

4. **Does `movement/` stay in `session_runtime/domain/base_objects/session_objects/movement`?** It is the robot's body vocabulary (arm, direction, emotion, intensity, gesture, limits); only the runtime uses it.
   - [ ] A: stay in `session_objects`
   - [ ] B: its own folder of `base_objects`, next to `default_response` and `session_objects`
   *Default: A.*
   A:Default

## B. The answer of a model

5. **`GenericResponse` in the engine and `default_response` in the runtime.** The engine answers a model call with a generic response (text, raw JSON, token usage); the runtime turns it into the typed `Response` of the steps that are in the project today. Is that the intent?
   - [ ] A: yes, and the engine's object is called `GenericResponse`
   - [ ] B: yes, with another name: ______ (for example `ModelReply`)
   - [ ] C: no: the typed `Response` stays in the engine and "more specific responses" come later as siblings of it
   Why it matters: A and B change `LLMOutboundPort.ask`, the Vercel adapter and `ModelCaller` (T-12.12); C changes nothing now.
   *Default: A.*
   A:Default, but still needs to return tokens, metadata ...

6. **Who refuses a model answer that the domain does not accept?** Today the adapter reads the answer into a `Response` and a refusal raises there, so `ModelCaller` retries the same model and ends as `BAD_ANSWER` (never to the fallback models).
   - [ ] A: the runtime gives `ModelCaller` a **parse function**; a refusal still raises inside the engine's retry loop, so the behaviour is the same and the tests move unchanged
   - [ ] B: the engine only checks that the answer is JSON that follows the step's schema; a refusal by the runtime is **not retried**: the apology comes at once
   - [ ] C: the engine returns the generic response and the **runtime** retries the call itself
   Why it matters: A keeps the golden file and the tests; B and C change how many calls a bad answer costs.
   *Default: A.*
   A:C. The runtime is what decides if one call fails what model to use on the new request.

## C. Changing profiles, flows, steps and the rest while the service runs

7. **What a message in flight and a paused run see when the configuration changes.**
   - [ ] A: a message keeps the snapshot it started with; a paused run keeps its snapshot **while any pause refers to it** (the engine keeps up to 3 old snapshots, then discards the pauses of the oldest, with `discarded_pause`)
   - [ ] B: a message keeps its snapshot; a paused run resumes on the **current** one, and is discarded if its profile or flow no longer exists
   - [ ] C: only the current snapshot exists; a reload discards every pause
   Why it matters: A needs memory and a rule for the cap; B can resume a flow with steps that changed under it; C is the simplest and the harshest.
   *Default: A.*
   A:That can be. Only when all the flow is eded or it didnt start can be changed. During real flow execution cant be changed

8. **What a reload is allowed to do.** A new snapshot where `default` cannot run is refused and the old one stays (the rule of Q13-2 C, moved).
   - [ ] A: that rule only; any other profile with a problem is disabled and logged, the rest serve
   - [ ] B: strict: any problem refuses the whole reload
   *Default: A.*
   A:Default

9. **What triggers a reload.**
   - [ ] A: the **admin door** only (a call asks for it)
   - [ ] B: a **file watcher** only (`AI_AGENT_WATCH_CONFIG=1` to turn it on; off by default)
   - [ ] C: both, each off by default
   - [ ] D: none yet: the catalog and the reload are built and tested, the trigger comes later
   Why it matters: a watcher on a container whose files never change is a thread that does nothing; on a developer machine it is the whole point.
   *Default: C.*
   A:Defaut

10. **Can a definition be added, edited or removed through the service, and how is that door protected?**
    - [ ] A: yes, through routes under `/admin`, **present only when `AI_AGENT_ADMIN_TOKEN` is set**; the token is compared in constant time and never logged; a new variable (`.env.example`, `.env.github`, the deploy workflow, `environment-variables.md`)
    - [ ] B: yes, but only in code (no route): a client of the runtime can call the admin port; no HTTP
    - [ ] C: yes, routes always present, protected by the network only (the service is internal)
    - [ ] D: not now: only the reload (question 9) exists
    Why it matters: a route that changes what the robot may do is the most sensitive thing the service would offer; C is the cheapest and the riskiest.
    *Default: A.*
    A:Default

11. **Where does a changed definition live?** An upsert or a remove has to survive something.
    - [ ] A: it is **written to its file** under `resources/` (the same files the service loads): good on a developer machine; on K3s the container's files are lost when the pod restarts unless `resources/` is a mounted volume
    - [ ] B: **memory only**: the snapshot changes, the files do not; a restart goes back to the files
    - [ ] C: A, and the deploy mounts `resources/` as a volume (a change to `k8s/` and `docs/deployment/deployment.md`)
    Why it matters: with A on K3s without a volume a profile added through the door disappears at the next deploy without a sign; with B it is honest and temporary.
    *Default: A, with the limit written in `deployment.md`; the volume (C) is a later decision.*
    A:Default, but the moutn will be added later

12. **Removing a definition that another one uses** (a step that a flow lists, a flow a profile runs, a model set a profile names).
    - [ ] A: **refused**, with the list of who uses it (the assembly check says so)
    - [ ] B: allowed, and what uses it is disabled (the profile stops being served)
    - [ ] C: allowed with a `force` flag
    *Default: A.*
    A:Default

## D. How we work

13. **How the move is done.**
    - [ ] A: **task by task** as written in T-12 (T-12.4 to T-12.10 are the moves); each one is a `move_layout.py --apply`, the suite green, the golden file identical
    - [ ] B: one single move of everything, then fix; faster, a red suite for a day
    *Default: A.*
    A:Default

14. **Commits during the epic.**
    - [ ] A: nothing is committed until you ask (the rule of T-10 and T-11); the work stays on `feature_full_reorganitzation`
    - [ ] B: one commit per task, no push
    *Default: A.*
    A:B

15. **The real run at the end (T-12.24).** The fixed messages of `run_profile.py` on the real models cost about 1.28 USD in T-10.18, and one reload through the admin door would be tried against the real Dynamics service.
    - [ ] A: ask me again at T-12.24 (no real run before)
    - [ ] B: yes, run both when the checks pass
    - [ ] C: no real run in this epic: scripted tests only
    *Default: A.*
    A:Default

16. **Your point 3 for `session_runtime`.** Your list on 2026-11-24 stopped at "3)" with nothing after it. If there was a third change, write it here.
    A:Missinput, there is no 3

17. **Anything else about the layout** that the tree does not show well: ______
    A:No
