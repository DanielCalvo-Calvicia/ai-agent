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
- `prompts/0_generic_prompt.txt`, `prompts/capabilities.txt`, `prompts/9_answer_checker.txt` and `config/state_fields.json` are copied in every pack on purpose.
- The prices, the budget and the measured runs are global, in `resources/config/`.
- The folders of definitions have their README in `packs/default/`.
- A request must name its profile (`PROFILE_REQUIRED` otherwise); an old name such as `chat` is `INVALID_PROFILE`.
- Check a change with `python scripts/check_agent.py` (every pack; `--explain <pack>-<profile>`) and `python scripts/split_schemas.py`.
