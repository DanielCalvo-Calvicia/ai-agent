# Q18 — Agents as packs: delivery, code in a pack and trust

**Asked on 2026-12-22, not answered yet.** It prepares [PR-009](../../proposals/PR-009-agents-as-packs.md) (draft), the second of four proposals. It needs the answers of [Q17](Q17_agent-platform.md). Nothing is built.

Same format as Q01 to Q17: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question has my **default**, used if you write `Default` or leave it empty.

Previous questionnaire: [Q17](Q17_agent-platform.md). Questions numbered 1 to 10; the documents name them as `Q18-<n>`.

**Already decided (not asked again):** the default agent is always part of this project and never a separate repository; every other agent is a pack; a pack is complete in itself; the per-pack token for private repositories and the pack's minimal description with the variables it requires (ADR-025).

---

## A. Code inside a pack

1. **How does an agent's code travel with its pack?** ADR-025 describes a pack as configuration; an agent also has domain and application code.
   - [ ] A: the pack is a Python package that holds the agent's domain, application and resources, installed from its own repository
   - [ ] B: the pack stays configuration only and the agent's code lives in this repository, referenced by name
   - [ ] C: other: ______
   Why it matters: A is what makes agents addable without touching this repository, and it is also the choice that needs question 4; B is safe but every agent needs a change here.
   *Default: A.*
   A:Default

2. **Where is the robot agent while the platform is built?**
   - [ ] A: in this repository as a folder pack, until the separation is finished
   - [ ] B: moved to its own repository right after the separation
   Why it matters: moving it is a separate step that must not be mixed with the separation.
   *Default: A.*
   A:Default

3. **Is code from outside this repository allowed in the first stage?**
   - [ ] A: no; only packs placed in this repository (code reviewed in pull requests); packages from other repositories come after question 4 is settled
   - [ ] B: yes, from the start, from repositories you own
   Why it matters: a pack with code runs inside the service with access to models, tools and the user's words.
   *Default: A.*
   A:Default

## B. Trust

4. **How is a pack from outside trusted?**
   - [ ] A: an allowlist of allowed sources in the service's configuration, plus a pinned tag or commit per pack
   - [ ] B: signed packs, checked at start-up
   - [ ] C: A now, B later
   - [ ] D: nothing beyond using repositories you own
   Why it matters: ADR-025 postponed this to "before any installer"; with code in packs it is required before the first external pack.
   *Default: C.*
   A:Default

5. **What does a pack declare that it needs?**
   - [ ] A: the environment variables (as today), the MCP servers and the built-in tool families it uses, all checked at start-up
   - [ ] B: only the environment variables, as today
   Why it matters: A lets the service refuse a pack that asks for more than it was allowed.
   *Default: A.*
   A:Default

6. **Shared tools, isolated packs: what may a pack never do?** *Decided by you on 2026-12-22:* **tools can be shared**: two packs may declare and use the same tool server (one pack uses Dynamics, another uses Dynamics and Power BI), but the packs stay **separate and isolated**: one cannot read another.
   Today (checked in the code of the pack assembler): the same server name in two packs is accepted only if the two declarations are **identical**; if they differ in anything (even the allowed tools), the service refuses to start, because the tool layer is one for the whole service. Sharing therefore works with an identical copy of the declaration in each pack (duplication, as ADR-025 accepts), and a pack that wants a narrower list of tools from the same server is refused.
   Two things to answer:
   - **6a. How are shared servers declared?**
     - [ ] A: each pack keeps its own copy of the declaration and identical copies are accepted, as today (a change is made in every pack that has the server)
     - [ ] B: each pack may declare the same server with its own allowed tools, and the tool layer gives each pack its own view, so differing declarations are allowed (a change to the tool layer)
     - [ ] C: one shared declaration outside the packs (this makes packs depend on something outside them, against ADR-025)
   - **6b. What a pack can never do.** Candidates: change the engine's limits; read another pack's configuration, prompts or state; use a tool server it did not declare itself (even if another pack declared it); change the safety rules of another agent.
     - [ ] A: all of them are refused, and each one has a test
     - [ ] B: only those the architecture tests can enforce
   Why it matters: isolation is the rule that has to hold once packs carry code; whether a pack can reach a server only another pack declared is **not checked yet** (to verify in the code).
   *Default: 6a B, 6b A.*
   A:Default

## C. Running agents

7. **Where does an agent's code run?**
   - [ ] A: in the service's process, as today
   - [ ] B: in a separate process per agent
   Why it matters: B isolates a misbehaving agent and costs a lot of complexity; the coding agent runs commands, but those are the tools' business, not the agent code's.
   *Default: A; revisit if an agent needs stronger isolation.*
   A:Default

8. **Which agents are on in a given environment?** ADR-025 loads every pack found.
   - [ ] A: every pack found is loaded
   - [ ] B: an explicit list in the service's configuration says which agents are on; `default` is always on
   Why it matters: an agent that runs commands, like the coding agent, should not be loaded in an environment where it is not wanted just because its pack is present.
   *Default: B.*
   A:A

9. **Does a pack say which engine version it works with?**
   - [ ] A: yes, and the service refuses a pack built for another one
   - [ ] B: no
   Why it matters: an agent written against the engine's interfaces breaks silently when they change.
   *Default: A.*
   A:Default

10. **What must every agent pack carry?**
   - [ ] A: a README and its own tests, run in its own repository's CI
   - [ ] B: nothing extra
   Why it matters: a pack from another repository is not covered by this repository's suite.
   *Default: A.*
   A:Default
