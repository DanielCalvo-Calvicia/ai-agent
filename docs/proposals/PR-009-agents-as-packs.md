# Agents as packs: how an agent is delivered and added

Status: **DRAFT 2026-12-22, a direction and not a plan; the maintainer answered [Q18](../setup/questionnaires/Q18_agents-as-packs.md) the same day and the decisions are in section 6.** Second of four proposals; the order and the rest are in [PR-008](PR-008-agent-platform.md). It needs the agent platform of PR-008 and the epic [T-15](../tasks/T-15_resource-packs/T-15_resource-packs.md). Generic on purpose; it is made concrete when T-15 ends. Nothing is built and no decision is taken.

## 1. What is requested

- The **default agent** is always part of this project. It is not a separate repository, it is always loaded and the service does not start without it ([PR-008](PR-008-agent-platform.md) section 6; the same rule ADR-025 already sets for the default pack).
- **Every other agent is added as a pack**: the robot agent, the coding agent and any future one (log analysis, AWS infrastructure, documentation, Business Central...). Adding an agent means adding its pack, with no change to the engine, to the default agent or to the other agents. This is how the platform is meant to scale.
- A pack that holds an agent is **complete in itself**, as [ADR-025](../decisions/ADR-025-resource-packs.md) already requires of any pack.

## 2. The point that has to be settled: code inside a pack

ADR-025 describes a pack as **configuration**: prompts, flows, schemas, model choices and server addresses. An agent, as PR-008 defines it, also has **its own domain and application code**. So a pack that carries an agent carries executable code. ADR-025's second stage already has packs as installable packages from their own git repository, which can hold code, but it was written for configuration.

**Decided in Q18 (section 6): the pack is a Python package that carries the agent's domain, application and resources.** What remains to be settled when T-15 ends:

- how an agent's domain and application travel with its pack and how the platform finds and starts them (kept explicit and simple, with no dynamic discovery beyond what packs already need);
- how the agent's rules of dependency (PR-008 section 7) are checked for code that lives outside this repository;
- what happens to the robot agent, whose pack already exists inside this repository in T-15: whether it stays there while the separation is built and moves to its own repository later.

## 3. Trust comes first

ADR-025 postponed the **trust model** (signed packs or a list of allowed sources) to "before any installer". With packs that carry **code**, that is no longer something for later: installing a pack means running someone's code in the service, with the service's access to models, tools and the user's words. Before any pack that carries code is installed from outside this repository, the proposal must have:

- a decision on the sources that are allowed and how a pack is verified;
- a rule that a pack declares what it needs (the environment variables it requires, already in the pack's minimal description) and the tools and servers it uses;
- a statement of what a pack can never do (for example read another agent's configuration or change the engine's limits).

**Shared tools, isolated packs (the maintainer, 2026-12-22).** Tools can be shared: two packs may declare and use the same tool server (one pack with Dynamics, another with Dynamics and Power BI). The packs themselves stay separate and isolated: one cannot read another's configuration, prompts or state, and a pack uses only the servers it declared itself. Today the pack assembler accepts the same server in two packs only when the two declarations are identical and refuses the service otherwise, because the tool layer is one for the whole service; whether a pack could reach a server that only another pack declared is not verified. How a shared server is declared (identical copies, or each pack with its own view of the same server) is open and is asked in Q18-6.

Packs placed by the maintainer in this repository keep working as they do today.

## 4. Order of work

1. Finish T-15, in particular the packs that are packages (T-15.10) and delivery (T-15.11).
2. Carry out PR-008 so that the robot and default agents exist as agents.
3. Settle section 2 (code in a pack) and section 3 (trust) in an ADR.
4. Make the robot agent loadable as a pack under those rules, with its behaviour unchanged and its tests passing.
5. Only then add a new agent (the coding agent, [PR-010](PR-010-coding-agent.md)) as a pack.

## 5. Risks and open points

- A shared process, one registry of tools and one local model are the limits of "add as many agents as you want" (PR-008 section 14).
- Packs hold prompts and server addresses that decide where the user's words go; a pack with code adds the whole service's access on top. Without the trust decision, adding agents as packs would be less safe than the current configuration packs.
- The robot agent's move to its own repository, if wanted, is a separate step and must not be mixed with the separation of PR-008.

## 6. Decisions taken (Q18, answered 2026-12-22)

| Q18 | Decision |
|---|---|
| 1 | The pack is a **Python package** that holds the agent's domain, application and resources, installed from its own repository. |
| 2 | The robot agent **stays in this repository** as a folder pack until the separation of PR-008 is finished. |
| 3 | In the first stage **no code from outside this repository**: only packs placed here, reviewed in pull requests. Packages from other repositories come after the trust decision below is in force. |
| 4 | Trust: **an allowlist of sources in the service's configuration plus a pinned tag or commit per pack now, signed packs later.** |
| 5 | A pack declares the **environment variables it requires, the MCP servers and the built-in tool families it uses**; the service checks them at start-up. |
| 6 | **Tools can be shared, packs are isolated.** 6a: each pack may declare the same server with its own allowed tools and the tool layer gives each pack its own view, so differing declarations are allowed (today they are refused unless identical: a change to the tool layer). 6b: a pack may never change the engine's limits, read another pack's configuration, prompts or state, use a server it did not declare itself, or change another agent's safety rules; every one is refused and has a test. |
| 7 | An agent's code runs **in the service's process**. |
| 8 | **Every pack found is loaded** (the maintainer chose this over an explicit list of enabled agents). Consequence to keep in mind: an agent that runs commands, like the coding agent, is on wherever its pack is present, so the packs present in an environment are its enabling. |
| 9 | A pack **declares the engine version** it works with and the service refuses a pack built for another one. |
| 10 | Every agent pack **carries a README and its own tests**, run in its own repository's CI. |

**Follow-up (Q21, answered 2026-12-22).** An agent of this repository lives in the agents folder of [PR-008](PR-008-agent-platform.md) with its resources in the layout of a pack; agents are found by folder and, for installed packages, by entry point, the same two ways packs are found. The packs folder keeps only the packs that are configuration with no agent code (today Dynamics). The work is done on a new branch cut from `feature` after the current branch is merged.

**The `web_ui` module of an agent travels with its pack** (decided 2026-12-22), and `web_ui` discovers it. This adds a second kind of code to a pack: interface code that runs in the maintainer's browser. The trust model for packs from outside this repository must cover it as well, and `web_ui` has its own documents and rules (`web_ui/README.md`, `web_ui/docs/`), which change with it. `web_ui` stays optional and is not served by the service. How a module is described and loaded is settled when this is made concrete.

What is left for when this is made concrete: the exact form of the pack package and of its entry point, the ADR that changes ADR-025's "a pack is configuration", the layout of the allowlist and of the pinning, and the change of the tool layer for question 6a (**that change belongs to this proposal**, decided 2026-12-22: the engine gives each pack its own view of a server that several packs share, so differing declarations are allowed instead of refusing the service).
