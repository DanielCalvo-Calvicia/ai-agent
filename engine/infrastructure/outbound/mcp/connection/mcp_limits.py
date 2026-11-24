import math

from engine.application.ports.outbound.settings_port import SettingsPort

# Seconds to wait for one MCP server to list its tools before giving up on it.
LIST_TIMEOUT_SECONDS = 10

# A listing that failed is not tried again for this long, so a server that is down costs one LIST_TIMEOUT_SECONDS wait per minute (a successful listing is
# kept for the life of the process).
FAILED_LISTING_TTL_SECONDS = 60

# Seconds one tool call may take (connect, initialize and the call). A slow query makes the server wait up to 20 s (dynamics_microservice MCP_JOB_WAIT)
# before it answers `running`, so this stays above that.
CALL_TIMEOUT_VARIABLE = "AI_AGENT_MCP_CALL_TIMEOUT_SECONDS"
DEFAULT_CALL_TIMEOUT_SECONDS = 30.0


# Used by: `MCPToolExecutor`; the tests also use it.
# Path: engine/infrastructure/outbound/mcp/execution/tool_executor.py
# Used for: How long the MCP client waits.
class McpLimits:
    """How long the MCP client waits. The time one message may wait for all its tools is the application's budget (`ToolActivityPort`), not a number here."""

    _settings: SettingsPort

    def __init__(self, settings: SettingsPort) -> None:
        self._settings = settings

    def call_timeout_seconds(self) -> float:
        """The limit of one tool call: the setting, or the default when it is not a positive number. Read each call."""
        raw = (self._settings.get(CALL_TIMEOUT_VARIABLE) or "").strip()
        if not raw:
            return DEFAULT_CALL_TIMEOUT_SECONDS
        try:
            seconds = float(raw)
            if seconds > 0 and math.isfinite(seconds):
                return seconds
        except ValueError:
            pass
        return DEFAULT_CALL_TIMEOUT_SECONDS
