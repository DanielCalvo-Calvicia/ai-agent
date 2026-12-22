"""
Runs the fixed set of messages (tests/manual/profile_messages.json) on a profile with the REAL models, saves the answers in tests/output/ and writes `tested: <date>` in the
profile (PR-005 section 10, Q06-27, Q08-5, T-05.17; rebuilt on the new layers in T-10.15).

    python scripts/run_profile.py <pack>-<profile>              asks before it runs: it costs money (a few cents per profile). With a `packs/` folder a profile is named
                                                                `<pack>-<profile>` (`dynamics-special`); a root with no `packs/` (the old flat layout) takes the local name
    python scripts/run_profile.py <profile> --yes               does not ask
    python scripts/run_profile.py <profile> --mock              a scripted model, no cost, no keys: for the tests of this script; it never writes the `tested` note
    python scripts/run_profile.py <profile> --root <dir>        another folder with the same layout (profiles/, flows/, ...)
    python scripts/run_profile.py <profile> --messages <file>   another set of messages
    python scripts/run_profile.py <profile> --label before      the report is named ..._<date>_before.md, so a change is run before and after (T-06)

It sends each message to the profile the way the service does, without a session or a token. A profile that needs inputs (`chat` needs the classification) first gets them from
the `identification` profile, and a profile that needs a `reply` (`gesture`) gets the message as the reply. It checks that every message got an answer; whether the answers are
GOOD is for a person to read in the saved file, which lists the `points` of each message as boxes to tick. A message with a `then` makes the profile ask the user and sends the
answer as the next message of the same run. The note `tested: <date>` is written only on a real run when every message got an answer, and it is not part of the profile hash.
Keys come from .env (never printed); the Dynamics message needs the Dynamics service running (`DYNAMICS_MCP_URL`). Nothing is reported to Langfuse from here.
"""
import dataclasses
import datetime
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional

sys.path.insert(
    0,
    os.path.abspath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..",
    )),
)
from scripts.script_paths import ScriptPaths  # noqa: E402

PROJECT_ROOT = ScriptPaths.install()

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult  # noqa: E402
from session_runtime.application.runtime.metrics.helpers.log_llm_call import log_llm_call  # noqa: E402
from session_runtime.application.runtime.metrics.message_metrics import MessageMetrics  # noqa: E402
from engine.application.services.files.price_list_loader import PriceListLoader  # noqa: E402
from engine.application.services.usage.usage_report import UsageReport  # noqa: E402
from session_runtime.domain.operations.inputs.inputs_reader import InputsReader  # noqa: E402
from session_runtime.application.runtime.tools.context_tool_activity import ContextToolActivity  # noqa: E402
from composition_root.containers.engine.capabilities_container import CapabilitiesContainer  # noqa: E402
from composition_root.containers.engine.configuration_container import assemble_configuration  # noqa: E402
from composition_root.containers.engine.mcp_adapters import McpAdapters  # noqa: E402
from composition_root.containers.engine.platform_container import PlatformContainer  # noqa: E402
from composition_root.containers.session_runtime.known_names_container import known_names  # noqa: E402
from composition_root.containers.session_runtime.services_container import profile_runner  # noqa: E402
from scripts.check_agent import CheckAgent, FilesOnlySettings  # noqa: E402
from engine.application.assembly.pack_assembler import PackAssembler  # noqa: E402
from scripts.mock_llm import MockLLM  # noqa: E402
from scripts.tables.profile_tables import ProfileTables  # noqa: E402
from engine.domain.base_objects.model_set.value_objects.price_list import PriceList  # noqa: E402
from session_runtime.application.runtime.profile.profile_runner import ProfileRunner  # noqa: E402
from engine.domain.base_objects.agent_configuration.agent_configuration import AgentConfiguration  # noqa: E402

DEFAULT_MESSAGES = os.path.join(PROJECT_ROOT, "tests", "manual", "profile_messages.json")


def messages_for(profile: str, path: str = DEFAULT_MESSAGES) -> List[Dict[str, Any]]:
    """The messages of the fixed set that make sense for this profile."""
    with open(path, encoding="utf-8") as messages_file:
        messages = json.load(messages_file)["messages"]
    return [message_entry for message_entry in messages if not message_entry.get("profiles") or profile in message_entry["profiles"]]


def points_for(message_entry: Dict[str, Any], profile: str) -> List[str]:
    """What a good answer of this profile to this message must contain (`points_for` replaces `points` for a profile that answers something else)."""
    return list(message_entry.get(
        "points_for",
        {},
    ).get(profile) or message_entry.get("points") or [])


def word_of(enum_or_text: Any) -> str:
    """A str enum prints as `Domains.SYSTEM`: its value is the word."""
    return str(getattr(
        enum_or_text,
        "value",
        enum_or_text,
    ))


def classified_as(response) -> str:
    """What the triage decided, in one line (a profile that answers with no text, `identification`, would show nothing otherwise): the domain, the type and complexity, the next
    step and the questions it asks. Only classification fields, never the user's goal text."""
    if response is None:
        return ""
    response_dict = response.to_dict()
    category, step = response_dict.get("task_category") or {}, response_dict.get("next_step") or {}
    if not category:
        return ""
    asks = "; ".join(step.get("requested_user_input") or [])
    return (f"domain={word_of(category.get('domain'))}, type={word_of(category.get('type'))}, complexity={word_of(category.get('complexity'))}, "
            f"next_step={word_of(step.get('status'))}" + (f", asks: {asks}" if asks else ""))


# Used by: `main()`, `main_packs()`.
# Path: scripts/run_profile.py
# Used for: The service of the agent without its sessions and gates: runs one profile on one message, the `identification` it needs included, and measures what
# it took.
class ProfileRuns:
    """The service of the agent without its sessions and gates: runs one profile on one message, the `identification` it needs included, and measures what it took."""

    assembly: AssemblyResult
    config: AgentConfiguration
    platform: PlatformContainer
    capabilities: CapabilitiesContainer
    mcp: McpAdapters
    runner: ProfileRunner
    prices: PriceList
    inputs: InputsReader
    identifier: Optional["ProfileRuns"]

    def __init__(self, platform: PlatformContainer, capabilities: CapabilitiesContainer, assembly: AssemblyResult, prices: Optional[PriceList] = None,
                 identifier: Optional["ProfileRuns"] = None) -> None:
        """`prices`: the global price list (a pack holds none); `identifier`: the runs of the pack that holds `identification`, for a profile of another pack that needs its inputs."""
        self.assembly = assembly
        self.identifier = identifier
        self.config = assembly.configuration
        self.platform = platform
        self.capabilities = capabilities
        activity = ContextToolActivity()
        self.mcp = capabilities.mcp(assembly.mcp_servers, activity, platform)
        self.runner = profile_runner(
            platform,
            capabilities,
            assembly,
            activity,
            self.mcp,
        )
        if prices is not None:
            self.prices = prices
        else:
            self.prices = PriceListLoader(platform.resources).load()
        self.inputs = InputsReader()

    def identification_runner(self) -> ProfileRunner:
        if self.identifier is not None:
            return self.identifier.runner
        return self.runner

    def metrics_for(self, profile_name: str, message: str) -> MessageMetrics:
        metrics = MessageMetrics(
            self.platform.ids,
            self.prices,
            log_llm_call,
            UsageReport(None),
        )
        metrics.begin_message(
            None,
            "run_profile",
            message,
            profile=profile_name,
            flow=self.config.flow_of(self.config.profile(profile_name)).name.value,
            client="run_profile",
            profile_hash=self.assembly.hashes.hash_of(profile_name),
        )
        return metrics

    def run_message(self, profile_name: str, message: str, then: Optional[str] = None) -> Dict[str, Any]:
        """One message through one profile: what it answered, how many calls, tokens and USD it took (the `identification` it needs included). With `then` (the user's answer to
        a question) the run that paused is resumed with it, as the next message of the same session."""
        profile = self.config.profile(profile_name)
        all_metrics, started = [], time.time()

        def metrics(name: str, text: str) -> MessageMetrics:
            made = self.metrics_for(name, text)
            all_metrics.append(made)
            return made

        values: Dict[str, Any] = {}
        needs = [input_field.value for input_field in profile.inputs.requires]
        if needs == ["reply"]:
            values = self.inputs.read(profile, {"reply": message})
        elif needs:
            identified = self.identification_runner().run(
                "identification",
                message,
                None,
                None,
                metrics("identification", message),
            )
            response = identified.as_response()
            allowed = set(needs) | {input_field.value for input_field in profile.inputs.accepts}
            values = self.inputs.read(
                profile,
                {field_name: field_value for field_name, field_value in (response.to_dict() if response else {}).items() if field_name in allowed},
            )
        run_outcome = self.runner.run(
            profile_name,
            message,
            None,
            None,
            metrics(profile_name, message),
            True,
            values,
        )
        follow = None
        if then is not None and run_outcome.paused is not None:
            follow = self.runner.run(
                profile_name,
                then,
                None,
                run_outcome.paused,
                metrics(profile_name, then),
            )
        costs = []
        for message_metrics in all_metrics:
            message_cost = message_metrics.message_cost()
            if message_cost is not None:
                costs.append(float(getattr(
                    message_cost,
                    "value",
                    message_cost,
                )))
        return {
            "classified": classified_as(run_outcome.as_response()),
            "answer": run_outcome.reply,
            "movements": len(run_outcome.movements),
            "gesture": run_outcome.gesture,
            "awaiting": run_outcome.paused is not None,
            "then_ran": follow is not None,
            "then_answer": follow.reply if follow else "",
            "then_movements": len(follow.movements) if follow else 0,
            "then_awaiting": follow.paused is not None if follow else False,
            "calls": sum(message_metrics.totals().requests for message_metrics in all_metrics),
            "tokens": sum(message_metrics.totals().total for message_metrics in all_metrics),
            "cost_usd": sum(costs) if costs else None,
            "seconds": round(
                time.time() - started,
                1,
            ),
            "error": "",
            "steps": steps_of(all_metrics),
        }

    def run_all(self, profile_name: str, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []
        for message_entry in messages:
            try:
                outcome = self.run_message(
                    profile_name,
                    message_entry["message"],
                    (message_entry.get("then") or {}).get("message"),
                )
            except Exception as error:                         # a failed message is reported, the others still run
                outcome = {
                    "classified": "",
                    "answer": "",
                    "movements": 0,
                    "gesture": False,
                    "awaiting": False,
                    "calls": 0,
                    "tokens": 0,
                    "cost_usd": None,
                    "then_ran": False,
                    "then_answer": "",
                    "then_movements": 0,
                    "then_awaiting": False,
                    "seconds": 0,
                    "steps": [],
                    "error": f"{type(error).__name__}: {error}"[:300],
                }
            results.append({**message_entry, "profile": profile_name, **outcome})
            if outcome["error"]:
                status = "ERROR " + outcome["error"]
            else:
                status = "answered"
            print(f"  {message_entry['id']:<10} {status}  {outcome['calls']} calls, {outcome['tokens']} tokens, {outcome['seconds']} s")
        return results


def steps_of(all_metrics) -> List[Dict[str, Any]]:
    """The calls of the message in the order they were made, each with the seconds it took (the `duration_ms` of its record; T-08.2)."""
    steps = []
    for message_metrics in all_metrics:
        for request_record in message_metrics.request_log:
            steps.append({
                "step": request_record.phase_name,
                "model": request_record.model,
                "seconds": round((request_record.duration_ms or 0) / 1000, 1),
            })
    return steps


def report_path(root: str, profile_name: str, date: str, label: str = "") -> str:
    return os.path.join(
        root,
        "tests",
        "output",
        f"profile_run_{profile_name}_{date}" + (f"_{label}" if label else "") + ".md",
    )


def write_report(root: str, profile_name: str, date: str, results: List[Dict[str, Any]], models: Any, mock: bool, label: str = "") -> str:
    path = report_path(root, profile_name, date, label)
    os.makedirs(
        os.path.dirname(path),
        exist_ok=True,
    )
    total_cost = 0
    for result_entry in results:
        if result_entry["cost_usd"] is not None:
            total_cost += result_entry["cost_usd"]
    lines = [
        f"# Profile `{profile_name}`: run of {date}" + (" (a scripted model: not a real run)" if mock else ""),
        "",
        f"- Models: `{models}`. Messages: {len(results)}. Calls: {sum(result_entry['calls'] for result_entry in results)}. Tokens: {sum(result_entry['tokens'] for result_entry in results):,}. Cost: ${total_cost:.4f}.",
        "- Read each answer against what it must contain and tick the boxes (`[x]`): that judgement is a person's, the script only checks that an answer came back.",
        "- Compare a run with the one before it message by message: better, the same or worse; a change that is worse is reverted (T-06).",
        "",
    ]
    for result_entry in results:
        lines += [
            f"## {result_entry['id']}",
            "",
            f"**Message:** {result_entry['message']}",
            "",
            "**Must contain:**",
            "",
        ]
        lines += [f"- [ ] {point}" for point in points_for(
            result_entry,
            result_entry["profile"],
        )] + [""]
        answer_text = f"**Answer:** {result_entry['answer'] or '(none)'}"
        if result_entry["movements"]:
            answer_text += f"  \nMovements: {result_entry['movements']}"
        if result_entry["gesture"]:
            answer_text += "  \nA gesture."
        if result_entry["awaiting"]:
            answer_text += "  \nAsked the user a question."
        lines += [
            answer_text,
            "",
        ]
        if result_entry.get("classified"):
            lines += [f"**Classified as:** {result_entry['classified']}", ""]
        then = result_entry.get("then")
        if then:
            lines += [f"**The user answers:** {then['message']}", ""]
            if result_entry["then_ran"]:
                lines += [
                    "**Must contain:**",
                    "",
                ] + [f"- [ ] {point}" for point in then.get(
                    "points",
                    [],
                )] + [""]
                then_answer_text = f"**Answer:** {result_entry['then_answer'] or '(none)'}"
                if result_entry["then_movements"]:
                    then_answer_text += f"  \nMovements: {result_entry['then_movements']}"
                if result_entry["then_awaiting"]:
                    then_answer_text += "  \nAsked the user a question again."
                lines += [
                    then_answer_text,
                    "",
                ]
            else:
                lines += [
                    "**The profile did not ask the user a question, so the answer was not sent** (the first answer is judged on its own).",
                    "",
                ]
        totals_text = f"{result_entry['calls']} calls, {result_entry['tokens']:,} tokens, {result_entry['seconds']} s"
        if result_entry["error"]:
            totals_text += f", ERROR: {result_entry['error']}"
        lines += [
            totals_text,
            "",
        ]
        if result_entry.get("steps"):
            lines += [
                "Steps: " + ", ".join(f"{step_entry['step']} {step_entry['seconds']} s" for step_entry in result_entry["steps"]),
                "",
            ]
    with open(path, "w", encoding="utf-8", newline="\n") as report_file:
        report_file.write("\n".join(lines))
    return path


def write_note(root: str, profile_name: str, date: str, pack_name: str = "") -> str:
    """`tested: <date>` in the profile file (its line endings are kept): in `packs/<pack>/profiles/` for a pack, in `resources/profiles/` for the old flat layout."""
    if pack_name:
        path = os.path.join(root, "packs", pack_name, "profiles", f"{profile_name}.json")
    else:
        path = os.path.join(root, "resources", "profiles", f"{profile_name}.json")
    with open(path, "rb") as profile_file:
        raw = profile_file.read().decode("utf-8")
    profile_document = json.loads(raw)
    profile_document["tested"] = date
    text = json.dumps(profile_document, indent=2, ensure_ascii=False) + "\n"
    if "\r\n" in raw:
        text = text.replace("\n", "\r\n")
    with open(path, "wb") as profile_file:
        profile_file.write(text.encode("utf-8"))
    return path


def confirm(assembly: AssemblyResult, profile_name: str, count: int) -> bool:
    report = ProfileTables(assembly).explain(profile_name)
    print(f"Profile {profile_name} (models {report['models']}): {count} messages on the REAL models. A full plan costs about "
          f"${report['visible']:.3f} by the estimate; these messages are small, a few cents in all.")
    if not sys.stdin.isatty():
        print("Not an interactive terminal: pass --yes to run without asking.")
        return False
    return input("Run it? [y/N] ").strip().lower() in ("y", "yes")


def main_packs(public_name: str, argv: List[str], root: str, platform: PlatformContainer, capabilities: CapabilitiesContainer) -> int:
    """The same run over packs (ADR-025): the profile is named `<pack>-<profile>`, each pack is assembled on its own and a profile that needs its inputs gets them from the
    `identification` of the pack `default`, as the client does."""
    mock = "--mock" in argv
    settings = platform.settings
    if mock:
        settings = FilesOnlySettings(platform.settings)
    packed = PackAssembler(
        platform.pack_source,
        known_names(),
        settings,
    ).assemble()
    if packed.problems:
        for key, message in sorted(packed.problems.items()):
            print(f"error: {key}: {message}")
        return 1
    located = packed.locate(public_name)
    if located is None:
        print(f"error: no profile {public_name!r}. Profiles: {', '.join(packed.public_profiles())}")
        return 1
    pack_name, local_name = located
    assembly = packed.assemblies[pack_name]
    messages_path = DEFAULT_MESSAGES
    if "--messages" in argv and argv.index("--messages") + 1 < len(argv):
        messages_path = argv[argv.index("--messages") + 1]
    messages = messages_for(
        local_name,
        messages_path,
    )
    if not messages:
        print(f"error: no message of the set applies to the profile {public_name!r}")
        return 1
    if not mock and "--yes" not in argv and not confirm(
        assembly,
        local_name,
        len(messages),
    ):
        print("Nothing was run.")
        return 2
    prices = PriceListLoader(platform.resources).load()
    runs_by_pack: Dict[str, ProfileRuns] = {}
    for name in sorted(packed.assemblies):
        pack_platform = dataclasses.replace(
            platform,
            resources=platform.pack_source.resources_of(name),
        )
        runs_by_pack[name] = ProfileRuns(
            pack_platform,
            capabilities,
            packed.assemblies[name],
            prices,
        )
    runs = runs_by_pack[pack_name]
    if pack_name != "default" and "default" in runs_by_pack:
        runs.identifier = runs_by_pack["default"]
    results = runs.run_all(local_name, messages)
    models = ProfileTables(assembly).explain(local_name)["models"]
    date = datetime.date.today().isoformat()
    if "--date" in argv and argv.index("--date") + 1 < len(argv):
        date = argv[argv.index("--date") + 1]
    label = ""
    if "--label" in argv and argv.index("--label") + 1 < len(argv):
        label = argv[argv.index("--label") + 1]
    path = write_report(
        root,
        public_name,
        date,
        results,
        models,
        mock,
        label,
    )
    print(f"answers saved: {path}")
    if any(result_entry["error"] for result_entry in results):
        print("some messages failed: the profile was NOT marked as tested")
        return 1
    if mock:
        print("a scripted run: the profile was NOT marked as tested")
        return 0
    print(f"profile marked as tested: {write_note(root, local_name, date, pack_name)}")
    return 0


def main(argv: List[str]) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    names = [argument for position, argument in enumerate(argv) if not argument.startswith("--") and (position == 0 or argv[position - 1] not in (
        "--root",
        "--messages",
        "--date",
        "--label",
    ))]
    if len(names) != 1:
        print(__doc__)
        return 2
    profile_name = names[0]

    def option(flag: str, default: Optional[str] = None) -> Optional[str]:
        if flag in argv and argv.index(flag) + 1 < len(argv):
            return argv[argv.index(flag) + 1]
        return default

    root = os.path.abspath(option("--root", PROJECT_ROOT))
    date = option(
        "--date",
        datetime.date.today().isoformat(),
    )
    mock = "--mock" in argv
    if not mock:
        ScriptPaths.load_env(root)           # the keys of the providers (never printed); a mock run needs none
    platform = PlatformContainer.real(root)
    capabilities = CapabilitiesContainer.real(platform.settings)
    capabilities = dataclasses.replace(
        capabilities,
        usage_reporter=None,
        **({"llm": MockLLM()} if mock else {}),
    )          # nothing is reported from a script
    if os.path.isdir(os.path.join(root, "packs")):
        return main_packs(
            profile_name,
            argv,
            root,
            platform,
            capabilities,
        )
    assembly = assemble_configuration(
        platform,
        known_names(),
    )
    problems = CheckAgent.problems(assembly)
    if problems:
        for file, message in problems:
            print(f"error: {file}: {message}")
        return 1
    if profile_name not in assembly.configuration.profiles:
        print(f"error: no profile {profile_name!r}. Profiles: {', '.join(sorted(assembly.configuration.profiles))}")
        return 1
    messages = messages_for(
        profile_name,
        option("--messages", DEFAULT_MESSAGES),
    )
    if not messages:
        print(f"error: no message of the set applies to the profile {profile_name!r}")
        return 1
    if not mock and "--yes" not in argv and not confirm(
        assembly,
        profile_name,
        len(messages),
    ):
        print("Nothing was run.")
        return 2

    results = ProfileRuns(platform, capabilities, assembly).run_all(profile_name, messages)
    models = ProfileTables(assembly).explain(profile_name)["models"]
    path = write_report(
        root,
        profile_name,
        date,
        results,
        models,
        mock,
        option("--label", "") or "",
    )
    print(f"answers saved: {path}")
    if any(result_entry["error"] for result_entry in results):
        print("some messages failed: the profile was NOT marked as tested")
        return 1
    if mock:
        print("a scripted run: the profile was NOT marked as tested")
        return 0
    print(f"profile marked as tested: {write_note(root, profile_name, date)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
