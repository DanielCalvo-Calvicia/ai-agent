# ADR-025 — Resource packs: the configuration is a set of self-contained plugins

**Status:** Accepted (2026-12-21, by the maintainer: the conversation of that day and the 26 answers of [Q16](../setup/questionnaires/Q16_resource-packs.md); the rows are in [T-15.1](../tasks/T-15_resource-packs/T-15.1_decisions.md), and the three points confirmed afterwards). Nothing is built. Planned in epic [T-15](../tasks/T-15_resource-packs/T-15_resource-packs.md). Where this text and T-15.1 differ, T-15.1 is right: the decisions below were first written as proposals and three of them were changed by the answers (marked *changed by Q16*).

## Context

`resources/` holds the whole configuration of the agent **organized by type**: one `flows/`, one `profiles/`, one `step_defs/`, one `model_sets/`, one `mcps/`, one `prompts/`, one `schema/` and one `config/` for every capability. What belongs to one capability (for example everything Business Central) is spread over all of them, so a capability cannot be added, removed, versioned or developed apart from the rest. Subfolders per type would only tidy the folders: the loader reads each folder flat (`FileConfigSource._load`, `DefinitionFiles`), and `profiles/_unverified/` is ignored for that reason.

The maintainer wants the configuration split **by feature, plugin style**: a pack `default` with the default flows, steps, model sets and profiles; a pack `dynamics` with everything of Dynamics; and so on, with the aim of a store of packs later.

## Decision

1. **A pack is a folder with the layout `resources/` has today** (`profiles/`, `flows/`, `step_defs/`, `model_sets/`, `mcps/`, `prompts/`, `schema/`, `config/state_fields.json`). The loader that reads one `resources/` reads one pack unchanged.
2. **A pack is fully self-contained and depends on no other.** Everything it uses is inside it, and every reference (a flow in a profile, a step in a flow, a model set, a prompt file) is resolved **inside the pack**. Duplication between packs (the generic prompt, the common steps, the schemas) is accepted on purpose: a pack can be deleted or shipped alone and nothing else breaks. There is no `depends_on`.
3. **Every pack found is loaded at runtime** and the profiles of all of them are available together. The service chooses no subset.
4. **Profile names are global and are `<pack>-<profile>`** (`default-chat`, `dynamics-dynamics_fast`). The client asks for that name. This is the only name that crosses packs; flows, steps, model sets, MCP servers and prompts are named inside their pack, so two packs may each have a `special`. Names use lowercase letters, digits and `_`; `-` is the separator and splits at the first one. **The profile is compulsory** *(changed by Q16)*: a request with no `profile` is refused (`PROFILE_REQUIRED`), there is no default profile, and an old name (`chat`) is `INVALID_PROFILE` with no alias. The three packs are `default` (`default`, `identification`, `chat`), `dynamics` (`dynamics`, `dynamics_fast`, `dynamics_fast_triage`, `special`) and `robot` (`movement`, `gesture`).
5. **A broken pack stops the service.** A pack that cannot be assembled makes start-up fail, naming the pack and the file. A reload is checked first and refused, keeping the running snapshot (as a refused reload works today). `default` must be present: the service still does not start without a profile that answers a request with no `profile`. **`default` is the one pack that is not its own repository**: it lives in this project in `packs/default/`, is always loaded from there, and a package or folder called `default` elsewhere is refused.
6. **Where packs come from, in two steps.** First a `packs/` folder of the repository, one subfolder per pack. Then pip-installable packages: each pack its own git repo with a `pyproject.toml`, the resources inside a Python package, package data enabled and an entry point in the group `ai_agent.packs`; `requirements.txt` installs them with `name @ git+https://...@<tag>`; the loader reads the entry points as well as `packs/`. A pack installed this way is read-only and a new one needs a restart.
7. **`config/` splits in two.** `state_fields.json` is inside each pack (it describes what that pack's steps may read and write). The prices (`gemini_models.json`, `other_models.json`) and the cost tooling data (`budget.json`, `measured_runs.json`) are **not** a pack's: they describe providers, stay global in one place, and are read by `PriceListLoader` and the cost scripts as today. Each pack holds only the model sets its own profiles use; the MCP servers nothing uses and `profiles/_unverified/` are left out of the packs.
8. **A minimal `pack.json`** *(changed by Q16)*. The folder name is the pack name. A pack declares the environment variables it needs in `pack.json` (`requires_env`, names only, never values) and the service refuses to start when one is missing. Name, version and description are added when the store needs them.
9. **The store comes last.** A catalog file listing packs (name, repository, version) and an installer are a later epic. Only local packs that the maintainer places are loaded; a pack carries prompts, model choices and MCP server URLs that decide where the user's words go, so a trust model (signed packs or an allowlist of sources) comes before any installer.

## Consequences

- **Breaking change for the client.** The profile names change and the profile becomes compulsory, so Orchestrator (which sends none today) gets an error on every message until the maintainer changes it, after the epic. `docs/api/api.md`, the web UI (its Dashboard gets a pack column and filter), the tests and the golden file name the new names.
- **Secrets for private packs.** A private pack is installed with its own read-only token, named in its `requirements.txt` line as `${PACK_TOKEN_<NAME>}` and given to the build through a BuildKit secret mount; no value is in a file or an image layer.
- **The loader gains a level.** `ConfigurationSnapshot` is built from a list of packs; each pack is assembled with the existing checks and only the profiles are merged. Two packs producing the same profile name are refused naming both.
- **Admin routes.** `PUT/GET/DELETE /admin/definitions/{kind}/{name}` must say which pack a definition belongs to, and a pack installed as a package cannot be written to (the call is refused or saved to an override folder: decided in the epic).
- **Tooling and documents.** `check_agent.py`, `split_schemas.py`, `model_tables.py`, `describe_layers.py`, `check_docs.py` and every document that names `resources/` change; the golden file changes on purpose once, because every profile hash changes with its name.
- **Duplication costs.** A fix to a shared prompt is made in each pack that has a copy.
- **Not done by this ADR:** the store, the registry, the installer, `pack.json`, any change to what a profile does.

## Alternatives considered

- **Subfolders per type inside `resources/`.** Tidier, but the capability is still spread over every folder and nothing can be added or removed as a unit.
- **Packs that depend on a shared `core` pack.** No duplication, but a pack is no longer alone; refused by the maintainer.
- **A broken pack disabled and logged** (how a broken non-`default` profile is handled today). Refused by the maintainer: the service fails until it is fixed.
