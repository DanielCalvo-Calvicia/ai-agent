# The coding agent: an autonomous, multi-language, local-first coding assistant

Status: **DRAFT 2026-12-22, a direction and not a plan; the maintainer answered [Q19](../setup/questionnaires/Q19_coding-agent.md) the same day and the decisions are in section 9.** Third of four proposals; the order and the rest are in [PR-008](PR-008-agent-platform.md). It needs the agent platform ([PR-008](PR-008-agent-platform.md)) and the way agents are added ([PR-009](PR-009-agents-as-packs.md)), and therefore epic [T-15](../tasks/T-15_resource-packs/T-15_resource-packs.md). Generic on purpose: no component, file or class is decided here. Made concrete after T-15. Nothing is built and no decision is taken; the robot agent must keep working unchanged.

## 1. What is requested

A **lightweight, capable and autonomous coding agent**, one more agent on the platform: it understands a repository, changes it, runs commands and tests, reads the results and keeps going until the task is done, similar in experience to a small local coding assistant.

Tasks it should take:

- explain how a component works, find where a behaviour is implemented, trace dependencies;
- find and fix bugs, add features, refactor, create and modify files, add or improve tests;
- run tests, builds and linters, and interpret their failures and compiler or runtime errors;
- review its own changes and explain what it did.

It must work across **many programming languages and repository layouts**, with no workflow hardcoded per language: it learns a repository from its contents, configuration, documentation and the results of what it runs.

## 2. Principles

1. **The model reasons, the code executes.** The model decides what the task needs, which files matter, which tool to use, how to change the code, whether the result is good and whether to go on. The service provides capabilities, context, execution, limits and safety. Whatever a tool does reliably (search, read, edit, run, compare, version control) is done by a tool, not by the model.
2. **Keep it light.** No new services, databases or multi-agent designs, no several models where one is enough, no per-language workflows, no framework without a clear reason; every new part has one concrete job.
3. **Reuse before replacing.** Each existing part is reused, extended, refactored or left to the robot agent.
4. **A small local model is the reference.** The target is a Windows computer with one consumer GPU of 8 GB. The design must work with small local models (first through Ollama, without being tied to it), a short context window, slow generation and imperfect tool calling, and allow another provider by configuration.
5. **Safe by construction.** The agent changes code and runs commands, so safety is part of the first version.
6. **No unnecessary context.** The agent finds what it needs step by step instead of receiving the repository. Search comes before any index; embeddings or similar only when a measured need appears.
7. **The platform keeps its rules.** The coding agent owns its domain, prompts, tools, policies and context strategy; the engine stays generic and the robot and default agents stay untouched ([PR-008](PR-008-agent-platform.md) section 7).

## 3. Capabilities to cover

- **Understanding a repository:** discover structure, languages, frameworks, dependencies, entry points, tests and conventions; read configuration and documentation; locate relevant files and symbols; follow how components depend on each other. Incrementally and not tied to one language.
- **Working with files:** list, search (by name and by content), read whole files or parts, create, modify, apply patches, rename, delete (with protection) and compare changes.
- **Running commands:** install dependencies, build, test, lint, format and run scripts, with time limits, output limits, termination, exit-code interpretation, a confined working folder and, where practical, resource limits; a defined way to handle commands that run long.
- **Version control:** read the state, diffs, branches and history; review its own changes; tell its own changes from work that was already there; create checkpoints; recognise destructive operations; never lose changes that existed before the task started.
- **Iterating until done:** understand, inspect, decide, act, evaluate, decide again, change, validate, fix failures, review and report. The agent does not generate an answer and stop. Whether the existing flow machinery can host this, or what the smallest addition is, is decided when this is made concrete.
- **Managing context:** keep apart what is known about the repository, the current task, the conversation, what has been run, temporary tool output and what must survive between messages; decide what is stored, fetched on demand or dropped; summarise and compact when the window fills; prioritise. A large repository must work without fitting in the window.
- **Tools:** one consistent set of tools whatever their source (built in, external servers, project-specific): registration, offering, choice, validation, running, time-outs, retries, limits, bounded results, and offering tools by task and by security rule instead of all at once.

## 4. Safety

The agent works on its own **inside a permitted workspace** and nowhere else. The design must define, separated into what is required before it runs on its own and what can come later: confinement to the workspace and path safety, command restrictions, protection of secrets and environment variables, network use, process and time limits, protection against deleting files, safe use of version control, how risky actions are approved, and resistance to instructions hidden in repository files or other external content. Practical for a local development machine, without complexity for its own sake. Today the service cannot run commands or write files at all, so the first command the agent runs is the biggest new risk of the project; safety is in place before it is switched on.

## 5. Local models

Small local models through Ollama first and other providers by configuration (OpenAI-compatible endpoints and cloud models). **The model is chosen per step**, as in every profile today, so the agent does not have to run entirely on a local model: some steps can use a cloud model and others a local one (the maintainer, 2026-12-22). Because a cloud model sees whatever its step is given, each step should say whether it may be sent the user's code, and the service should refuse a cloud model for a step that may not (asked in Q19-14). Changing the model must not require changing the agent. Account for limited video memory, context window, load time, generation speed, tool-call reliability, prompt size and mostly sequential requests. A specific model is chosen from evidence on the real hardware and the real workload, not by guess.

## 6. Tests

The existing testing structure is kept and extended:

- a root of **reusable fixtures**, immutable unless the behaviour they describe changes, with no duplicates across unrelated tests;
- a test layout that **mirrors the implementation**;
- **separate environments**: simulated (scripted model, fake tools, fake terminal, fake version control) and real (real model, real files in controlled workspaces, real terminal in isolation, real repositories in temporary folders), with tests that exercise the real application code;
- categories to consider: unit, component, integration, end-to-end, architecture, tools, failures and interruptions, crash and recovery, security, evaluation with a real model and regression scenarios, with attention to interrupted tools, model time-outs, invalid tool arguments, repeated calls, failed commands, partial edits, session recovery, running out of context, endless loops and answers that break the expected format;
- tests that need a real model are kept apart from the deterministic ones, which pass without any model.

## 7. Order of work

At the level of capabilities (the files and classes come when this is made concrete). Each step leaves the project working, and the safety steps come **before** the steps they protect.

1. **The model-facing contract grows** to hold a longer conversation with tool results and to return the tools the model asks for; local models are allowed by free name; sampling, context size and time-out can be set per step. This is a change to the engine, made through PR-008's boundaries.
2. **Read-only tools:** list, search and read files, and an overview of a repository (structure and project files), confined to the workspace.
3. **The loop:** the agent decides after each result, with limits on iterations, time and tokens, detection of repeated calls, and context management. First for tasks that only read (explain, find, trace).
4. **Safety, in full,** before anything writes or runs: workspace confinement, protected paths, the container that runs the commands (images with each language's tools, the folder it can see, limits and network), a clean environment, a command policy and approval for risky actions.
5. **Writing and commands:** edit and create files safely, run commands with limits, interpret results; tasks that fix, add and test.
6. **Version control and recovery:** working on a separate branch, respecting changes that existed before, checkpoints, cancellation, recovery after a failure.
7. **Long tasks:** work in slices the user can continue, and later in the background.
8. **Evaluation with the real local model:** a fixed set of tasks to choose the model and tune the context. Only with the maintainer's permission.
9. **Optional later:** streaming, structured patches, a symbol index (only if search proves insufficient), containers or a virtual machine for stronger isolation.

## 8. Risks and open points

- The biggest uncertainty is how reliably small local models call tools; it is measured (step 8) and not assumed.
- The loop needs the engine's model, tools and execution interfaces to grow; they are designed in PR-008 knowing this.
- How a task is cancelled, how a long task is handled over a request that today is synchronous, what is stored between messages, how a workspace is chosen and confined, and how a local model is selected and measured: open, decided when this is made concrete.
- The agent depends on PR-009 being settled, because it is the first agent added as a pack.

## 9. Decisions taken (Q19, answered 2026-12-22)

| Q19 | Decision |
|---|---|
| 1 | A task arrives through **the service's existing HTTP API** (the client and the web page); no command-line tool for now. |
| 2 | The workspace is **chosen per session**, sent by the client and checked against a list of allowed root folders in the service's configuration. |
| 3 | First languages for tests and fixtures: **Python, Go and Node.js**. |
| 4 | Commands run **inside containers** (confirmed by the maintainer 2026-12-22, which replaces the default of confined Windows processes). Docker is therefore a requirement of the machine where the agent runs. See the consequences below. |
| 5 | The **loop lives in the coding agent's own application code**, using the engine's mechanics (limits, cancellation, events). |
| 6 | Limits of one task: **40 iterations, a 5-minute slice and 30 commands**. |
| 7 | Long tasks: **in slices the client continues first, in the background later**. |
| 8 | Approval is needed for **installing or changing dependencies, any command outside the known build, test and lint commands, and any commit**. |
| 9 | The agent **edits files without asking**, inside the workspace, always on a working branch with a checkpoint. |
| 10 | Git: it works on **its own branch, saves checkpoints as commits there, and does not push unless the user tells it to**; a push on the user's instruction is allowed. |
| 11 | A deleted file or folder **moves to a trash folder inside the workspace, and its name gets a timestamp** (year, month, day, hour, minute, second) so that deleting the same name several times never overwrites an earlier one. |
| 12 | No local model is chosen now: **the evaluation decides**. |
| 13 | Context: **start at 8k tokens and raise it by measurement**. |
| 14 | **The model is chosen per step and any step may use a cloud model;** each step also declares whether it may be sent the user's code, and the service refuses a cloud model for a step that may not (checked at start-up). |
| 15 | Real-model tests with the local model: **ask first**, as the project rule says. |
| 16 | Commands **may use the network**, with approval for installers and anything that downloads. |
| 17 | Files the agent never reads or writes, even inside the workspace: the proposed list (environment files, private keys and certificates, credential folders, the repository's internal version-control folder written only through the version-control tools), **with two exceptions: the example environment file and the deployment variables file, which hold names and no values and may be read.** |
| 18 | Langfuse receives **everything**, as for the other agents. See the consequence below. |
| 19 | Sample repositories: **small ones written for the tests first, then public ones at a pinned version.** |
| 20 | In CI: the simulated tests plus **real file, process and version-control tests** in temporary folders, with no GPU. |

**Points to confirm and consequences:**

- **Q19-4, commands in containers (confirmed).** This changes the safety design for the better and adds work that the order of work (section 7) has to count:
  - the workspace is the only folder given to the container; the rest of the machine is not visible, and CPU, memory and time can be limited from outside;
  - the network can be cut or limited by the container, which makes the approval rule of Q19-16 enforceable and not only a habit;
  - the container needs **the tools of each language** (Python, Go, Node.js to begin with): which images, who builds them and how a project's own dependencies are installed (and cached between commands) has to be decided, and it is the main new piece of work;
  - a container starts, runs and is removed for a command or per task (to decide), and it must be killed on cancellation and on the time limit;
  - the files the container writes into the workspace belong to the same safety rules (protected files, trash, checkpoints);
  - Docker must be installed and running where the agent runs, including in CI for the real-process tests (Q19-20), which become real-container tests;
  - the local model (Ollama) is not run in the container; only the commands are.
  - Decided in Q21-4 (see "Follow-up" below): one container per task, official images to begin with, and a dependency cache.
- **Q19-18 with Q19-14.** Langfuse receiving everything means the user's code, the files the agent read and the command output are stored there, and a step that uses a cloud model sends them to that provider as well. Both are decided; the safety design must say where Langfuse runs and who can read it, and the per-step "may see code" rule (14) does not cover Langfuse.
- **Q19-18 with Q19-14, answered in Q21-5 (see "Follow-up" below).**
- **Q19-10.** "Never pushes" became "pushes only when the user tells it": a push is an action the user has to ask for in words, and it is still an action of the approval rule of question 8.
- **Q19-17.** The exceptions are made by name, so the rule needs a list of exact names, not a pattern that would let other files through.

### Follow-up (Q21, answered 2026-12-22)

| Q21 | Decision |
|---|---|
| 4 | **Containers.** One container **per task**, started at the first command and removed when the task ends or is cancelled (orphans are found and removed at start-up). Images: **the official image of each language, unmodified, to begin with**; a set of images kept in this project comes if tools or versions are missing. Dependencies: **a cache kept between commands and tasks for each language**, in volumes and not in the mounted workspace (the speed of mounted folders on Windows is to be measured early). The project's own container description is not used for now. |
| 5 | **Langfuse.** 5a: **a separate instance only for the coding agent, on the maintainer's machine, readable only by the maintainer.** 5b: **a step that may not be sent the user's code also keeps its content out of Langfuse** (only counts, timings and costs), so the rule of Q19-14 means the same for the model provider and for Langfuse. |
| 6 | **Who uses it: only the maintainer, on their own machine.** No identification of users, no workspace or container per person. |
| 9 | **Where the agent lives: on the maintainer's machine as a normal process, with only the commands in containers**; the agent in a container is a later hardening step, as is the agent with commands in separate containers. The commands therefore never see the agent's environment. |

**Further answers (2026-12-22):**

- **A repository with changes the user had not committed: the agent works on top of them.** It records the starting state (which files were already modified) so that it can tell its own changes from the user's, and the rule of Q19-9 and Q19-10 still holds: nothing that existed before the task is lost. Consequence to design for: a checkpoint commit on the agent's branch would also contain the user's uncommitted changes unless the starting state is kept apart; how it is done is settled when this is made concrete.
- **Recovery after a restart is a later to-do** (a task in progress when the service restarts).
- **No cap on the tokens or cost of a task that uses a cloud model.**
- **No fixed limit on how many tasks or actions run at the same time; it depends on the actions.** The model requests are mostly sequential on a GPU of 8 GB, so many tasks at once share one model and will be slower; this is a consequence, not a rule.
- **`web_ui` gets a module for the coding agent** (approvals, diffs, progress), as every agent has its own ([PR-008](PR-008-agent-platform.md)). **The module travels with the agent's pack and `web_ui` discovers it** (decision of 2026-12-22); the consequences for trust are in [PR-009](PR-009-agents-as-packs.md).
- **Approvals** are answered through the pause that already travels in the API, so **any client of the API can answer them**; `web_ui` is the first one to get a screen for it.
- **Names.** The folder of agents is `agents/`, the pack of the coding agent is `coding` and its profiles are `coding-<profile>`, as T-15 names the profiles of every pack.
- **Branch name.** The agent works on a branch whose name starts with a fixed prefix (`agent/`) and has the date, a short identifier **and a descriptive name that says what the branch is for** (for example `agent/20261222-a1b2-fix-login-timeout`). The descriptive name is **given by the client or by the agent, depending on what the client needs**, because an identifier alone tells little on GitHub. The service refuses to operate on a branch without the prefix, so the agent can only change its own branches. The exact rules for the descriptive part (characters, length) are settled when this is made concrete.
- **Trash.** Deleted files go to the trash folder of Q19-11 and **it is never emptied for now.** The project documents must say which folder it is and that it holds old versions of files, so that the maintainer decides when to clear it. **The folder is not excluded from git** (decided 2026-12-22): **the client does the removal** of old files, so that when an old version is needed the client can search the folder and see what can be done with it.
- **Allowed workspace roots** (Q19-2) are **a list in the service's own configuration, empty by default**: with no list, the coding agent accepts no workspace. Neither the agent nor a pack can extend it.
- **The "known" commands (the ones that need no approval) are a short list per language kept in the agent's own pack,** versioned and reviewable (for example, for Python the test runner, the linter, the formatter in check mode and the type checker; for Go build, test, vet and the format check; for Node.js the test, build and lint scripts and the type check). Installing or changing dependencies, downloading, running a script of the repository, Docker and mass deletes are not on it and need approval. **The agent cannot extend the list**: it is a safety rule, and the minimum policy lives in the service. A known command is not necessarily harmless (a test script runs the repository's own code), so the container, not the list, is the real protection.
- **What the agent returns at the end of a task:** the text it says and, in the answer's existing `output` field, structured data: the working branch, the changed files, the result of the tests and the checkpoint. **The diff is not inside the answer** (it can be large): the client gets it from the branch. No change to the contract of the answer is needed beyond what that field already allows.
- **The engine changes the loop needs are the first step of this proposal** (step 1 of the order of work), with their interfaces designed during phase 2 of [PR-008](PR-008-agent-platform.md); they are generic and may serve other agents.
