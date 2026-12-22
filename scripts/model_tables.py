"""
Shows which model answers each step of each profile (nothing is sent to a provider) and writes the generated documents.
(Moved from tests/manual/show_models.py in T-05.17 and rebuilt on the new layers in T-10.15; for one profile in full: `python scripts/check_agent.py --explain <profile>`.)

    python scripts/model_tables.py                 the models of every profile (flow, model set, the model of each step)
    python scripts/model_tables.py --step=<step>   the options of one step, with price and rating, and what each profile uses
    python scripts/model_tables.py --profiles      writes docs/models/profiles.md: one table per profile, from the assembled profile
    python scripts/model_tables.py --write         writes docs/models/gemini_models_per_step.md
    python scripts/model_tables.py --budget        writes docs/models/models_per_step_budget.md
    python scripts/model_tables.py --cost          prints the cost of a plan (--actions=5 --subactions=5 --tools=5); with --write saves docs/models/cost_of_a_full_plan.md
    python scripts/model_tables.py --table         prints the table of models instead of writing it

The models of a step are in the model sets of model_sets/ (an ordered list per step: the first answers, the next ones are the fallback) and in the profiles. Change them by
editing those files; no environment variable chooses a model. The documents are generated: never edit them by hand.
"""
import os
import sys

sys.path.insert(
    0,
    os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
    )),
)
from scripts.script_paths import ScriptPaths  # noqa: E402

ROOT = ScriptPaths.install()

from composition_root.containers.engine.configuration_container import assemble_configuration  # noqa: E402
from composition_root.containers.engine.platform_container import PlatformContainer  # noqa: E402
from composition_root.containers.session_runtime.known_names_container import known_names  # noqa: E402
from scripts.check_agent import CheckAgent, FilesOnlySettings  # noqa: E402
from engine.application.assembly.pack_assembler import PackAssembler  # noqa: E402
from scripts.tables.pack_tables import PackTables  # noqa: E402
from scripts.tables.budget_table import DOC_PATH as BUDGET_DOC_PATH  # noqa: E402
from scripts.tables.budget_table import MEASURED_PATH, combined, load_budget, markdown as budget_markdown, read as read_json  # noqa: E402
from scripts.tables.cost_estimate import DOC_PATH as COST_DOC_PATH  # noqa: E402
from scripts.tables.cost_estimate import markdown as cost_markdown  # noqa: E402
from scripts.tables.model_table import DOC_PATH, _money, blended, load_models, markdown, per_call, read_config  # noqa: E402
from scripts.tables.profile_tables import DOC_PATH as PROFILES_DOC_PATH, ProfileTables  # noqa: E402


def option(argv, name):
    for argument in argv:
        if argument.startswith(name + "="):
            return argument.split("=", 1)[1]
    return None


def number(argv, name, default):
    option_text = option(argv, name)
    if option_text is not None:
        return int(option_text)
    return default


def load_pack_tables() -> ProfileTables:
    """The tables over every pack, each assembled on its own. Strict: a problem stops it (run `scripts/check_agent.py`)."""
    platform = PlatformContainer.real(ROOT)
    packed = PackAssembler(
        platform.pack_source,
        known_names(),
        FilesOnlySettings(platform.settings),
    ).assemble()
    if packed.problems:
        sys.exit("\n".join(f"error: {key}: {message}" for key, message in sorted(packed.problems.items())))
    server_names = []
    for assembly in packed.assemblies.values():
        for server_name in CheckAgent.server_names(assembly):
            if server_name not in server_names:
                server_names.append(server_name)
    return PackTables(
        packed,
        server_names,
    )


def load_tables() -> ProfileTables:
    """The tables over the assembled agent. Strict: a problem in the files stops it (run `scripts/check_agent.py`)."""
    if os.path.isdir(os.path.join(ROOT, "packs")):
        return load_pack_tables()
    assembly = assemble_configuration(
        PlatformContainer.real(ROOT),
        known_names(),
    )
    problems = CheckAgent.problems(assembly)
    if problems:
        sys.exit("\n".join(f"error: {file}: {message}" for file, message in problems))
    return ProfileTables(
        assembly,
        CheckAgent.server_names(assembly),
    )


def in_use(tables: ProfileTables):
    """step -> [(profile, first model, where it comes from)] for every profile that runs the step."""
    used = {}
    for name in tables.names:
        for row in tables.explain(name)["rows"]:
            if row["models"]:
                used.setdefault(row["step"], []).append((name, row["models"][0], row["source"]))
    return used


def write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as output_file:
        output_file.write(text)
    print(f"written: {path}")


def show_step(step, models_document, tables: ProfileTables):
    if step not in models_document["steps"]:
        sys.exit(f"unknown step {step!r}. Steps: {', '.join(models_document['steps'])}")
    step_tokens = models_document["step_tokens"][step]
    used = in_use(tables).get(step, [])
    now = {model for _, model, _ in used}
    print(f"{step}: {models_document['steps'][step]}\n")
    print(f"About {step_tokens['tokens']:,} tokens per call ({step_tokens['note']}). Calls per message: {step_tokens['calls']}.")
    print("Used by: " + (", ".join(f"{profile} -> {model}" for profile, model, _ in used) or "no profile") + "\n")
    print(f"{'model id':<26}{'in $/1M':>8}{'out $/1M':>9}{'$/call':>10}{'$/1000':>9}  {'rating':<7} why")
    for model_entry in models_document["models"]:
        level, why = model_entry["ratings"][step]
        if model_entry["id"] in now:
            mark = "*"
        else:
            mark = " "
        cost = per_call(model_entry, step_tokens["tokens"])
        print(f"{mark}{model_entry['id']:<25}{model_entry['input']:>8.2f}{model_entry['output']:>9.2f}{_money(cost):>10}{_money(cost * 1000, 2):>9}  {level:<7} {why}")
    print(f"\n* = used by a profile now. To choose: write it in the entry of {step} of a model set (model_sets/<name>.json) or in `overrides` of a profile.")


def show_profiles(tables: ProfileTables, models_document):
    prices = {model_entry["id"]: model_entry for model_entry in models_document["models"]}
    for name in tables.names:
        report = tables.explain(name)
        print(f"\nprofile {name}: flow {report['flow']}, models {report['models']}")
        print(f"  {'step':<28}{'model':<26}{'in $/1M':>9}{'out $/1M':>10}{'blended':>9}   comes from")
        for row in report["rows"]:
            if not row["models"]:
                continue
            model_entry = prices.get(row["models"][0])
            if model_entry:
                cost = f"{model_entry['input']:>9.2f}{model_entry['output']:>10.2f}{blended(model_entry):>9.2f}"
            else:
                cost = f"{'?':>9}{'?':>10}{'?':>9}"
            print(f"  {row['step']:<28}{row['models'][0]:<26}{cost}   {row['source']}")
    print("\n? = not in config/gemini_models.json (another provider, or a model that is not in the table)")
    print("Options of one step: model_tables.py --step=<step>; one profile in full: check_agent.py --explain <profile>")


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return
    models_document = load_models()

    if option(argv, "--step"):
        show_step(
            option(argv, "--step"),
            models_document,
            load_tables(),
        )
    elif "--profiles" in argv:
        write(
            PROFILES_DOC_PATH,
            load_tables().markdown(),
        )
    elif "--budget" in argv:
        write(
            BUDGET_DOC_PATH,
            budget_markdown(
                combined(),
                read_config(),
                load_budget(),
                read_json(MEASURED_PATH),
            ),
        )
    elif "--cost" in argv:
        actions, subactions, tools = number(
            argv,
            "--actions",
            5,
        ), number(
            argv,
            "--subactions",
            5,
        ), number(
            argv,
            "--tools",
            5,
        )
        if not 1 <= subactions <= 10:
            sys.exit("--subactions must be between 1 and 10 (the limit of the agent)")
        text = cost_markdown(models_document, actions, subactions, tools)
        if "--write" in argv:
            write(
                COST_DOC_PATH,
                cost_markdown(models_document),
            )          # only the default size is saved
        else:
            print(text)
    elif "--write" in argv or "--table" in argv:
        text = markdown(
            models_document,
            read_config(),
        )
        if "--write" in argv:
            write(DOC_PATH, text)
        else:
            print(text)
    else:
        show_profiles(
            load_tables(),
            models_document,
        )


if __name__ == "__main__":
    main(sys.argv[1:])
