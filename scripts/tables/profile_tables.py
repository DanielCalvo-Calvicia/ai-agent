"""
What an assembled profile is made of and what a full plan costs with it: one table per profile (PR-005 sections 9 and 10, T-05.17; rebuilt on the objects of the new layers in T-10.15).

    ProfileTables(assembly, servers).explain("special")     the rows of one profile: step, kind, models and where they come from, tools, prompt, cost
    ProfileTables.text(report)                              the same as text (`python scripts/check_agent.py --explain special`)
    ProfileTables(assembly, servers).markdown()             docs/models/profiles.md: one section per profile (`python scripts/model_tables.py --profiles`)

The steps, the models and the tools come from the ASSEMBLED profile (its flow, its model sets, its tool scopes, its prompt overrides), through `application/inspection`. The cost
is an ESTIMATE of one message with a big plan (5 actions x 5 subactions, 5 tool actions: `cost_estimate.usage()`), with the prices of config/*_models.json; a step the estimate
has no token model for (the movement and gesture steps) shows no cost and the total is then partial.
"""
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult
from session_runtime.application.selector.tool_scopes import ToolScopes
from session_runtime.domain.operations.models.model_chooser import ModelChooser
from engine.domain.base_objects.step.value_objects.step_kind import StepKind
from scripts.tables.budget_table import combined
from scripts.tables.cost_estimate import price, usage as plan_usage

PROJECT_ROOT = os.path.abspath(os.path.join(
    os.path.dirname(__file__),
    "..",
    "..",
))
DOC_PATH = os.path.join(PROJECT_ROOT, "docs", "models", "profiles.md")
EXECUTOR = "action_executor"          # the step that runs the per-action steps


def step_id_value(step: Any) -> Any:
    return step.id.value


def money(amount: Optional[float]) -> str:
    if amount is None:
        return "-"
    if amount == 0:
        return "$0"
    if amount < 0.01:
        return f"${amount:.4f}"
    if amount < 1:
        return f"${amount:.3f}"
    return f"${amount:.2f}"


# Used by: `CheckAgent`, `in_use()`, `load_pack_tables()`, `load_tables()`, `show_profiles()`, `show_step()`, `confirm()`, `main()`, `main_packs()`,
# `PackTables`; the tests also use it.
# Path: scripts/check_agent.py, scripts/model_tables.py, scripts/run_profile.py, scripts/tables/pack_tables.py
# Used for: building the tables of `docs/models/profiles.md`, one per profile.
class ProfileTables:
    _assembly: AssemblyResult
    _config: AgentConfiguration
    _server_names: Optional[List[str]]
    _catalog: Dict[str, Any]
    _usages: Dict[str, Any]

    def __init__(self, assembly: AssemblyResult, server_names: Optional[Sequence[str]] = None, models: Optional[Dict[str, Any]] = None) -> None:
        """`server_names`: the configured servers a profile may reach (for the tools column; None: no tools column); `models`: id -> price entry (the catalog of config/)."""
        self._assembly = assembly
        self._config = assembly.configuration
        if server_names is None:
            self._server_names = None
        else:
            self._server_names = list(server_names)
        if models is not None:
            self._catalog = models
        else:
            self._catalog = {model["id"]: model for model in combined()["models"]}
        self._usages = {step_usage.step: step_usage for step_usage in plan_usage()}

    @property
    def names(self) -> List[str]:
        return sorted(self._config.profiles)

    def steps_of(self, name: str) -> List[Tuple[str, bool]]:
        """(step, run by the action executor) in order: the steps of the flow, the per-action steps after the executor."""
        flow = self._config.flow_of(self._config.profile(name))
        steps: List[Tuple[str, bool]] = []
        for step in flow.step_names:
            steps.append((step, False))
            if step == EXECUTOR:
                per_action_steps = sorted(
                    self._config.steps.values(),
                    key=step_id_value,
                )
                for per_action_step in per_action_steps:
                    if per_action_step.kind is StepKind.LLM_PER_ACTION:
                        steps.append((per_action_step.name.value, True))
        return steps

    def explain(self, name: str) -> Dict[str, Any]:
        profile = self._config.profile(name)
        flow_name = self._config.flow_of(profile).name.value
        chooser = ModelChooser(profile, self._config.model_sets)
        overrides = self._assembly.prompt_overrides.get(name, {})
        rows: List[Dict[str, Any]] = []
        for step_name, by_executor in self.steps_of(name):
            step = self._config.step(step_name)
            prompt_file = ""
            if step.prompt is not None and step.prompt.file:
                prompt_file = step.prompt.file
            row: Dict[str, Any] = {
                "step": step_name,
                "kind": step.kind.value,
                "by_executor": by_executor,
                "models": [],
                "source": "",
                "tools": None,
                "prompt": prompt_file,
                "prompt_override": "",
                "calls": None,
                "visible": None,
                "thinking": None,
            }
            if step.kind is not StepKind.CODE:
                row["models"] = chooser.models_for(flow_name, step_name, step.default_models).ids()
                row["source"] = chooser.source_for(flow_name, step_name)
                override = overrides.get(step_name)
                replace_text = None
                append_text = None
                if override:
                    replace_text = override.replace
                    append_text = override.append
                override_parts = []
                for part, part_text in (
                    ("replace", replace_text),
                    ("append", append_text),
                ):
                    if part_text:
                        override_parts.append(part)
                row["prompt_override"] = "+".join(override_parts)
                if self._server_names is not None and step_name in (
                    "project_manager",
                    "mcp_operator",
                ):
                    tool_step_name = step_name
                    if step_name == "mcp_operator":
                        tool_step_name = EXECUTOR
                    tool_scopes = ToolScopes(
                        profile,
                        self._config.flow_of(profile),
                    )
                    row["tools"] = tool_scopes.server_names(
                        self._server_names,
                        tool_step_name,
                    )
                used = self._usages.get(step_name)
                model = self._catalog.get(row["models"][0])
                if used is not None and used.calls and model is not None:
                    priced = {**model, "price_note": model.get("price_note", "")}
                    visible_price = price(
                        priced,
                        used,
                        False,
                    )
                    thinking_price = price(
                        priced,
                        used,
                        True,
                    )
                    row["calls"] = used.calls
                    row["visible"] = visible_price
                    row["thinking"] = thinking_price
            rows.append(row)
        priced_rows = []
        for row in rows:
            if row["visible"] is not None:
                priced_rows.append(row)
        llm_row_count = 0
        for row in rows:
            if row["kind"] != "code":
                llm_row_count += 1
        if profile.own_flow is None:
            flow_label = flow_name
        else:
            flow_label = "(its own steps)"
        if profile.models is not None and hasattr(
            profile.models,
            "to_value",
        ):
            models_value = profile.models.to_value()
        else:
            models_value = profile.to_dict().get("models")
        tested_value = None
        if profile.tested:
            tested_value = profile.tested.value
        return {
            "profile": name,
            "flow": flow_label,
            "hash": self._assembly.hashes.hash_of(name),
            "return": profile.default_return.value,
            "requires": [field.value for field in profile.inputs.requires],
            "accepts": [field.value for field in profile.inputs.accepts],
            "tested": tested_value,
            "models": models_value,
            "rows": rows,
            "visible": sum(row["visible"] for row in priced_rows),
            "thinking": sum(row["thinking"] for row in priced_rows),
            "partial": len(priced_rows) < llm_row_count,
        }

    @staticmethod
    def text(report: Dict[str, Any]) -> str:
        rows = []
        for report_row in report["rows"]:
            if report_row["tools"] is None:
                tools = ""
            else:
                tools = ", ".join(report_row["tools"]) or "none"
            prompt = report_row["prompt"]
            if report_row["prompt_override"]:
                prompt += f" ({report_row['prompt_override']})"
            step_label = report_row["step"]
            if report_row["by_executor"]:
                step_label = "  " + step_label
            if report_row["models"]:
                models_label = ", ".join(report_row["models"])
            else:
                models_label = "plain code"
            rows.append((
                step_label,
                report_row["kind"],
                models_label,
                report_row["source"],
                tools,
                prompt,
            ))
        header = ("step", "kind", "models (the first answers)", "comes from", "tools", "prompt")
        widths = []
        for column in range(5):
            longest = 0
            for row in rows + [header]:
                longest = max(
                    longest,
                    len(row[column]),
                )
            widths.append(longest + 2)
        lines = [
            f"profile {report['profile']}: flow {report['flow']}, models {report['models']}",
            f"hash {report['hash']}",
            f"answers with {report['return']}; requires {report['requires'] or 'nothing'}; accepts {report['accepts'] or 'nothing'}; tested {report['tested'] or 'never'}",
            "",
        ]
        for row in [header] + rows:
            lines.append("".join(row[column].ljust(widths[column]) for column in range(5)) + row[5])
        partial_note = ""
        if report["partial"]:
            partial_note = "; PARTIAL: some steps have no token estimate or no price"
        lines += [
            "",
            f"cost of one message with a big plan (5 actions x 5 subactions, 5 tool actions; an estimate): {money(report['visible'])} visible, "
            f"{money(report['thinking'])} with thinking" + partial_note,
        ]
        return "\n".join(lines) + "\n"

    def markdown(self) -> str:
        lines = [
            "# The profiles: what each is made of and what a full plan costs",
            "",
            "_Generated by `python scripts/model_tables.py --profiles` from the assembled profiles of every pack (`packs/<pack>/profiles/`, `flows/`, `step_defs/`, `model_sets/`; a profile is named `<pack>-<profile>`) and the prices of "
            "`resources/config/*_models.json`. Do not edit by hand. The same for one profile, as text: `python scripts/check_agent.py --explain <profile>`._",
            "",
            "The cost is an **estimate** of one message with a big plan (5 actions x 5 subactions = 30 actions, 5 tool actions), with the token model of "
            "`scripts/tables/cost_estimate.py`. A step with no token model (the movement and gesture steps) or no price shows `-` and the total of that profile is marked "
            "partial. The model of a step is the first of its list (the next ones are the fallback).",
        ]
        for name in self.names:
            report = self.explain(name)
            lines += [
                "",
                f"## `{name}`",
                "",
                f"- Flow `{report['flow']}`, models `{report['models']}`, answers with `{report['return']}`, "
                f"requires {', '.join(f'`{required}`' for required in report['requires']) or 'nothing'}, tested {report['tested'] or 'never'}.",
                f"- Hash of the assembled profile: `{report['hash'][:12]}` (the first 12 characters).",
                "",
                "| Step | Kind | Model | Comes from | Tools | Prompt | Calls | Visible | With thinking |",
                "|---|---|---|---|---|---|---|---|---|",
            ]
            for report_row in report["rows"]:
                if report_row["tools"] is None:
                    tools = ""
                else:
                    tool_names = []
                    for tool_name in report_row["tools"]:
                        tool_names.append(f"`{tool_name}`")
                    tools = ", ".join(tool_names) or "none"
                prompt = ""
                if report_row["prompt"]:
                    prompt = f"`{report_row['prompt']}`"
                if report_row["prompt_override"]:
                    prompt += f" ({report_row['prompt_override']})"
                executor_mark = ""
                if report_row["by_executor"]:
                    executor_mark = "↳ "
                if report_row["models"]:
                    model_label = "`" + report_row["models"][0] + "`"
                else:
                    model_label = "plain code"
                calls_label = "-"
                if report_row["calls"] is not None:
                    calls_label = report_row["calls"]
                lines.append(f"| {executor_mark}{report_row['step']} | {report_row['kind']} | {model_label} | "
                             f"{report_row['source']} | {tools} | {prompt} | {calls_label} | {money(report_row['visible'])} | {money(report_row['thinking'])} |")
            partial_mark = ""
            if report["partial"]:
                partial_mark = " (partial)"
            lines.append(f"| **Total for one message** | | | | | | | **{money(report['visible'])}** | **{money(report['thinking'])}** |" + partial_mark)
        return "\n".join(lines) + "\n"
