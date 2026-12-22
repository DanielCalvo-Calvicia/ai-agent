# Writing a pack and installing it as a package

How to make a pack of ai-agent ([ADR-025](../decisions/ADR-025-resource-packs.md), epic [T-15](../tasks/T-15_resource-packs/T-15_resource-packs.md), task T-15.10) and how the service finds it. A pack is the profiles of a feature with everything they need; it depends on no other pack.

## 1. The pack

The layout is the one of `packs/<pack>/` ([packs/README.md](../../packs/README.md)): `pack.json` (`{"requires_env": [...]}`, names only), `profiles/ flows/ step_defs/ model_sets/ mcps/ prompts/ schema/response/ config/state_fields.json`. The names rule: a pack and a profile use lower-case letters, digits and `_`; the public name of a profile is `<pack>-<profile>`. Copy what you need from `default` (the generic prompts and the steps your profiles use) and **keep only what your profiles reach**: a flow, step, model set, server, prompt or schema tree that no profile uses is refused by the repository's own test for its packs (T-15.15), and `config/state_fields.json` lists only the fields your steps and profiles declare. The duplication is on purpose.

Check it before you publish it: put it in a `packs/` folder next to `default` and run `python scripts/check_agent.py` (every pack) or `--explain <pack>-<profile>`.

## 2. Where the service looks

The service reads two places, together, when it starts (and on a reload for the folders):

1. the folders of `packs/` (or of `AI_AGENT_PACKS_DIR`): the pack `default` is always here and is never anything else;
2. the packages installed in its environment that declare an entry point of the group **`ai_agent.packs`**: the entry point's name is the pack name and its value is the importable package that holds the pack's files (`dynamics = ai_agent_resource_dynamics`).

The rules, all checked when the packs are listed and all stopping the start-up with the names in the message:

- a pack name held twice (two folders cannot, but a folder and a package, or two packages, can) is refused;
- a package called `default` is refused;
- a package whose files cannot be found on disk (a zipped install) is refused.

A package pack is **read-only**: `PUT` and `DELETE` of its definitions through `/admin` answer `PACK_READ_ONLY`; reads work. Installing or removing one needs a **restart** (the installed packages are read once). To change a package pack, change its repository and publish a new tag.

## 3. The repository of a pack

One repository per pack, named `ai-agent-resource-<pack>`; versions are tags `vMAJOR.MINOR.PATCH`. The skeleton is made from a pack folder:

```powershell
& windows\Scripts\python.exe scripts\make_pack_package.py packs\dynamics --out ..\skeletons
```

It writes `ai-agent-resource-dynamics/` with `pyproject.toml` (the package data `**/*.json`, `**/*.txt`, `**/*.md` and the entry point), the package `ai_agent_resource_dynamics/` with a copy of the pack, a `README.md` and the workflow `check` (a file in the skeleton's own `.github` folder; it checks out ai-agent, puts the pack next to `default` and runs `check_agent.py`; it needs the repository Variable `AI_AGENT_REPOSITORY` and the Secret `AI_AGENT_READ_TOKEN`). It refuses `default`, an invalid pack and an output folder that exists. Creating the repository, the tag and the secrets is the maintainer's.

## 4. Installing it

In `requirements.txt` of ai-agent, one line per package pack, from the git tag:

```
ai-agent-resource-dynamics @ git+https://github.com/<owner>/ai-agent-resource-dynamics.git@v1.0.0
```

A private repository needs a read-only token per pack (`${PACK_TOKEN_DYNAMICS}` in the URL, a BuildKit secret in the image build): that is T-15.11 and is **written there, not run**. For development, `pip install -e ../ai-agent-resource-dynamics` in the environment of ai-agent: a change in the files is read on the next reload of the service.

## 5. What is tested

`tests/engine/infrastructure/outbound/config/test_installed_packs.py` installs a fake package (a real `dist-info` with the entry point on `sys.path`) and checks: the pack is found next to the folders and is read-only; `robot` loads with the same profiles and the same hashes from a package as from a folder; a package `default`, a name held twice and a package that cannot be imported are refused with the names; `tests/scripts/test_make_pack_package.py` makes the skeleton of `robot` and assembles it as an installed package. **Not done yet:** installing a package with `pip` in a throw-away virtual environment, and running the pack workflow in GitHub (no repository exists yet).
