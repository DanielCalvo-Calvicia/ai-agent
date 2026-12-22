"""
Builds the tables of Gemini models (docs/models/gemini_models_per_step.md) from config/gemini_models.json, the one
place where prices and ratings are kept, and shows the model sets of model_sets/ next to them.
`python scripts/model_tables.py` shows them and writes the documents (moved from `tests/model_table.py`, T-10.15).
"""
import json
import os
from typing import Any, Dict, List, Optional

PROJECT_ROOT = os.path.abspath(os.path.join(
    os.path.dirname(__file__),
    '..',
    '..',
))
MODELS_PATH = os.path.join(PROJECT_ROOT, "resources", "config", "gemini_models.json")
MODEL_SETS_DIR = os.path.join(
    PROJECT_ROOT,
    "resources",
    "model_sets",
)       # the flat layout of before the packs (a `--root` copy of it); the packs are read by `model_set_folders()`
PACKS_DIR = os.path.join(PROJECT_ROOT, "packs")
# The order the tables list the sets in (the order of the old step_models.json); a set that is not here goes after them, by name.
SET_ORDER = (
    "proven",
    "budget",
    "balanced",
    "quality",
    "budget50",
    "claude_sonnet",
    "budget50_groq",
    "google_free",
    "claude_haiku",
    "claude_mixed",
)
DOC_PATH = os.path.join(PROJECT_ROOT, "docs", "models", "gemini_models_per_step.md")

LEVELS = ["best", "good", "ok", "weak", "avoid"]
OK_LEVELS = ("best", "good")


def load_models(path: str = MODELS_PATH) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as models_file:
        return json.load(models_file)


def blended(model: Dict[str, Any]) -> float:
    """(3 x input + 1 x output) / 4, in USD per 1M tokens."""
    return (3 * model["input"] + model["output"]) / 4


def per_message(model: Dict[str, Any], tokens: int) -> float:
    """What one message costs if every call of it used this model (tokens = the size of a message)."""
    return blended(model) * tokens / 1_000_000


def per_call(model: Dict[str, Any], tokens: int) -> float:
    """What one call of a step costs with this model (tokens = the tokens of that call)."""
    return blended(model) * tokens / 1_000_000


def _money(amount: float, decimals: Optional[int] = None) -> str:
    if decimals is not None:
        return f"${amount:,.{decimals}f}"
    if amount >= 0.1:
        return f"${amount:,.2f}"
    if amount < 0.01:
        return f"${amount:.4f}"
    return f"${amount:.3f}"


def best_options(catalog: Dict[str, Any], step: str) -> Dict[str, Optional[Dict[str, Any]]]:
    """For a step: the cheapest model rated best, the cheapest rated best or good, and the strongest (last) rated best."""
    models = catalog["models"]                       # sorted by cost, cheapest first
    best = []
    good = []
    for model in models:
        level = model["ratings"][step][0]
        if level == "best":
            best.append(model)
        if level in OK_LEVELS:
            good.append(model)
    cheapest_best = None
    if best:
        cheapest_best = best[0]
    cheapest_good = None
    if good:
        cheapest_good = good[0]
    strongest = None
    if best:
        strongest = best[-1]
    elif good:
        strongest = good[-1]
    return {
        "cheapest_best": cheapest_best,
        "cheapest_good": cheapest_good,
        "strongest": strongest,
    }


def markdown(catalog: Dict[str, Any], config: Dict[str, Any]) -> str:
    steps: Dict[str, str] = catalog["steps"]
    step_tokens: Dict[str, Dict[str, Any]] = catalog["step_tokens"]
    models: List[Dict[str, Any]] = catalog["models"]
    tokens = catalog["message_tokens"]
    names = list(steps)
    profiles = config.get("profiles", {})
    active = config.get("profile")
    active_profile = profiles.get(active, {})

    def in_use(step: str) -> str:
        return active_profile.get(step) or active_profile.get("default") or "(code default)"

    lines = [
        "# Gemini models for each step",
        "",
        "_Generated from `resources/config/gemini_models.json` by `scripts/model_tables.py --write`. Edit that file, not this one._",
        "",
        f"- {catalog['_source']}",
        f"- {catalog['_api_check']}",
        f"- {catalog['_ratings']}",
        f"- Sorted from the lowest to the highest cost. {catalog['_blend']}",
        "- Ratings: " + "; ".join(f"**{level}** = {meaning}" for level, meaning in catalog["_levels"].items()) + ".",
        "",
        "## 1. Choose the model of each step (summary)",
        "",
        "For each step: what it uses now, and the options. Costs are per call of that step "
        "(blended price x the tokens of one call, see section 3).",
        "",
        "| Step | Uses now | Tokens per call | Cheapest rated best | Cheapest rated good or best | Strongest |",
        "|---|---|---|---|---|---|",
    ]
    for name in names:
        tok = step_tokens[name]["tokens"]
        opts = best_options(catalog, name)

        def cell(model):
            if not model:
                return "none"
            return f"`{model['id']}` {_money(per_call(model, tok))}"

        lines.append(f"| {name} | `{in_use(name)}` | {tok:,} | {cell(opts['cheapest_best'])} | "
                     f"{cell(opts['cheapest_good'])} | {cell(opts['strongest'])} |")

    lines += [
        "",
        "To use a model for a step, write it in the model set the profile uses (`model_sets/<name>.json`): an ordered list, "
        "the first model answers and the next ones are tried when it is out of capacity. "
        "The exact line for every model is in the table of its step (section 3).",
        "",
        "## 2. The models and their cost",
        "",
        "| # | Name | Model id | Input $/1M | Output $/1M | Blended $/1M | $ per message | Status | Test call | Thinking |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for number, model in enumerate(models, 1):
        lines.append("| " + " | ".join([
            str(number),
            model["name"],
            f"`{model['id']}`",
            f"{model['input']:.2f}",
            f"{model['output']:.2f}{'*' if model['price_note'] else ''}",
            _money(
                blended(model),
                2,
            ),
            _money(per_message(model, tokens)),
            model["status"].split(" (")[0].split(",")[0],
            model["api_check"].split(":")[0],
            model["thinking"],
        ]) + " |")
    footnotes = []
    for model in models:
        if model["price_note"]:
            footnotes.append(f"\\* {model['name']}: {model['price_note']}")
    lines += ["", *footnotes]
    lines += [
        "",
        "\"$ per message\" is the blended cost of about "
                  f"{tokens:,} tokens (one message of this agent: 6 to 7 calls in a row) if all its calls used that model.",
        "",
        "| Name | Summary |",
        "|---|---|",
    ]
    for model in models:
        lines.append(f"| {model['name']} | {model['summary']} |")

    lines += [
        "",
        "## 3. One table per step",
        "",
        "Each table lists every model, cheapest first, with its cost for a call of that step and how it should "
        "perform there. `Tokens per call` is what a call of the step used with gemini-2.5-flash in the real runs "
        "(input plus output, thinking included); other models will use somewhat different amounts, and the steps "
        "marked *estimate* were not measured.",
    ]
    for name in names:
        step_token_entry = step_tokens[name]
        tok = step_token_entry["tokens"]
        lines += [
            "",
            f"### {name}",
            "",
            steps[name],
            "",
            f"- Tokens per call: about **{tok:,}** ({step_token_entry['note']}). Calls per message: {step_token_entry['calls']}.",
            f"- Uses now: `{in_use(name)}`.",
            "",
            "| Model | Model id | Input $/1M | Output $/1M | $ per call | $ per 1,000 calls | Rating | Why | Use it |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for model in models:
            level, why = model["ratings"][name]
            lines.append(
                f"| {model['name']} | `{model['id']}` | {model['input']:.2f} | "
                f"{model['output']:.2f}{'*' if model['price_note'] else ''} | {_money(per_call(model, tok))} | "
                f"{_money(per_call(model, tok) * 1000, 2)} | **{level}** | {why} | "
                f"`\"{name}\": [\"{model['id']}\"]` |")

    lines += [
        "",
        "## 4. Model sets in `model_sets/`",
        "",
        f"Set in use: **{active}** (the service runs on it until the profiles choose theirs, T-05.7). "
        "The first model of each entry is shown; the next ones of its list are the fallback.",
        "",
        "| Step | " + " | ".join(profiles) + " |",
        "|---|" + "---|" * len(profiles),
    ]
    for name in names:
        cells = []
        for model_set in profiles.values():
            cells.append(model_set.get(name) or model_set.get("default") or "")
        formatted_cells = []
        for cell_text in cells:
            if cell_text:
                formatted_cells.append(f"`{cell_text}`")
            else:
                formatted_cells.append("")
        lines.append(f"| {name} | " + " | ".join(formatted_cells) + " |")
    lines += [""]
    for profile_name, profile in profiles.items():
        if profile.get("_about"):
            lines.append(f"- **{profile_name}**: {profile['_about']}")

    lines += [
        "",
        "## 5. How to choose",
        "",
        "1. See the options of one step and what it uses now: "
        "`windows\\Scripts\\python.exe scripts\\model_tables.py --step=project_manager`.",
        "2. Choose: write the model in the entry of that step of a model set (`\"project_manager\": [\"gemini-3.8-flash\"]` in "
        "`model_sets/<name>.json`), or in the profile that uses it. To change every step at once: name another model set in the profile "
        "(`budget`, `balanced`, `quality`, `proven`, ...). A change is a file change and a new start: no environment variable chooses a model.",
        "3. A list is an order: the first model answers and the next ones are the fallback when it is out of capacity.",
        "4. Try the model on that step before you trust it: run a profile that uses it with `scripts/run_profile.py <profile> --label before`, "
        "change the model, run it again with `--label after` and compare the two reports message by message.",
        "",
    ]
    return "\n".join(lines)


# ===============================================
#  THE MODEL SETS
# ===============================================

def model_set_folders(path: Optional[str]) -> List[str]:
    """The folders the model sets are read from: the one given, or every `packs/<pack>/model_sets/` (ADR-025), or the flat `resources/model_sets/` of before the packs."""
    if path is not None:
        return [path]
    folders = []
    if os.path.isdir(PACKS_DIR):
        for pack_name in sorted(os.listdir(PACKS_DIR)):
            folder = os.path.join(
                PACKS_DIR,
                pack_name,
                "model_sets",
            )
            if os.path.isdir(folder):
                folders.append(folder)
    if not folders and os.path.isdir(MODEL_SETS_DIR):
        folders.append(MODEL_SETS_DIR)
    return folders


def read_model_sets(path: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
    """The files of model_sets/ by name (a name that starts with `_` is not a set). A set a pack and another pack both hold is read once (the copies are meant to be equal)."""
    files_by_name: Dict[str, str] = {}
    for folder in model_set_folders(path):
        for file_name in os.listdir(folder):
            if file_name.endswith(".json") and not file_name.startswith("_") and file_name[:-5] not in files_by_name:
                files_by_name[file_name[:-5]] = os.path.join(
                    folder,
                    file_name,
                )

    def set_sort_key(set_name: str):
        if set_name in SET_ORDER:
            position = SET_ORDER.index(set_name)
        else:
            position = len(SET_ORDER)
        return (position, set_name)

    sets = {}
    for name in sorted(files_by_name, key=set_sort_key):
        with open(
            files_by_name[name],
            "r",
            encoding="utf-8",
        ) as set_file:
            sets[name] = json.load(set_file)
    return sets


def read_config(path: Optional[str] = None) -> Dict[str, Any]:
    """
    The model sets in the shape the tables use: `profile` is the set the service runs on and `profiles` has, for each set,
    the first model of every entry (the others of a list are its fallback) and its `_about` text.
    """
    from engine.domain.base_objects.model_set.value_objects.model_set_name import DEFAULT_MODEL_SET

    profiles: Dict[str, Dict[str, Any]] = {}
    for name, model_set in read_model_sets(path).items():
        entry: Dict[str, Any] = {}
        if model_set.get("_about"):
            entry["_about"] = model_set["_about"]
        for key, ids in model_set.items():
            if not key.startswith("_") and key not in ("schema_version", "name"):
                entry[key] = ids[0]
        profiles[name] = entry
    return {"profile": DEFAULT_MODEL_SET, "profiles": profiles}
