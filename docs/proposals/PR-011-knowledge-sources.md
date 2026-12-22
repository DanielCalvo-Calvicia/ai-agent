# Knowledge sources for the coding agent (Engram projects)

Status: **DRAFT 2026-12-22, a direction and not a plan; the maintainer answered [Q20](../setup/questionnaires/Q20_knowledge-sources.md) the same day and the decisions are in section 5.** Fourth of four proposals; the order and the rest are in [PR-008](PR-008-agent-platform.md). It serves the coding agent of [PR-010](PR-010-coding-agent.md) and can be settled in parallel once that agent's shape is known. Generic on purpose; nothing is built and no decision is taken.

## 1. What is requested

The maintainer plans several Engram projects, on separate endpoints, that the coding agent reads. Stated by the maintainer:

1. **General project structure:** documents and repository structure.
2. **Overrides of the general structure per language:** one project per language.

## 2. Proposed additions (not decided)

Chosen by who may write and how fast the content changes:

| Project | Content | Written by |
|---|---|---|
| One per repository | How that repository is built and tested, its decisions, conventions and traps | the agent, reviewable |
| Safety policy | allowed, denied and approval-needed actions, sensitive paths, secret rules | a person only |
| Task procedures | how to fix a bug, refactor, add a feature, review, write tests | a person |
| Lessons of the agent and the model | what failed with which local model, formats that work, recurring errors | the agent, curated |
| Delivery conventions | branches, commits, pull requests, definition of done | a person |

Start small: the two requested projects, the one per repository and the safety policy; add the others when not having them starts to hurt.

## 3. Rules to state when this is made concrete

- **Precedence:** repository over language over general.
- **On demand:** the agent asks for the entries it needs and does not load whole projects, because the context is small.
- **No secrets and no customer data** in any project.
- **Trust:** content that comes from repositories or the web is never written into a project that only a person may edit, and the safety policy cannot be changed by the agent.
- Business knowledge of other agents (for example Business Central) is not part of these projects.

## 4. Risks and open points

- It adds a dependency on a network service the agent reads at work time: what happens when it is unavailable, and whether the agent can still work locally, has to be decided.
- What the agent reads from a project is context the model will follow, so those projects are a route for instructions to reach it; the trust rules above are what limit that.
- Whether the agent may write to the per-repository and lessons projects, or everything is read-only at first, is for the maintainer to decide. *(Decided: the agent may write to the per-repository project with the user's approval; see section 5.)*

## 5. Decisions taken (Q20, answered 2026-12-22)

| Q20 | Decision |
|---|---|
| 1 | The agent reads a project **through the Engram server's tools, as one more external tool server.** |
| 2 | The first projects are **the two you named, plus one per repository and the safety policy.** |
| 3 | The language is chosen **by a bit of both**: the agent detects it from the repository's files, and the client or the profile may say or override it. |
| 4 | When projects disagree the order is repository, then language, then general, and **the agent tells the user about the conflict.** |
| 5 | The agent **may write to the per-repository project, with the user's approval**; the other projects are read-only for it. |
| 6 | If a project cannot be reached **the agent stops.** *Superseded by Q21-7: for now no project is compulsory, see "Follow-up" below.* |
| 7 | A **minimum safety policy is always in the service's own code and configuration**; the project can only add to it, never remove from it. |
| 8 | One query brings **at most 5 entries and 4,000 characters** into the context. |
| 9 | Who reviews what the agent writes, and when: **later.** Until then entries written by the agent are marked as not verified. |

### Follow-up (Q21, answered 2026-12-22)

| Q21 | Decision |
|---|---|
| 7 | **No Engram project is compulsory in itself, but one that is configured is.** If a project is defined for the work (a repository's, a language's, the general structure), the agent needs it and stops when it cannot be reached; if none is defined, the agent works without any and that is no problem (clarified by the maintainer on 2026-12-22). Which projects must be defined is **a to-do for a new proposal**, not written yet; **no placeholder document is created for it**, the to-do is this line. The minimum safety policy still lives in the service itself (Q20-7), so the agent is not unprotected when no project is defined. This refines the "the agent stops" of Q20-6. |
| 8 | **The Engram project of a repository** is found from a small file in the repository that names it and, when there is none, from the repository's remote name. See the risk below. |

**Risk of Q21-8, to confirm:** with this choice the repository decides which project the agent reads and writes, so an untrusted repository could name another project (the safety policy, another repository's or another client's). The recommended hardening is that the name a repository gives is checked in the service's own configuration (for example a fixed prefix for repository projects, and never the general, language or safety projects), and that the client can force the name when it opens the session. **Accepted by the maintainer on 2026-12-22.** The initial content of the projects (the general structure and the overrides per language) is written by the maintainer, in the future.

Consequences: because the agent stops when a project that is defined for the work is down (Q20-6 with Q21-7), a defined knowledge project becomes a **requirement of that work's availability**, in contrast with the offline use that the local model otherwise allows, while work with no project defined does not depend on Engram; and because the agent writes to the per-repository project (5), the approval it asks for is another action of the approval rule of [PR-010](PR-010-coding-agent.md), and what it writes is later read as context by the model, so the rules of section 3 about trust still apply.
