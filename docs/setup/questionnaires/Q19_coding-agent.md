# Q19 — The coding agent

**Asked on 2026-12-22, not answered yet.** It prepares [PR-010](../../proposals/PR-010-coding-agent.md) (draft), the third of four proposals. It needs [Q17](Q17_agent-platform.md) and [Q18](Q18_agents-as-packs.md). Nothing is built.

Same format as Q01 to Q18: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question has my **default**, used if you write `Default` or leave it empty.

Previous questionnaire: [Q18](Q18_agents-as-packs.md). Questions numbered 1 to 20; the documents name them as `Q19-<n>`.

**Already decided (not asked again):** the model reasons and the code executes; the agent is light (no new services, databases or multi-agent design); it is language-independent; a small local model on an 8 GB GPU is the reference, Ollama first; safety is part of the first version and comes before writing files or running commands; the loop is not imposed by the engine; the knowledge projects are in [Q20](Q20_knowledge-sources.md).

---

## A. Use and scope

1. **How is a task given to the agent?**
   - [ ] A: through the service's existing HTTP API (the client and the web page)
   - [ ] B: also through a command-line tool
   Why it matters: B is another way in with its own safety and session handling.
   *Default: A.*
   A:Default

2. **How is the workspace chosen?**
   - [ ] A: per session, sent by the client and checked against a list of allowed root folders in the service's configuration
   - [ ] B: one fixed workspace in the configuration
   - [ ] C: any folder the user can write
   Why it matters: it is the first safety boundary; C is the riskiest.
   *Default: A.*
   A:Default

3. **Which languages are used to test it first?** Choose any: [ ] Python  [ ] Go  [ ] Node.js / TypeScript  [ ] C# / .NET  [ ] Java  [ ] Rust  [ ] C / C++  [ ] other: ______
   Why it matters: they become the sample repositories of the tests and the first language knowledge projects.
   *Default: Python, Go and Node.js.*
   A:Default

4. **Where do commands run?**
   - [ ] A: as normal Windows processes, confined and limited
   - [ ] B: inside WSL2
   - [ ] C: inside a container
   Why it matters: B and C isolate better and add setup; A is the simplest and relies on the controls of the safety step.
   *Default: A first; B or C later if needed.*
   A:Default. Docker is needed.

## B. The loop and its limits

5. **Where does the loop live?**
   - [ ] A: in the coding agent's own application code, using the engine's mechanics (limits, cancellation, events)
   - [ ] B: as a new kind of step in the existing flow system
   - [ ] C: a separate runner next to the flow runner
   Why it matters: PR-008 says the engine does not impose one loop; A keeps the engine generic.
   *Default: A.*
   A:Default

6. **What are the limits of one task?**
   - [ ] A: 40 iterations, a 5-minute slice and 30 commands
   - [ ] B: other: ______
   Why it matters: small local models are slow; the limits decide when the agent reports and asks to continue.
   *Default: A.*
   A:Default

7. **How are long tasks handled?**
   - [ ] A: in slices; at the end of a slice the agent asks and the client sends "continue" (no change to the API)
   - [ ] B: in the background, with the client asking for progress (changes the API)
   - [ ] C: A first, B later
   Why it matters: a message is a synchronous request today.
   *Default: C.*
   A:Default

8. **Which actions need your approval?**
   - [ ] A: installing or changing dependencies, any command outside the known build, test and lint commands, and any commit
   - [ ] B: every command
   - [ ] C: only what the safety policy denies
   Why it matters: it sets how autonomous the agent feels and how safe it is.
   *Default: A.*
   A:Default

9. **May the agent edit files without asking?**
   - [ ] A: yes, inside the workspace, always on a working branch with a checkpoint
   - [ ] B: it asks before the first write of each task
   Why it matters: edits are reversible only if the starting state is known.
   *Default: A.*
   A:Default

10. **What does the agent do with Git?**
   - [ ] A: works on its own branch, saves checkpoints as commits there, never pushes
   - [ ] B: never commits; it only leaves changes in the working tree
   - [ ] C: commits and pushes after approval
   Why it matters: changes that existed before the task must never be lost.
   *Default: A.*
   A:Default, but it can push if the user tells it

11. **What happens when the agent deletes a file?**
   - [ ] A: it is moved to a trash folder inside the workspace
   - [ ] B: deleting is refused
   Why it matters: protection against irreversible loss.
   *Default: A.*
   A:Default, it can delete multiple times, so it needs to add to the name of the file/folder a timestamp YYYYMMDD_<hours>_<minutes>_<sec>.

## C. Models and context

12. **Which local models do you want it tested with?** Write names, or `Default` to let the evaluation choose.
   Why it matters: tool calling by small models is the biggest unknown; the choice comes from tests on your GPU, not from guessing.
   *Default: none chosen now; the evaluation step decides.*
   A:Default

13. **What context size is the starting target?**
   - [ ] A: 8k tokens
   - [ ] B: 16k tokens
   - [ ] C: start at 8k and raise it by measurement
   Why it matters: more context costs video memory and speed.
   *Default: C.*
   A:Default

14. **Which parts of the agent's work may use a cloud model?** *Clarified by you on 2026-12-22:* the model is chosen **per step** (as in every profile today), so the agent is **not required to run 100 % on a local model**: a step that needs more reasoning can use a cloud model and the rest can stay local. This is not a fallback but a choice per step.
   - [ ] A: any step may name a cloud model, and the choice is only configuration
   - [ ] B: A, and every step also declares whether it may be sent the user's code, so a cloud model is refused for a step that must not see code (checked at start-up)
   - [ ] C: only local models
   Why it matters: a cloud model sees whatever the step is given (files the agent read, diffs, test output, possibly secrets) and costs money. B turns that into a rule the service checks instead of a habit; A leaves it to whoever writes the configuration. If the loop lives in the agent's own code (question 5), its parts (for example the main loop, summarising the context, reviewing the final diff) have to be configurable per step in the same way.
   *Default: B.*
   A:Default

15. **Real-model tests with the local model.**
   - [ ] A: I may run them without asking each time (no money, only GPU time)
   - [ ] B: I ask first, as the project rule says for real models
   Why it matters: the project asks before running real models.
   *Default: B.*
   A:Default

## D. Safety

16. **May commands use the network?**
   - [ ] A: yes, with approval for installers and anything that downloads
   - [ ] B: no network at all
   - [ ] C: only hosts on an allowed list
   Why it matters: a command can use the network even if the agent has no network tool, and Windows has no simple way to block it without a firewall rule or a container.
   *Default: A.*
   A:Default

17. **Which files can the agent never read or write, even inside the workspace?** Proposed: environment files, private keys and certificates, credential folders, and the repository's internal version-control folder (written only through the version-control tools). Add or remove: ______
   *Default: the proposed list.*
   A:Default, but the .env.example and .env.github are exceptions

18. **What does Langfuse receive from this agent?** It receives prompts and answers today.
   - [ ] A: nothing
   - [ ] B: only counts, timings and costs, no content
   - [ ] C: everything, as other agents
   Why it matters: the content would be your source code and anything the agent read.
   *Default: B.*
   A:C

## E. Tests

19. **Where do the sample repositories come from?**
   - [ ] A: small repositories written for the tests, kept immutable in the fixtures folder
   - [ ] B: public repositories cloned at a pinned version
   Why it matters: A is stable and offline; B is more realistic and needs the network.
   *Default: A.*
   A:A first, then B

20. **What runs in CI?**
   - [ ] A: the simulated tests, plus real file, process and version-control tests in temporary folders (no GPU)
   - [ ] B: only the simulated tests; the real ones run locally
   Why it matters: A catches Windows and process problems earlier; the real-model tests are local in both.
   *Default: A.*
   A:Default
