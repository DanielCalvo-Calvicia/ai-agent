from shared_logging import get_logger

from engine.domain.base_objects.agent_configuration.value_objects.assembly_result import DEFAULT_PROFILE, AssemblyResult
from composition_root.startup.startup_errors import StartupError

logger = get_logger(__name__)


# Used by: `create_app()`; the tests also use it.
# Path: composition_root/containers/service_container.py
# Used for: What the assembly found, said at start: every file with a problem (with a count, never the text: `scripts/check_agent.py` shows the details), every
# profile that is disabled, and what was loaded.
class StartupReport:
    """What the assembly found, said at start: every file with a problem (with a count, never the text: `scripts/check_agent.py` shows the details), every profile that is
    disabled, and what was loaded. The service stops when `default` cannot run (Q13-2 C): a request with no profile gets it."""

    _assembly: AssemblyResult
    _version: int

    def __init__(self, assembly: AssemblyResult, version: int = 1) -> None:
        self._assembly = assembly
        self._version = version

    def log(self) -> None:
        configuration = self._assembly.configuration
        for key, messages in configuration.report.problems.items():
            logger.error(
                "Configuration problem, run scripts/check_agent.py for the details",
                file=key.value,
                problems=len(messages),
            )
        for name in configuration.disabled():
            logger.error("Profile disabled", profile=name)
        for name in self._assembly.mcp_errors:
            logger.error("MCP server file has a problem", file=name)
        logger.info(
            "Configuration loaded",
            version=self._version,
            profiles_ready=len(configuration.profiles),
            flows=len(configuration.flows),
            step_defs=len(configuration.steps),
            model_sets=len(configuration.model_sets),
            problems=len(configuration.all_problems()),
        )

    def require_default(self) -> None:
        """Raises `StartupError` when the `default` profile cannot run."""
        if not self._assembly.default_usable():
            raise StartupError(f"The service cannot start: the {DEFAULT_PROFILE!r} profile is not usable, and a request with no profile runs it. "
                               f"Run scripts/check_agent.py to see why.")
