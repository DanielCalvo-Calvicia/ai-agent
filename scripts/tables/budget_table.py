"""
Builds docs/models/models_per_step_budget.md: the models of every provider, per step, with what they cost against a monthly
budget (config/budget.json). Prices and ratings: config/gemini_models.json and config/other_models.json.
`python scripts/model_tables.py --budget` writes the document.
"""
import json
import os
from typing import Any, Dict, List

from scripts.tables.cost_estimate import THINKING_FACTOR, StepUsage, price, rows_for, total_row, usage
from scripts.tables.model_table import PROJECT_ROOT, blended, load_models

OTHER_PATH = os.path.join(PROJECT_ROOT, "resources", "config", "other_models.json")
BUDGET_PATH = os.path.join(PROJECT_ROOT, "resources", "config", "budget.json")
MEASURED_PATH = os.path.join(PROJECT_ROOT, "resources", "config", "measured_runs.json")
DOC_PATH = os.path.join(PROJECT_ROOT, "docs", "models", "models_per_step_budget.md")

LEVEL_WHY = {
    "best": "the right size and price for this step",
    "good": "works well for this step",
    "ok": "works, but weaker, slower or dearer than needed",
    "weak": "likely to give poor results here",
    "avoid": "wasteful here (dearer or slower than the step needs)",
}
PROVIDER_NAMES = {
    "google": "Google",
    "groq": "Groq",
    "openai": "OpenAI",
    "anthropic": "Anthropic",
    "mistral": "Mistral",
    "deepseek": "DeepSeek",
}
WORKS_TEXT = {
    "tested": "yes, tested",
    "should work, untested": "should (no key to test)",
    "needs adapter change": "needs adapter change",
    "not available": "no (API refused it)",
}


def read(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as json_file:
        return json.load(json_file)


def load_budget() -> Dict[str, Any]:
    return read(BUDGET_PATH)


def budget_usd_per_message(budget: Dict[str, Any]) -> float:
    return budget["eur_per_month"] * budget["usd_per_eur"] / budget["messages_per_month"]


def eur(usd: float, budget: Dict[str, Any]) -> float:
    return usd / budget["usd_per_eur"]


def combined() -> Dict[str, Any]:
    """The models of every provider in one list, cheapest first, with the same shape as gemini_models.json."""
    google, other = load_models(), read(OTHER_PATH)
    models: List[Dict[str, Any]] = []

    for google_model in google["models"]:
        refused = google_model["api_check"].startswith("FAILED")
        untried = google_model["api_check"].startswith("not called")
        if refused:
            works_today = "not available"
        elif untried:
            works_today = "should work, untested"
        else:
            works_today = "tested"
        if refused or untried:
            adapter_note = google_model["api_check"]
        else:
            adapter_note = "Works today. Answered a test call."
        models.append({
            **google_model,
            "provider": "google",
            "works_today": works_today,
            "adapter_note": adapter_note,
            "output_multiplier": 1.0,
        })
    for other_model in other["models"]:
        models.append({
            **other_model,
            "ratings": {step: [
                level,
                LEVEL_WHY[level],
            ] for step, level in other_model["ratings"].items()},
            "api_check": other_model["works_today"],
            "free_tier": False,
        })

    models.sort(key=blended)
    return {
        "steps": google["steps"],
        "step_tokens": google["step_tokens"],
        "message_tokens": google["message_tokens"],
        "_levels": google["_levels"],
        "models": models,
        "_source_other": other["_source"],
        "_works_today": other["_works_today"],
        "_ratings_other": other["_ratings"],
    }


def measured_cost(run: Dict[str, Any], prices: Dict[str, Dict[str, Any]]) -> float:
    """USD of one measured message: sent x input price + (answered + thinking) x output price."""
    model = prices[run["id"]]
    return (run["sent"] * model["input"] + (run["answered"] + run["thinking"]) * model["output"]) / 1e6


def profile_choice(catalog: Dict[str, Any], config: Dict[str, Any], name: str) -> Dict[str, Dict[str, Any]]:
    by_id = {model["id"]: model for model in catalog["models"]}
    profile = config["profiles"][name]
    return {step: by_id[profile.get(step) or profile["default"]] for step in catalog["steps"]}


def _usd(amount: float) -> str:
    if amount == 0:
        return "$0"
    if amount < 0.01:
        return f"${amount:.4f}"
    if amount < 1:
        return f"${amount:.3f}"
    return f"${amount:.2f}"


def _eur(amount: float) -> str:
    if amount == 0:
        return "0"
    return f"{amount:.2f}"


def markdown(catalog: Dict[str, Any], config: Dict[str, Any], budget: Dict[str, Any], measured: Dict[str, Any]) -> str:
    steps = catalog["steps"]
    models = catalog["models"]
    big, small = budget["big_plan"], budget["small_plan"]
    big_usage = usage(big["actions"], big["subactions"], big["tools"])
    small_usage = usage(small["actions"], small["subactions"], small["tools"])
    limit_usd = budget_usd_per_message(budget)
    limit_eur = budget["eur_per_month"] / budget["messages_per_month"]
    prices = {model["id"]: model for model in models}
    nodes = big["actions"] * (1 + big["subactions"])
    active = config.get("profile")

    lines = [
        "# Models for each step, within a budget",
        "",
        "_Generated from `resources/config/gemini_models.json`, `resources/config/other_models.json`, `resources/config/measured_runs.json` and "
        "`resources/config/budget.json` by `scripts/model_tables.py --budget`. Edit those files, not this one._",
        "",
        "## The budget",
        "",
        f"- **{budget['eur_per_month']} EUR a month at most, for {budget['messages_per_month']:,} messages** = "
        f"{limit_eur:.3f} EUR = **${limit_usd:.4f} per message** ({budget['rate_source']}).",
        f"- The worst case is used: **every message has a big plan of {nodes} actions** ({big['actions']} actions with "
        f"{big['subactions']} subactions each, {big['tools']} of them with a tool). A message with a small plan of "
        f"{small['actions']} actions costs far less, so the real month will be under the budget.",
        f"- {load_models()['_source']}",
        f"- {catalog['_source_other']}",
        f"- {catalog['_ratings_other']} Ratings: " + "; ".join(f"**{level}** = {meaning}" for level, meaning in catalog["_levels"].items()) + ".",
        "",
        "## 1. What was measured, and what it changes",
        "",
        "One real message was sent through the whole agent with each model on every step "
        f"(\"{measured['message']}\"). Tokens as the provider counted them; **thinking = total - sent - answered**.",
        "",
        "| Model | Calls | Sent | Answered | Thinking | Cost of that message | Per 1,000 such messages |",
        "|---|---|---|---|---|---|---|",
    ]
    def run_cost(run: Dict[str, Any]) -> float:
        return measured_cost(run, prices)

    runs = sorted(
        measured["runs"],
        key=run_cost,
    )
    for run in runs:
        cost = measured_cost(run, prices)
        lines.append(f"| `{run['id']}` | {run['calls']} | {run['sent']:,} | {run['answered']:,} | {run['thinking']:,} | "
                     f"{_usd(cost)} | {_usd(cost * 1000)} = {_eur(eur(cost * 1000, budget))} EUR |")

    lines += [
        "",
        "- **Thinking is billed, and the API hides it.** `gemini-2.5-flash` thought 2,484 tokens for 3,194 answered "
        "(44% more output) and `gemini-3.8-flash` 3,611 for 2,357 (150% more). Google's `completion_tokens` does not include "
        "them; only `total_tokens` does. The two lite models thought nothing. This is why the Flash models cost 4 to 14 times "
        "more than the lite ones on the same message.",
        "- `openai/gpt-oss` (Groq) is a reasoning model too, but its reasoning is inside the counted output tokens "
        "(about 2.5 times the visible answer, measured), and its price is low: it cost about the same as the lite models.",
        "- A switch exists to turn thinking off: with `reasoning_effort=\"none\"` `gemini-2.5-flash` thought 0 tokens instead of 411 on a "
        "test question (tested with a direct call). The agent does not send it yet, so a thinking model is still billed for thinking.",
        "",
        "## 2. Profiles and their cost",
        "",
        f"Cost of one message, thinking included. The limit is **${limit_usd:.4f} ({limit_eur:.3f} EUR)**. "
        f"Big plan = {nodes} actions; small plan = {small['actions']} actions.",
        "",
        "| Profile | Big plan, USD | Big plan, EUR per 1,000 messages | Fits the budget? | Small plan, USD | Providers | Active |",
        "|---|---|---|---|---|---|---|",
    ]

    strongest = {}
    from scripts.tables.cost_estimate import choice_strongest
    candidates = [("strongest (per step, from the earlier table)", choice_strongest(catalog))]
    candidates += [(name, profile_choice(catalog, config, name)) for name in config["profiles"]]
    for name, choice in candidates:
        big_total = total_row(rows_for(choice, big_usage))["thinking"]
        small_total = total_row(rows_for(choice, small_usage))["thinking"]
        providers = ", ".join(sorted({PROVIDER_NAMES[model["provider"]] for model in choice.values()}))
        fits = "**yes**" if big_total <= limit_usd else "no"
        lines.append(f"| {name} | {_usd(big_total)} | {_eur(eur(big_total * 1000, budget))} | {fits} | {_usd(small_total)} | "
                     f"{providers} | {'yes' if name == active else ''} |")

    lines += [
        "",
        "### What each step uses in the profiles that fit, and what it costs (big plan)",
        "",
    ]
    fitting = []
    for candidate_name, candidate_choice in candidates:
        if candidate_name not in config["profiles"]:
            continue
        if total_row(rows_for(candidate_choice, big_usage))["thinking"] <= limit_usd:
            fitting.append(candidate_name)
    for name in fitting:
        choice = dict(candidates)[name]
        rows = rows_for(choice, big_usage)
        total = total_row(rows)
        lines += [
            f"**{name}**",
            "",
            "| Step | Model | Calls | Cost (thinking included) |",
            "|---|---|---|---|",
        ]
        for row in rows:
            lines.append(f"| {row['step']} | `{row['model']}` | {row['calls']} | {_usd(row['thinking'])} |")
        lines += [
            f"| **Total** | | {sum(step_usage.calls for step_usage in big_usage)} | **{_usd(total['thinking'])}** "
                      f"= {_eur(eur(total['thinking'] * 1000, budget))} EUR per 1,000 messages |",
            "",
        ]
        if "_about" in config["profiles"][name]:
            lines += [config["profiles"][name]["_about"], ""]

    lines += [
        "To use one: name that model set in the profile (`\"models\": \"budget50\"`); to change a step, write its entry in "
        "`model_sets/<name>.json` (`--step=<step>` of `model_tables.py` shows the options).",
        "",
        "## 3. All the models, cheapest first",
        "",
        "`Works today`: **yes, tested** = run end to end through this agent with this project's key, 0 problems; "
        "**should (no key to test)** = the API accepts what the agent sends, but there is no key in `.env`; "
        "**needs adapter change** = the agent would have to change first (see the note under the table).",
        "",
        "| # | Name | Provider | Model id | In $/1M | Out $/1M | Blended $/1M | Works today | Reasoning |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for number, model in enumerate(models, 1):
        star = ""
        if model["price_note"]:
            star = "*"
        lines.append(f"| {number} | {model['name']} | {PROVIDER_NAMES[model['provider']]} | `{model['id']}` | {model['input']:.3f} | "
                     f"{model['output']:.2f}{star} | {blended(model):.2f} | {WORKS_TEXT[model['works_today']]} | {model['thinking']} |")
    price_footnotes = []
    for model in models:
        if model["price_note"]:
            price_footnotes.append(f"\\* {model['name']}: {model['price_note']}")
    lines += [
        "",
        *price_footnotes,
        "",
        "Notes on what each model needs:",
        "",
    ]
    for model in models:
        if model["works_today"] != "tested":
            lines.append(f"- `{model['id']}`: {model['adapter_note']}")

    lines += [
        "",
        "## 4. One table per step",
        "",
        "Each table lists the models rated better than **avoid** for the step, cheapest first. "
        "`Cost of the step` is what all the calls of that step cost in one message with the big plan, thinking included. "
        "`Per 1,000 messages` is the same in EUR.",
        "",
    ]
    for step, need in steps.items():
        step_usage = next(candidate for candidate in big_usage if candidate.step == step)
        token_entry = catalog["step_tokens"][step]
        lines += [
            f"### {step}",
            "",
            need,
            "",
            f"Big plan: {step_usage.calls} call(s), {step_usage.input_tokens:,} tokens sent and {step_usage.output_tokens:,} answered "
            f"(measured per call with gemini-2.5-flash: {token_entry['tokens']:,} tokens; {token_entry['note']}).",
            "",
            "| Model | Provider | Model id | In $/1M | Out $/1M | Cost of the step | EUR per 1,000 messages | Works today | Rating | Use it |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for model in models:
            level = model["ratings"][step][0]
            if level == "avoid":
                continue
            cost = price(model, step_usage, True)
            lines.append(f"| {model['name']} | {PROVIDER_NAMES[model['provider']]} | `{model['id']}` | {model['input']:.3f} | "
                         f"{model['output']:.2f}{'*' if model['price_note'] else ''} | {_usd(cost)} | {_eur(eur(cost * 1000, budget))} | "
                         f"{WORKS_TEXT[model['works_today']]} | **{level}** | `\"{step}\": [\"{model['id']}\"]` |")
        lines.append("")

    lines += [
        "## 5. How to choose",
        "",
        "1. One model set for every step: name it in the profile (`\"models\": \"budget50\"`).",
        "2. One step: write the line of the table in the entry of that step of a model set (`model_sets/<name>.json`). "
        "Only models the agent's provider table knows can be chosen (`domain/value_objects/llm_request/model_catalog.py`).",
        "3. See what is in use with its price: `windows\\Scripts\\python.exe scripts\\model_tables.py`.",
        "4. Before you trust a model on a step: run a profile that uses it with `scripts/run_profile.py <profile> --label before`, change the model, "
        "run it again with `--label after` and compare the two reports.",
        "5. To change the budget, the rate or the size of the plans: `resources/config/budget.json`, then `model_tables.py --budget`.",
        "",
    ]
    return "\n".join(lines)
