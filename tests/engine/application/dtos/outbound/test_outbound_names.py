"""T-10.3: what an outbound adapter can get from `engine.application.dtos.outbound` (the surface that replaces `domain/` for it, D4)."""
import importlib

import pytest

SURFACE = {
    "config": {"ConfigError", "Loaded", "ConfigSnapshot", "DefinitionKind"},
    "llm": {
        "Request",
        "Message",
        "Role",
        "ToolDefinition",
        "GenericResponse",
        "ResponseMetadata",
        "SelectedModel",
        "TokensUsage",
    },
    "tools": {
        "McpServer",
        "ToolScope",
        "ToolCallRecord",
        "ToolOutcome",
        "ToolAnswer",
        "ToolDefinition",
    },
    "prices": {"PriceList"},
    "usage": {
        "RequestRecord",
        "CallDetails",
        "MessageEnd",
        "ToolCallRecord",
        "billed_output_tokens",
    },
}


@pytest.mark.parametrize(
    "module, names",
    list(SURFACE.items()),
)
def test_each_file_exports_exactly_its_names_and_they_are_the_domains_own_classes(module, names):
    mod = importlib.import_module(f"engine.application.dtos.outbound.{module}")
    assert set(mod.__all__) == names
    for name in names:
        assert getattr(
            mod,
            name,
        ).__module__.startswith((
            "domain.",
            "engine.domain.",
            "session_runtime.domain.",
        )), name
