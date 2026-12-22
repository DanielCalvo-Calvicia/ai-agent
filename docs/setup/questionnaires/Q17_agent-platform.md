# Q17 — Agent platform: a shared engine and independent agents

**Asked on 2026-12-22, not answered yet.** It prepares [PR-008](../../proposals/PR-008-agent-platform.md) (draft), the first of four proposals; the order is in that document. Nothing is built.

Same format as Q01 to Q16: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question says why it matters and has my **default**, which I use if you write `Default` or leave it empty.

Previous questionnaire: [Q16](Q16_resource-packs.md). The questions are numbered 1 to 13; the documents name them as `Q17-<n>`.

**Already decided (not asked again):** the engine provides capabilities and each agent owns its domain; the engine imports no agent and no agent imports another; the robot agent keeps working unchanged; there is a `default` agent, always part of this project, with its own domain and application, that also serves as the reference for new agents; every other agent is a pack; the coding agent is not implemented in this work; the migration is incremental in seven phases and the audit plan is approved by you before any change.

---

## A. Structure

1. **Do the three modules stay?** Today there are three (engine, session runtime and client connection, ADR-022). Your layout puts sessions and execution inside the engine, which would merge the session runtime into it.
   - [ ] A: the three modules stay; agents are added next to them; the engine and the session runtime keep their generic roles, and what is robot-specific moves out into the robot agent
   - [ ] B: the session runtime is merged into the engine, as in the requested layout
   - [ ] C: other: ______
   Why it matters: B reverses part of ADR-022, which was finished in November, and moves hundreds of files; A reaches the same separation with a much smaller move because the real gap is the robot code inside the runtime.
   *Default: A.*
   A:Default

2. **Where does the decision of question 1 get written?**
   - [ ] A: a new ADR written at the end of the audit (phase 1), with the evidence from the inventory
   - [ ] B: decided here and recorded in the plan only
   Why it matters: whichever you choose changes a decision that is already accepted, so it needs a record.
   *Default: A.*
   A:Default

3. **Where do the agents live in the repository?**
   - [ ] A: a top-level folder for agents, one subfolder per agent with its domain, application and resources
   - [ ] B: inside the session runtime
   - [ ] C: other: ______
   Why it matters: it is the shape of every later agent; A is the one you asked for.
   *Default: A.*
   A:Default

4. **The robot-specific code that sits in the runtime today** (the state shapes and code steps for movement and gestures).
   - [ ] A: it moves into the robot agent, and the engine gets a generic way for an agent to give it code steps and state shapes
   - [ ] B: it stays where it is and is only fenced by architecture tests
   Why it matters: B is cheaper but leaves the engine knowing about robots; A is the real separation and the main work of phase 4.
   *Default: A.*
   A:Default

5. **How does an agent give its code to the engine?**
   - [ ] A: explicitly, by the composition root (a list of the agents, each registering what it offers)
   - [ ] B: by discovery (the engine searches folders or entry points)
   Why it matters: you asked to avoid unnecessary plugin systems; B is only needed for agents delivered as packages (Q18).
   *Default: A.*
   A:B

## B. The default agent and the others

6. **What does the default agent own as its domain?** Today the default pack holds the profiles `default`, `identification` and `chat`.
   - [ ] A: general conversation and identification of what the user wants (the small concepts those profiles share), nothing about robots
   - [ ] B: only the minimal skeleton needed to be an example agent, with its profiles as configuration
   - [ ] C: other: ______
   Why it matters: it must be small enough to serve as a reference and real enough to be an agent.
   *Default: A.*
   A:Default

7. **Its two roles** (the agent that must always run, and the example to imitate).
   - [ ] A: one agent for both roles; it is kept small on purpose
   - [ ] B: `default` stays the always-on agent, and a separate minimal template agent is kept for new agents to copy
   Why it matters: if the always-on role makes it grow, it stops being a good example.
   *Default: A, as you decided; B only if it grows.*
   A:Default

8. **Is Dynamics an agent of the platform?** Today it is a pack of profiles that use the shared flow code, with no domain code of its own.
   - [ ] A: yes, a third agent with its own domain and application
   - [ ] B: no, it stays a configuration pack used through the default agent's behaviour until it needs its own code
   - [ ] C: decide later
   Why it matters: it decides what phase 4 isolates and how many agents the first tests assemble.
   *Default: B.*
   A:Default

9. **Does the client API change?** A request already names a profile as pack and profile.
   - [ ] A: no change; the agent is the pack that owns the profile
   - [ ] B: a new field that names the agent
   Why it matters: A keeps the contract Orchestrator and the web page already use.
   *Default: A.*
   A:Default

## C. Safety net and order

10. **The regression baseline.**
   - [ ] A: the whole existing suite before and after, with the golden file unchanged except for the profile names that T-15 changes on purpose
   - [ ] B: A, plus one real-model run of the robot profiles at the end (I ask first)
   Why it matters: you asked that regression safety is never claimed without running the tests.
   *Default: A; B only if you approve the cost.*
   A:Default

11. **How strict are the new architecture tests?**
   - [ ] A: strict from the day they are added (any forbidden import fails the suite)
   - [ ] B: report only at first, strict when the move is finished
   Why it matters: the existing architecture tests are strict; B leaves a window where a violation passes.
   *Default: A.*
   A:Default

12. **Where does the work stop for your review?**
   - [ ] A: after the audit plan (phase 1) and after the robot agent is isolated (phase 4)
   - [ ] B: only after the audit plan
   - [ ] C: after every phase
   Why it matters: phase 4 is the one that can break the robot agent.
   *Default: A.*
   A:Default

13. **When does it start, in relation to T-15?**
   - [ ] A: the audit (phase 1, documents only) can start now; the changes wait for the review that T-15 already has after its ninth task
   - [ ] B: nothing starts until T-15 is finished
   Why it matters: the audit changes nothing, and T-15 decides the shape of the packs that the audit has to map.
   *Default: A.*
   A:B
