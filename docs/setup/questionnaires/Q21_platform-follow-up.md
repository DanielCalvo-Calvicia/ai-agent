# Q21 — Follow-up of Q17 to Q20: where agents live, containers, Langfuse and knowledge

**Asked on 2026-12-22, not answered yet.** It closes the points that the answers of [Q17](Q17_agent-platform.md), [Q18](Q18_agents-as-packs.md), [Q19](Q19_coding-agent.md) and [Q20](Q20_knowledge-sources.md) left open or in tension. The proposals it affects are [PR-008](../../proposals/PR-008-agent-platform.md), [PR-009](../../proposals/PR-009-agents-as-packs.md), [PR-010](../../proposals/PR-010-coding-agent.md) and [PR-011](../../proposals/PR-011-knowledge-sources.md). Nothing is built.

Same format as Q01 to Q20: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question has my **default**, used if you write `Default` or leave it empty.

Previous questionnaire: [Q20](Q20_knowledge-sources.md). Questions numbered 1 to 9 (9 was added later the same day and sits at the end of section B); the documents name them as `Q21-<n>`.

---

## A. Structure

1. **Where do the resources of an agent that lives in this repository sit?** Q17-3 says the agents have a folder of their own with domain, application and resources; Q18-1 says an agent is a package that carries all three; T-15 already has a folder of packs with the robot, the default and the Dynamics packs.
   - [ ] A: an agent of this repository is a folder under the agents folder with its domain, application and resources together, and the resources have exactly the layout of a pack so the pack loader reads them unchanged; the packs folder keeps only the packs that are configuration with no agent code (today Dynamics)
   - [ ] B: one concept only: every agent is a pack and the packs folder is where all of them live, with the agent's code next to its resources; the separate agents folder of Q17-3 is not created
   - [ ] C: other: ______
   Why it matters: the two answers describe two homes for the same thing, and the robot and default agents have to go into one of them. A keeps your layout and needs the loader to read resources from the agent folder; B is simpler (an agent is a pack, in this repository or in another one) and drops the folder of Q17-3.
   *Default: A.*
   A:Default

2. **How is an agent that lives in this repository discovered?** (Q17-5 asked for discovery; Q18-3 allows only agents from this repository at first.)
   - [ ] A: by folder (every subfolder of the agents folder that has a description file is an agent), and by entry point for packages installed later, the same two ways packs are found
   - [ ] B: by entry point only, also for the agents of this repository
   - [ ] C: a list in the configuration
   Why it matters: it must be one mechanism to explain and to test; A reuses what T-15 builds for packs.
   *Default: A.*
   A:Default

3. **When is T-15 "finished" for the purposes of Q17-13?** The task board marks T-15.6 and T-15.7 as to do, but the working tree already has the three packs; the packages (T-15.10) and delivery (T-15.11 to T-15.13) are after your review at T-15.9.
   - [ ] A: when T-15.9 is done and you have reviewed it (the packs exist and are in use), before the packs as packages
   - [ ] B: when all of T-15.1 to T-15.13 are done
   Why it matters: PR-008 can use the packs after T-15.9; PR-009 (agents as packages) needs T-15.10. B delays PR-008 until then. Also please confirm whether T-15.6 and T-15.7 are in fact finished (the board and the tree disagree).
   *Default: A for PR-008, B for PR-009.*
   A:This changes will be implemented on a different branch. i will merge this branch into feature then create a new one from feature, where all this will be implemented.

## B. The coding agent

4. **How are the containers used?** (Q19-4 decided that commands run in containers.)
   - **4a. When does a container live?**
     - [ ] A: one per task, started at the first command and removed when the task ends or is cancelled
     - [ ] B: one per command, removed when the command ends
   - **4b. Where do the images come from?**
     - [ ] A: a small set written and kept in this project, one per language, with the tools a build and test need
     - [ ] B: the official image of each language, unmodified, to begin with
     - [ ] C: the project's own container description when the repository has one, and A or B when it has not
   - **4c. Dependencies of the project (packages the build downloads).**
     - [ ] A: a cache kept between commands (and between tasks) for each language
     - [ ] B: no cache; everything is downloaded each time
   Why it matters: A in 4a is faster and keeps state between commands (installed packages, build output) at the cost of cleaning up after crashes; B is simpler and slower. 4b decides who maintains the images; 4c decides speed against reproducibility and how much the network is used.
   *Default: 4a A, 4b B, 4c A.*
   A:Default

5. **Langfuse and the agent's code.** Q19-18 decided it receives everything.
   - **5a. Where does the Langfuse that receives it run, and who reads it?**
     - [ ] A: the one the other agents already use
     - [ ] B: a separate instance only for the coding agent, on your machine, readable only by you
   - **5b. A step that may not be sent the user's code (Q19-14).**
     - [ ] A: its content is also kept out of Langfuse (only counts, timings and costs)
     - [ ] B: Langfuse still receives its content
   Why it matters: Langfuse would store source code, command output and the files the agent read. 5b makes the "may not see code" rule mean the same for the model provider and for Langfuse.
   *Default: 5a B, 5b A.*
   A:Default

6. **Who uses the coding agent?**
   - [ ] A: only you, on your own machine
   - [ ] B: several developers, each with their own copy of the service on their machine
   - [ ] C: one shared service used by several developers
   Why it matters: C needs a way to know who is asking, a workspace and a container per person, approvals that go to the right person and separate knowledge writes; A and B need none of it.
   *Default: A.*
   A:Default

9. **Where does the coding agent itself live?** (Question 4 is only about where the commands run; this one is about the service that is the agent.)
   - [ ] A: the service runs on your machine as a normal process, and only the commands run in containers (question 4)
   - [ ] B: the whole coding agent runs in one container (an image of the service that holds only the default and the coding packs), with the workspace mounted, and the commands run inside that same container
   - [ ] C: the agent runs in one container and the commands in separate containers started from it (it needs access to Docker from inside the first container, which is a security risk of its own)
   - [ ] D: other: ______
   Why it matters: the agent holds the secrets (provider keys, access to Engram and Langfuse) and the commands run code that may not be trusted, for example instructions hidden in a repository. In A they are apart: a command never sees the agent's environment. In B they share one container, so a command could read the agent's secrets unless they are separated by user or by file permissions; in exchange the agent cannot touch the rest of your machine. C separates them again but hands the first container control over Docker, which is almost control over the machine. B fits the choice of Q18-8 (every pack found is loaded, so an image with only these two packs is a coding agent on its own). The local model (Ollama) stays outside the container in every option, and the container reaches it over the network.
   *Default: A; B or C later as a hardening step.*
   A:Default

## C. Knowledge

7. **Which Engram projects are required for the agent to work?** (Q20-6: the agent stops if a project cannot be reached; you said it needs refining.)
   - [ ] A: required are the general structure and the safety policy; the language and the repository projects are optional, and when they cannot be reached the agent goes on and says so
   - [ ] B: all are required
   - [ ] C: only the safety policy is required
   Why it matters: B makes the agent depend on every project being up; A keeps the safe minimum and lets the agent work with less knowledge when something is missing. The safety policy always has its minimum in the service itself (Q20-7).
   *Default: A.*
   A:For now noone is compulsary that is a TODO as a new proposal.

8. **How is the Engram project of a repository found?**
   - [ ] A: from a small file in the repository that names its project; when there is none, from the repository's remote name
   - [ ] B: only from the repository's remote name
   - [ ] C: only from the folder's name
   - [ ] D: the client says it when it opens the session with the workspace
   Why it matters: two repositories with the same folder name would share their knowledge under C, and a repository with no remote has none under B. A names it explicitly and falls back to something stable.
   *Default: A.*
   A:Default
