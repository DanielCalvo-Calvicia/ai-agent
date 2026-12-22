# Agent platform: a shared engine and independent, domain-specific agents

Status: **DRAFT 2026-12-22, a direction and not a plan; the maintainer answered [Q17](../setup/questionnaires/Q17_agent-platform.md) the same day and the decisions are in section 15.** It states what the maintainer asks for and the principles any design must follow. It is deliberately generic: no component, file or class is decided here. It is made concrete after epic [T-15](../tasks/T-15_resource-packs/T-15_resource-packs.md) (resource packs) is finished. Nothing is built, no task exists, no decision is taken (an ADR comes when the direction is made concrete).

## The four proposals, in the order they are implemented

This is the first of four proposals. Each one depends on the ones before it, so they can be read and built in this order. The existing work, [T-15](../tasks/T-15_resource-packs/T-15_resource-packs.md), comes before all of them.

| Order | Proposal | What it settles | Needs |
|---|---|---|---|
| 0 | T-15, resource packs (already planned) | the configuration is a set of self-contained packs | — |
| 1 | **PR-008, this one: the agent platform** | a shared engine and independent agents (robot, default, and room for more), with the robot agent's behaviour unchanged | T-15 |
| 2 | [PR-009: agents as packs](PR-009-agents-as-packs.md) | how an agent is delivered and added as a pack, and the trust it needs | PR-008 |
| 3 | [PR-010: the coding agent](PR-010-coding-agent.md) | the first new agent on the platform | PR-008, PR-009 |
| 4 | [PR-011: knowledge sources](PR-011-knowledge-sources.md) | the Engram projects the coding agent reads | PR-010 (can start in parallel once its shape is known) |

## 1. What is requested

Refactor the project into an **agent platform** capable of hosting several independent agents. The agents named so far:

- the **robot agent**: what exists today;
- the **default agent**: see section 6;
- the **coding agent**: a future agent for autonomous software development ([PR-010](PR-010-coding-agent.md));
- others may follow (log analysis, AWS infrastructure, documentation, Business Central).

This refactoring is **only an architectural separation**. It implements nothing of the coding agent and must not change what the robot agent does. Its job is to identify what is generic, isolate what is domain-specific, set the dependency boundaries and keep the robot agent working.

## 2. The principle

**The engine provides capabilities; each agent implements its own domain behaviour.** The engine does not know what an agent does, and an agent does not rebuild what the engine already offers.

## 3. What the engine owns (generic)

The requested direction names five areas. Each is described by its job, not by a design.

- **Model.** Talking to a language model: providers and adapters, building requests, normalising answers (including structured output and tool-call answers), retries, fallbacks, provider errors and the model settings. It knows no agent prompt, rule or task, and different agents may use different models without changing the engine. The current provider abstraction is kept wherever it holds, and the inference design is not redone unless the code requires it.
- **Configuration.** The generic mechanisms to load, validate, resolve, compose, cache and reload configuration, and the generic settings (providers, models, execution limits, tool settings, sessions). The **definitions** and their domain meaning belong to each agent; not every configuration file moves into the engine.
- **Tools.** The mechanisms to register, describe, validate, authorise, run, time out, retry and return the result of a tool, whatever its source. The tools themselves (moving a robot, reading a file, running tests) belong to their agent. MCP stays one integration mechanism next to built-in tools; not every tool becomes an MCP tool.
- **Execution.** The mechanics around a run: start, state, lifecycle, dispatch of model and tool calls, cancellation, time and iteration limits, events, generic errors, history and clean-up. The engine **does not impose one reasoning loop**: a coding agent may choose its next tool after each result, while the robot agent keeps its predefined flows with validation and safety checks. Both use the shared mechanics. What today is generic execution and what is robot orchestration is separated by reading the code, and nothing is forced into one abstraction.
- **Sessions.** Creating, identifying, expiring and (when decided) persisting and recovering sessions, and keeping their generic history and state. What an agent keeps for itself (a robot's movement context, a coding agent's repository and task) belongs to the agent. Whether today's session model has domain assumptions is checked in the inventory.

## 4. What an agent owns

Each agent is an independent domain implementation with three parts:

- **Domain:** its own concepts and rules (a robot, a movement, the robot's safety rules). It depends on no provider, no MCP client, no HTTP framework, no filesystem code and no engine implementation. No concept is created only to fill a folder.
- **Application:** its use cases and orchestration (for the robot: request classification, movement, gestures, its workflows), its own tools and adapters, tying its domain to the engine's interfaces.
- **Resources:** its prompts, profiles, flows, schemas and configuration. The declarative, resource-driven way of describing workflows is kept, and is not removed only because a shared engine exists.

## 5. Assembly and the connection layer

A single, explicit **composition root** assembles the application: it loads the engine's generic configuration, starts the shared infrastructure, starts the agents that are enabled, gives each its tools and resources, connects it to the engine's execution and exposes the result through the existing connection layer. It must be possible to start the robot agent on its own. Agents are **found by discovery** (decided in Q17-5), which is what agents delivered as packages need ([PR-009](PR-009-agents-as-packs.md)); no other plugin machinery is added. The connection layer stays free of any agent's domain concepts.

## 6. The default agent

The maintainer asks for an agent called **default**, which uses the default pack.

- It is **always part of this project**: it lives in this repository, is always loaded, is never a separate repository (as ADR-025 already decides for the default pack), and the service does not start without it.
- It has **its own domain and application, like any other agent**. It is a full agent, not configuration only.
- It is **the reference for building new agents**: it shows the shape an agent has on the engine, so that a new one is written by following it. For that it must stay small, clear and free of any other agent's domain.
- Its content is today's default pack (the general answer and the generic identification and chat profiles); what exactly belongs to it and what to the robot agent is settled in the inventory (section 8).
- It plays two roles, the agent that must always run and the example to imitate; **one agent for both, kept small on purpose** (Q17-7). If the first role makes it grow, a separate small template agent is reconsidered.

How the other agents are added next to it is the subject of [PR-009](PR-009-agents-as-packs.md).

## 7. Dependency rules (mandatory)

- **Allowed:** an agent's domain is used by its application, which uses the engine only through the engine's interfaces. The composition root may know the engine's implementations and every agent. Infrastructure adapters implement interfaces defined by the right application or engine boundary.
- **Forbidden:** the engine importing any agent; one agent importing another or using its private parts; an agent's domain depending on engine infrastructure; agent rules inside engine code.
- Where two parts must talk across a boundary they use an explicit interface or contract. A shared abstraction is not made for things that only share a name. Interfaces are made where they give a real benefit (replaceable infrastructure, controlled substitution in tests, keeping domain and application free of infrastructure), not for every class.

## 8. How the existing code is treated: the inventory

Before anything moves there is an **inventory**. For each existing component: what it really does (read from the code and its imports, not from its name), whether that is generic or specific to one agent, who uses it, what it uses, whether it holds domain concepts, whether it can stay as it is and where it belongs. A file that mixes generic and robot-specific logic is split, not moved whole. The classes are: generic engine, robot domain, coding domain, shared contract, composition and external adapter. The result is a table: existing path, responsibility, new place, action (keep, move, refactor, split, merge, replace, remove) and the reason.

## 9. Robot agent preservation (non-negotiable)

The robot agent keeps working. Before any change the entry points, the API contracts, the configuration contracts, the way resources are loaded, the execution flows and the existing tests are identified, and a **baseline of the test results** is recorded. During the work the public interfaces, resource formats, configuration, API behaviour, error contracts, tool behaviour and test expectations are preserved (an expectation changes only for a documented architectural correction). A breaking change that cannot be avoided is documented with how compatibility is kept or migrated. Nothing is silently removed, and the robot workflows are not rewritten to fit a generic abstraction without a concrete technical reason.

## 10. Tests

The existing test structure is kept and adapted. The request asks for:

- **Architecture tests** that find future violations by themselves: the engine imports no agent; no agent imports another; domain layers import no infrastructure; shared contracts hold no domain-specific behaviour; the composition root can assemble the agents; the directions of dependency stay valid.
- **Regression tests:** the existing suite is run **before and after**, and the robot agent keeps passing its tests. Regression safety is not claimed if the tests were not run.
- **Component tests** showing that the model provider abstractions, tool registration and execution, session management, configuration loading, the execution infrastructure and the MCP integration still work.
- **Test organisation:** the layout stays where possible and keeps mirroring the implementation; reusable fixtures stay in the fixtures folder of the tests and environment-specific configuration in the environments folder, with no duplicated fixtures.

The architecture tests are cheap and are the first thing to put in place: they protect every later step.

## 11. Order of work

The maintainer asks for an incremental migration that keeps the project working at every step, in seven phases:

1. **Audit, with no change:** trace the current path, classify every important component, map source to target, find violations and compatibility risks, and write the refactoring plan. **The plan is approved by the maintainer before any change.**
2. **Set the engine's boundaries** and stabilise the shared contracts.
3. **Move or refactor only what truly belongs in the engine** (model, configuration, tools, generic execution, sessions), updating imports and assembly with care.
4. **Isolate the robot agent** into its own domain, application and resources.
5. **Create the coding agent's boundary only,** with no coding behaviour (the agent itself is [PR-010](PR-010-coding-agent.md)).
6. **Update the composition root** so the engine starts the robot agent on its own and the coding agent is an available extension point that does not pretend to work.
7. **Validate:** unit, component, integration, architecture and regression tests, static analysis, import checks and configuration validation, saying what could not be run.

Deliverables before the work: the current architecture analysis, the classification, the target architecture, the mapping, a dependency diagram, a migration plan, a compatibility assessment, a test plan and the risks. After it: the final folder structure, the lists of moved, modified, new and removed files, the explanation of the boundaries, updated diagrams, the test results, the remaining technical debt and which robot behaviours were regression-tested.

## 12. Rules of the request

Do not redesign the whole application. Do not implement the coding agent. No artificial abstractions. No duplicated generic functionality. No domain contamination of the engine. Preserve the robot agent. No unneeded dependencies. Every boundary verifiable by a test. Every module, class, interface and resource has an identifiable owner. Migrate incrementally. Do not hide incomplete work. No merely cosmetic restructuring.

## 13. Done when

A defined generic engine exists, independent of every agent's domain; the robot functionality is isolated in its own agent; the default agent and the coding agent's boundary exist; the agents can use the same shared infrastructure; the composition root can assemble the robot agent alone; architecture tests enforce the dependency directions; the robot behaviour and its relevant tests are unchanged; ownership of configuration and resources is clear; there are no new duplicates; and a further agent is straightforward to add. The goal is **one generic engine, several independent agents, explicit boundaries, shared infrastructure and no domain contamination**: a reusable platform, not a robot application with new folders.

## 14. Relation to what exists today, risks and open points

Observed on 2026-12-22, to be re-checked when this is made concrete:

- The project already has **three modules** (engine, session runtime and client connection, [ADR-022](../decisions/ADR-022-three-modules.md)) and a composition root. The requested "engine" areas map onto **more than one** of them: sessions and the run of a flow live today in the session runtime. The requested layout would have joined them, which would have reversed part of ADR-022. **Decided (Q17-1): the three modules stay** and agents are added next to them; an ADR still records the decision, written at the end of the audit (Q17-2).
- Some **robot-specific parts sit inside generic code today** (for example the state shapes and the code steps for movement and gestures live in the session runtime). They are the main candidates to move to the robot agent, and the real size of this work is likely smaller than a full re-layout. This is the strongest argument for starting with the audit.
- T-15 already moves the robot's resources into a pack. How agents and packs relate is [PR-009](PR-009-agents-as-packs.md).
- The names of the requested folders (engine, agents, composition root, client connection, tests) are an **intended direction, not a layout to copy**: the real layout comes from the inventory, and no empty folder is made to match a diagram.
- The word "unlimited" has limits worth stating: all agents share one process, one registry of tools (tool names are global and the pack assembler already reports a clash between packs) and, on the target machine, one local model on 8 GB of video memory. They show up as friction when many agents run, not before.
- The Dynamics profiles are a pack today. **Decided (Q17-8): Dynamics is not an agent of the platform for now**; it stays a configuration pack and becomes an agent only when it needs code of its own.
- The engine's interfaces for model, tools and execution are what the coding agent will need to grow (a longer conversation with tool results, a loop that decides after each result, built-in tools). They should be designed in step 2 knowing that need, and not discovered afterwards.

## 15. Decisions taken (Q17, answered 2026-12-22)

| Q17 | Decision |
|---|---|
| 1 | **The three modules stay** (engine, session runtime, client connection); agents are added next to them. What is robot-specific moves out of the runtime into the robot agent. |
| 2 | An **ADR** records question 1, written at the end of the audit with the evidence of the inventory. |
| 3 | The agents live in a **top-level folder for agents**, one subfolder per agent with its domain, application and resources. |
| 4 | The robot code that sits in the runtime today (state shapes and code steps for movement and gestures) **moves to the robot agent**, and the engine gets a generic way for an agent to give it code steps and state shapes. |
| 5 | Agents are **found by discovery** and not listed by hand in the composition root. |
| 6 | The default agent's domain is **general conversation and identification of what the user wants** (the small concepts the profiles default, identification and chat share), nothing about robots. |
| 7 | **One agent, both roles** (always on, and the example); kept small on purpose. |
| 8 | **Dynamics is not an agent** for now: a configuration pack used through the default agent's behaviour. |
| 9 | **The client API does not change**: the agent is the pack that owns the profile. |
| 10 | The regression baseline is **the whole existing suite before and after**, with the golden file unchanged except for the profile names that T-15 changes on purpose. A real-model run is not part of it unless the maintainer approves it. |
| 11 | The architecture tests are **strict from the day they are added**. |
| 12 | The work stops for the maintainer's review **after the audit plan (phase 1) and after the robot agent is isolated (phase 4)**. |
| 13 | **Nothing starts until T-15 is finished**, not even the audit. |

What is left for when this is made concrete: the audit and its inventory, the ADR, and the engine's generic way to take an agent's code steps and state.

### Follow-up decisions (Q21, answered 2026-12-22)

| Q21 | Decision |
|---|---|
| 1 | **An agent of this repository is a folder under the agents folder** with its domain, application and resources together; the resources have **exactly the layout of a pack**, so the pack loader of T-15 reads them unchanged. The packs folder keeps only the packs that are configuration with no agent code (today Dynamics). The separate agents folder of Q17-3 therefore stays. |
| 2 | **Discovery:** by folder (every subfolder of the agents folder with a description file is an agent) and by entry point for packages installed later, the same two ways packs are found. |
| 3 | **Timing and branch.** The maintainer merges the current branch (`feature_resources`, where T-15 is built) into `feature` **after all of T-15 is finished**. Then, **on another branch cut from `feature`**, the tasks for these proposals are generated and the work is done there. The order and priority of the proposals will be defined later. |

Answers of the same day to the follow-up points that came after Q21: **each agent (each pack) has its own module in `web_ui`, which travels with the pack and is discovered by `web_ui`** (decided 2026-12-22; see [PR-009](PR-009-agents-as-packs.md) for what it means for trust), so every new agent is easy to see and has its own place there (the coding agent's module shows what its work needs: approvals, diffs and progress, see [PR-010](PR-010-coding-agent.md)); a change to `web_ui` follows its own documents and rules. Also decided that day: the change to the tool layer (a pack with its own view of a shared server) belongs to [PR-009](PR-009-agents-as-packs.md); the engine changes the coding agent needs (a longer conversation with tool results, cancellation, limits, events) are **the first step of [PR-010](PR-010-coding-agent.md)**, with their interfaces designed during phase 2 of this proposal, because this proposal implements nothing of the coding agent and its robot-behaviour check is easier without new functionality mixed in. The detailed tasks are generated later, on the new branch.
