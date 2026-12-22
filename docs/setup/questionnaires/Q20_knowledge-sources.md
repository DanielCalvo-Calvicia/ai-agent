# Q20 — Knowledge sources for the coding agent (Engram projects)

**Asked on 2026-12-22, not answered yet.** It prepares [PR-011](../../proposals/PR-011-knowledge-sources.md) (draft), the fourth of four proposals. It follows [Q19](Q19_coding-agent.md). Nothing is built.

Same format as Q01 to Q19: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data (say where an endpoint lives, not its address or key). Each question has my **default**, used if you write `Default` or leave it empty.

Previous questionnaire: [Q19](Q19_coding-agent.md). Questions numbered 1 to 9; the documents name them as `Q20-<n>`.

**Already decided (not asked again):** there are Engram projects on separate endpoints; the first is the general project structure (documents and repository structure) and the second holds the overrides per language, one project per language.

---

1. **How does the agent read a project?**
   - [ ] A: through the Engram server's tools, as one more external tool server
   - [ ] B: through a small client of its own
   Why it matters: A reuses what the engine already does for external tools; B is one more piece to keep.
   *Default: A.*
   A:Default

2. **Which projects exist first?**
   - [ ] A: the two you named, plus one per repository and the safety policy
   - [ ] B: only the two you named
   - [ ] C: all five proposed (also task procedures, lessons of the agent and the model, delivery conventions)
   Why it matters: every project needs someone to keep it true.
   *Default: A.*
   A:Default

3. **How is the language project chosen?**
   - [ ] A: the agent detects the language from the repository's files and asks the matching project
   - [ ] B: the client or the profile says which language
   Why it matters: the repository may hold several languages; A is more general, B is more predictable.
   *Default: A.*
   A:A bit of both

4. **When two projects disagree** (repository, language, general).
   - [ ] A: the repository wins, then the language, then the general one, silently
   - [ ] B: the same order, and the agent tells the user about the conflict
   Why it matters: a silent override can hide a rule that someone wanted to keep.
   *Default: B.*
   A:Default

5. **May the agent write to a project?**
   - [ ] A: no, everything is read-only at first and a person writes
   - [ ] B: it may write to the per-repository project, with the user's approval
   - [ ] C: it may write to the per-repository and lessons projects freely
   Why it matters: what the agent writes is later read as context by the model, so a wrong or poisoned entry is followed.
   *Default: A.*
   A:B

6. **If a project cannot be reached.**
   - [ ] A: the agent goes on without it and says so
   - [ ] B: the agent stops
   Why it matters: A keeps the agent usable offline, with less knowledge.
   *Default: A.*
   A:B, but this will need more refining on the future

7. **The safety policy.**
   - [ ] A: a minimum policy is always in the service's own code and configuration; the project can only add to it, never remove from it
   - [ ] B: the policy lives only in its project
   Why it matters: if the project is empty or unreachable, the agent must still be safe.
   *Default: A.*
   A:Default

8. **How much may one query bring into the context?**
   - [ ] A: up to 5 entries and 4,000 characters
   - [ ] B: other: ______
   Why it matters: a small local model has a small window.
   *Default: A.*
   A:Default

9. **Who reviews what the agent writes, and when?** Write a person or a routine, or `LATER`.
   Why it matters: entries written by the agent are marked as not verified until someone reviews them.
   *Default: you, on demand.*
   A:LATER
