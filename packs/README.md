# packs/

The agent as **resource packs** ([ADR-025](../docs/decisions/ADR-025-resource-packs.md), epic [T-15](../docs/tasks/T-15_resource-packs/T-15_resource-packs.md)). A pack is a folder with everything a group of profiles needs, and nothing it needs from another pack:

```
packs/<pack>/
  pack.json          {"requires_env": ["NAME", ...]}   the variables the pack needs (names only); the service does not start if one is not set
  profiles/ flows/ step_defs/ model_sets/ mcps/        the definitions (JSON), as `resources/` held them before
  prompts/ schema/response/ config/state_fields.json   the prompts, the schema trees and the catalog of the fields of the state
```

| Pack | Profiles (public name `<pack>-<profile>`) | Needs |
|---|---|---|
| `default` | `default-default`, `default-identification`, `default-chat` | `GOOGLE_API_KEY`, `ANTHROPIC_API_KEY` |
| `dynamics` | `dynamics-dynamics`, `dynamics-dynamics_fast`, `dynamics-dynamics_fast_triage`, `dynamics-special` | `ANTHROPIC_API_KEY`, `DYNAMICS_MCP_URL` |
| `robot` | `robot-movement`, `robot-gesture` | `GOOGLE_API_KEY` |

- The pack `default` must exist; it is part of this repository for ever. The others can be their own repositories and be installed as pip packages ([guide](../docs/configuration/pack-authoring.md), T-15.10); a package pack is read-only and a pack name held twice is refused.
- Names inside a pack are local: two packs may each have a step called `triage_specialist`. A pack is assembled on its own and a broken pack stops the service.
- `prompts/0_generic_prompt.txt`, `prompts/capabilities.txt` and `prompts/9_answer_checker.txt` are copied in every pack on purpose: the runtime reads them for every call.
- **A pack holds only what its profiles reach** (T-15.15), except `default`, which keeps every basic step and what is derived from them: no flow, step, model set, MCP server, prompt or schema tree that no profile of the pack uses, and `config/state_fields.json` lists only the fields its steps and profiles declare. `tests/packs/test_packs_hold_only_what_they_use.py` checks it. A schema tree is generated whole from its `full.schema.json`; a pack that reads one node of a tree (`robot` reads `next_step` of `general`) keeps a `full.schema.json` with only that node, the same word for word.
- The prices, the budget and the measured runs are global, in `resources/config/`.
- The folders of definitions have their README in `packs/default/`.
- A request must name its profile (`PROFILE_REQUIRED` otherwise); an old name such as `chat` is `INVALID_PROFILE`.
- Check a change with `python scripts/check_agent.py` (every pack; `--explain <pack>-<profile>`) and `python scripts/split_schemas.py`.
