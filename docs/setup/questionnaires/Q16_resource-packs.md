# Q16 — Resource packs: the configuration as self-contained plugins

**Asked on 2026-12-21, answered by the maintainer the same day and processed the same day** into [T-15.1](../../tasks/T-15_resource-packs/T-15.1_decisions.md) (*Resolution*); [ADR-025](../../decisions/ADR-025-resource-packs.md) is *Accepted* and the epic [T-15](../../tasks/T-15_resource-packs/T-15_resource-packs.md) is updated. Answers that were not the default: 1 (a third pack `robot` for `movement` and `gesture`), 3 B, 13 B (so a minimal `pack.json` with `requires_env` exists now), 14 (the profile is compulsory, there is no default profile), 17 B (a pack column and filter in the Dashboard). The three points found afterwards were confirmed the same day (end of T-15.1). Everything else took the default.

Same format as Q01 to Q15: write your answer after `A:`; mark an option with `[x]`; `UNKNOWN`, `NOT APPLICABLE` and `LATER` are valid; **never write secrets**, tokens, real hosts or real customer data. Each question says why it matters and has my **default**, which I use if you write `Default` or leave it empty. Nothing is built until every question has an answer.

Previous questionnaire: [Q15](Q15_web-ui.md). The plan is [ADR-025](../../decisions/ADR-025-resource-packs.md) and [T-15](../../tasks/T-15_resource-packs/T-15_resource-packs.md); the questions are numbered 1 to 26 and the documents name them as `Q16-<n>`.

**Already decided on 2026-12-21 (not asked again):** the configuration is split by feature into packs; a pack has the layout of `resources/` and is fully self-contained (no dependencies, duplication accepted); all packs found are loaded; profile names are `<pack>-<profile>`; a broken pack stops the service; `default` is the base pack and must be present; packs are git repositories installed from `requirements.txt` through an entry-point group, after a first stage with a local folder; the store is a later epic.

---

## A. What goes in each pack

1. **Which packs exist at the end of the epic, and where do the profiles go?**
   - [ ] A: two packs. `default`: `default`, `identification`, `chat`, `movement`, `gesture`. `dynamics`: `dynamics`, `dynamics_fast`, `dynamics_fast_triage`
   - [ ] B: `default` holds only `default` and `identification`; `chat`, `movement` and `gesture` are their own packs
   - [ ] C: other: ______
   Why it matters: it decides what T-15.6 and T-15.7 move. A moves what exists and creates nothing; B can be done later because splitting a pack is cheap.
   *Default: A.*
   A:A, but the movement and gesture goes into its own pack called robot

2. **Where does the `special` profile go?** Its file names no tools, so today it uses every configured MCP server (in practice Dynamics). Inside a pack it can use only its own pack's servers.
   - [ ] A: into `dynamics` (it keeps its tools, and is then a second Dynamics profile next to `dynamics`)
   - [ ] B: into `default`, which has no MCP server (it works, with no tools)
   - [ ] C: dropped, because `dynamics` already does the same with only the Dynamics tools
   Why it matters: `special` is the profile the client may use today for tool questions; its name would become `dynamics-special`, `default-special` or disappear.
   *Default: A.*
   A:Default

3. **The MCP servers that nothing uses** (`aws_microservice`, `fetch`, `filesystem`) and the `profiles/_unverified/` copies of model sets.
   - [ ] A: they go into the `default` pack, where nothing reads them (history is kept, nothing is lost)
   - [ ] B: they are left out of the packs (still in git history)
   - [ ] C: a pack `examples` that is not loaded by default
   Why it matters: a self-contained pack that contains an unused server adds noise; deleting them loses working examples.
   *Default: A.*
   A:B

4. **Which model sets does each pack hold?** Today `model_sets/` has 11 (`proven`, `claude_haiku`, `claude_mixed`, ...).
   - [ ] A: each pack holds only the model sets its own profiles use (copies where two packs use the same)
   - [ ] B: every pack holds all 11
   Why it matters: B is the same files everywhere and a model change is made in every pack; A is smaller and still self-contained.
   *Default: A.*
   A:Default

5. **Where do the prices, budget and measured runs live** (`config/gemini_models.json`, `other_models.json`, `budget.json`, `measured_runs.json`)? `state_fields.json` goes inside each pack in both options.
   - [ ] A: global, in one place, read as today by `PriceListLoader` and the cost scripts
   - [ ] B: a copy in every pack
   Why it matters: they describe the providers, not an agent; B means a price change is made in every pack, and a pack that carries different prices from another would report a different cost for the same model.
   *Default: A.*
   A:Default

6. **Pack name rules.** The profile name is `<pack>-<profile>`.
   - [ ] A: pack and profile names are lowercase letters, digits and `_`; `-` is only the separator and the name splits at the first one
   - [ ] B: any characters, split at the last `-`
   Why it matters: the existing profiles are `dynamics_fast_triage` (underscores, no dash), so A needs no existing name changed; B lets a pack be called `my-pack` and makes the split easier to get wrong.
   *Default: A.*
   A:Default

## B. How packs are found, loaded and changed

7. **Where is the local `packs/` folder, and how is it set?**
   - [ ] A: `packs/` at the root of the project, with an optional variable `AI_AGENT_PACKS_DIR` to point elsewhere
   - [ ] B: `resources/packs/`, no variable
   - [ ] C: other: ______
   Why it matters: the Dockerfile, `.dockerignore`, `k8s/` and `.env.example` name the folder; `ProjectPaths.resources_root` is read today by every file adapter.
   *Default: A.*
   A:Default

8. **The same pack name in `packs/` and as an installed package.**
   - [ ] A: refuse it at start-up, naming both
   - [ ] B: `packs/` wins (for development)
   Why it matters: B is convenient but can hide an old installed copy; A means developing a pack uses `pip install -e`.
   *Default: A.*
   A:Default

9. **A pack with no profile, or a pack folder with no files** (a typo in the folder name, an empty clone).
   - [ ] A: refused at start-up, naming the folder (a pack that gives nothing is a mistake)
   - [ ] B: loaded and ignored, one WARNING line
   *Default: A.*
   A:Default

10. **A new pack folder added while the service runs** (the watcher `AI_AGENT_WATCH_CONFIG=1`, or `POST /admin/reload`).
    - [ ] A: picked up by the next reload (it is checked first; a broken one is refused and the old snapshot stays)
    - [ ] B: packs are read once at start-up; adding one needs a restart
    Why it matters: A keeps the reload you have today; B is simpler. A package installed with `pip` needs a restart either way.
    *Default: A.*
    A:Default

11. **How the admin routes name a pack.** Today `PUT/GET/DELETE /admin/definitions/{kind}/{name}`.
    - [ ] A: the pack is in the path: `/admin/definitions/{pack}/{kind}/{name}`
    - [ ] B: a query parameter `?pack=dynamics` (the old path keeps working for `default`)
    - [ ] C: no pack in the address; the name `<pack>-<name>` carries it
    Why it matters: it changes `docs/api/api.md`, the OpenAPI document and the web UI forms (T-13.13).
    *Default: A.*
    A:Default

12. **An admin write to a pack installed as a package, which is read-only.**
    - [ ] A: refuse it (`PACK_READ_ONLY`)
    - [ ] B: save it to an override folder that is read after the package
    Why it matters: B is a second place a definition can live; A is simplest, and a change made through `/admin` is already lost when the pod restarts.
    *Default: A.*
    A:Default

13. **Does a pack declare the environment variables it needs?** Today `DYNAMICS_MCP_URL` unset means that server is skipped, quietly.
    - [ ] A: no; the variables stay global in `.env` and a server with no variable is skipped as today
    - [ ] B: a pack lists the variables it requires and the service refuses to start when one is missing
    Why it matters: B is safer for a deployed environment but needs a place in the pack to write them (a `pack.json`, which ADR-025 leaves for later).
    *Default: A.*
    A:B

## C. The profile names and the client

14. **A request with no `profile`** ran `default` before.
    - [ ] A: a setting `AI_AGENT_DEFAULT_PROFILE` whose value is `default-default`
    - [ ] B: a fixed name `default-default` in code
    - [ ] C: another name: ______
    Why it matters: the robot (Orchestrator) sends no profile today (`CLAUDE.md`); it must keep getting an answer. A keeps the name in one place and needs no client change.
    *Default: A.*
    A:Now its compulsary to send a profile

15. **A transition for the old names** (`chat`, `special`, `identification` ...), which the client may still send.
    - [ ] A: none; an old name is `INVALID_PROFILE` (a clean break; the client is changed in step with this)
    - [ ] B: a small alias table for a while (`chat` -> `default-chat`), logged as deprecated, removed later
    Why it matters: B protects a client you have not changed yet; A is simpler and nothing old stays. `INVALID_PROFILE` is one generic answer for an unknown profile and a wrong token.
    *Default: A.*
    A:Default

16. **Who changes the client (Orchestrator) and when?**
    - [ ] A: you, after the epic; ai-agent changes nothing outside this project
    - [ ] B: I draft the change for Orchestrator and you apply it
    Why it matters: Orchestrator is a separate project that this one never edits (`CLAUDE.md`).
    *Default: A.*
    A:Default

17. **`web_ui/` and the dashboard.**
    - [ ] A: only the profile names change (the recorded fixtures are re-recorded with the scripted app, no model); the profile name already shows the pack
    - [ ] B: also a "pack" column and a filter in the Dashboard
    *Default: A.*
    A:B

## D. Packs as packages (the second stage)

18. **Is the second stage part of this epic?** (T-15.10 and T-15.11: `pyproject.toml`, the entry points, `requirements.txt`, the delivery files.)
    - [ ] A: yes, after the first stage is verified; I stop after T-15.9 for your review before starting it
    - [ ] B: no; the first stage is this epic and the second a new epic
    Why it matters: the first stage already delivers the layout and the names; the second involves repositories and CI outside this one.
    *Default: A.*
    A:Default

19. **Repository names and owner for the packs.**
    - [ ] A: one repository per pack named `ai-agent-resource-<pack>` in the same GitHub account or organization as this project, `default` and `dynamics` first
    - [ ] B: one repository holding every pack (a monorepo of packs)
    - [ ] C: other: ______
    Why it matters: the entry point and the install line in `requirements.txt` use the name; a monorepo is simpler to keep in step but is not "one pack, one repository".
    *Default: A.*
    A:Default

20. **Versions.**
    - [ ] A: git tags `vMAJOR.MINOR.PATCH`; `requirements.txt` pins a tag, never a branch
    - [ ] B: pin a branch (always the latest)
    Why it matters: a broken pack stops the service, so the version in a deployed environment must be a chosen one.
    *Default: A.*
    A:Default

21. **Private repositories in the build.** The image build must read them, and the packs come from different owners and hosts, some public and some private, so each private pack has its own credential.
    - [ ] A: **one token per private pack**, named in the line of `requirements.txt` as `${PACK_TOKEN_<NAME>}` (pip expands environment variables in a requirements file, so the file holds only names, never values: `name @ git+https://${PACK_TOKEN_DYNAMICS}@github.com/<org>/<repo>.git@v1.2.0`); each token is a repository **Secret** of the same name, read-only on that one repository; a public pack has no token in its line; the values reach the build through a BuildKit secret mount, never `ARG` or `ENV`, so none stays in an image layer
    - [ ] B: one shared read-only token for every private pack
    - [ ] C: a deploy key per pack repository
    - [ ] D: the packs are public
    Why it matters: it touches the requirements file, the workflows and the Dockerfile; a token must never be committed or stay in an image layer. A set variable that is missing makes `pip install` fail naming the line, which is right for a service that stops on a broken pack. Creating and handing out the tokens is access control on each repository, outside this project; trusting a pack from another user is a separate matter (question 26).
    *Default: A.*
    A:Default

22. **A pack's own checks.** A pack repository should check itself before its tag is used.
    - [ ] A: yes; its CI runs `check_agent.py` on the pack (T-15.10 provides the script and a workflow to copy)
    - [ ] B: no; the checks run only here when the tag is bumped
    *Default: A.*
    A:Default

## E. Work, tests and safety

23. **The project's Python environment is broken** (`windows\Scripts\python.exe` points to an interpreter that is not on this machine, so no test or script runs).
    - [ ] A: recreate the `windows` venv before T-15.2 (the same Python version as `requirements.txt` needs; nothing is installed outside it)
    - [ ] B: you fix it yourself and tell me
    Why it matters: without it, none of the suite (about 4,100 tests), `check_agent.py` or `check_docs.py` can run.
    *Default: A.*
    A:Default

24. **Real models.**
    - [ ] A: none during the epic (`--mock` and scripted models only); at the end I ask before a short real run of one profile per pack (`default-chat`, `dynamics-dynamics`) with a cost estimate
    - [ ] B: no real run at all
    - [ ] C: other: ______
    Why it matters: the names change but no prompt does; a real run mostly proves the assembly reads every pack.
    *Default: A.*
    A:Default

25. **The golden file.** Every profile hash changes with its name.
    - [ ] A: regenerated once, on purpose, after reading the diff: only names and the hashes that include them
    - [ ] B: kept, with the scenarios renamed by hand
    *Default: A.*
    A:Default

26. **Branch, commits and the trust of packs.**
    - [ ] A: everything on `feature_resources`, nothing committed until you ask; a pull request at the end of the first stage; only packs you place yourself are loaded (no downloading from the internet, the store is a later epic)
    - [ ] B: other: ______
    Why it matters: a pack carries prompts, model choices and MCP server URLs that decide where the user's words go, so a pack from elsewhere is code you trust.
    *Default: A.*
    A:Default
