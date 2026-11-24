from engine.domain.base_objects._shared.errors.config_error import ConfigError
from engine.domain.base_objects.agent_configuration.value_objects.assembly_report import AssemblyReport


def raise_on_errors(report: AssemblyReport) -> None:
    """Strict mode (the tests, `scripts/check_agent.py`): the first problem of the report stops everything. At start the report is only logged and what has a
    problem is disabled. Raises ConfigError with the first message."""
    if report.has_problems:
        raise ConfigError(report.all_problems()[0])
