"""
Checks the whole agent: reads the profiles, flows, step declarations, model sets, MCP files and the catalog of fields, and assembles them (`application/assembly`). Strict: every
problem is printed, with its file, and the exit code is 1 if there is any. It reads files only: no model is called and no server is reached.

    python scripts/check_agent.py                 the repository (with a `packs/` folder: every pack, each assembled on its own, ADR-025; the variables a pack needs are NOT checked here)
    python scripts/check_agent.py --root <dir>    another folder with the same layout (profiles/, flows/, ...)
    python scripts/check_agent.py --explain <profile>   what the assembled profile is made of: the steps in order, the model of each and where it comes from, the tools,
                                                  the prompts, the hash and the cost of a full plan

Run it before a pull request that adds or changes a profile: the service itself only disables a wrong profile (and does not start without `default`).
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

ScriptPaths.install()

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import AssemblyResult  # noqa: E402
from engine.application.assembly.pack_assembler import PackAssembler  # noqa: E402
from engine.application.ports.outbound.settings_port import SettingsPort  # noqa: E402
from composition_root.containers.engine.configuration_container import assemble_configuration  # noqa: E402
from composition_root.containers.engine.platform_container import PlatformContainer  # noqa: E402
from composition_root.containers.session_runtime.known_names_container import known_names  # noqa: E402
from engine.infrastructure.outbound.mcp.reachable_servers import SUPPORTED_TRANSPORTS  # noqa: E402
from scripts.tables.profile_tables import ProfileTables  # noqa: E402


# Used by: `CheckAgent`, `load_pack_tables()`, `main_packs()`.
# Path: scripts/check_agent.py, scripts/model_tables.py, scripts/run_profile.py
# Used for: The real settings, but a variable no one set answers a placeholder: a script reads files only, and the service is the one that checks the variables
# a pack needs.
class FilesOnlySettings(SettingsPort):
    """The real settings, but a variable no one set answers a placeholder: a script reads files only, and the service is the one that checks the variables a pack needs."""

    inner: SettingsPort

    def __init__(self, inner: SettingsPort) -> None:
        self.inner = inner

    def get(self, name: str):
        setting_text = self.inner.get(name)
        if setting_text is None or not setting_text.strip():
            return "http://not-checked.invalid/mcp"
        return setting_text


# Used by: `main()`, `load_pack_tables()`, `load_tables()`.
# Path: scripts/check_agent.py, scripts/model_tables.py, scripts/run_profile.py
# Used for: the script that assembles every profile, flow, step and model set and prints each problem, or the detail of one profile.
class CheckAgent:
    root: str

    def __init__(self, root: str) -> None:
        self.root = root

    def assemble(self) -> AssemblyResult:
        return assemble_configuration(
            PlatformContainer.real(self.root),
            known_names(),
        )

    @staticmethod
    def problems(assembly: AssemblyResult):
        """(file, message) for every problem, in the order they were found."""
        found = []
        for key, messages in assembly.configuration.report.problems.items():
            for message in messages:
                found.append((key.value, message))
        return found + [(f"mcps/{name}", message) for name, message in assembly.mcp_errors.items()]

    @staticmethod
    def server_names(assembly: AssemblyResult):
        """The servers a profile may reach: the ones whose type the client can speak (not only the ones whose URL is set today, so the table does not depend on the environment)."""
        return [server.name.value for server in assembly.mcp_servers if server.transport.value in SUPPORTED_TRANSPORTS]

    def run_packs(self, argv, out=print) -> int:
        """Every pack assembled on its own, as the service does it (names stay local to the pack); the profiles are named `<pack>-<profile>`."""
        platform = PlatformContainer.real(self.root)
        packed = PackAssembler(
            platform.pack_source,
            known_names(),
            FilesOnlySettings(platform.settings),
        ).assemble()
        for key, message in sorted(packed.problems.items()):
            out(f"error: {key}: {message}")
        if packed.problems:
            out(f"\n{len(packed.problems)} problem(s); the service would not start")
            return 1
        if "--explain" in argv:
            at = argv.index("--explain") + 1
            public_name = argv[at] if at < len(argv) else ""
            located = packed.locate(public_name)
            if located is None:
                out(f"error: no profile {public_name!r}. Profiles: {', '.join(packed.public_profiles())}")
                return 1
            pack_name, local_name = located
            assembly = packed.assemblies[pack_name]
            tables = ProfileTables(
                assembly,
                self.server_names(assembly),
            )
            report = tables.explain(local_name)
            report["profile"] = public_name
            out(ProfileTables.text(report))
            return 0
        for pack_name in sorted(packed.assemblies):
            configuration = packed.assemblies[pack_name].configuration
            out(f"ok: pack {pack_name}: {len(configuration.profiles)} profile(s), {len(configuration.flows)} flow(s), {len(configuration.steps)} step declaration(s), "
                f"{len(configuration.model_sets)} model set(s), {len(packed.assemblies[pack_name].server_names)} MCP server(s)")
        out(f"ok: {len(packed.public_profiles())} profile(s) in {len(packed.assemblies)} pack(s): {', '.join(packed.public_profiles())}")
        return 0

    def run(self, argv, out=print) -> int:
        if os.path.isdir(os.path.join(self.root, "packs")):
            return self.run_packs(argv, out)
        assembly = self.assemble()
        found = self.problems(assembly)
        for file, message in found:
            out(f"error: {file}: {message}")
        configuration = assembly.configuration
        if found:
            out(f"\n{len(found)} problem(s) in {len({file for file, _ in found})} file(s); {len(configuration.profiles)} profile(s) are fine")
            return 1

        if "--explain" in argv:
            at = argv.index("--explain") + 1
            name = argv[at] if at < len(argv) else ""
            if name not in configuration.profiles:
                out(f"error: no profile {name!r}. Profiles: {', '.join(sorted(configuration.profiles))}")
                return 1
            tables = ProfileTables(
                assembly,
                self.server_names(assembly),
            )
            out(ProfileTables.text(tables.explain(name)))
            return 0

        out(f"ok: {len(configuration.profiles)} profile(s), {len(configuration.flows)} flow(s), {len(configuration.steps)} step declaration(s), "
            f"{len(configuration.model_sets)} model set(s), {len(assembly.server_names)} MCP server(s)")
        return 0


def main(argv) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__.strip())
        return 0
    if "--root" in argv:
        root = argv[argv.index("--root") + 1]
    else:
        root = ScriptPaths.root()
    return CheckAgent(root).run(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
