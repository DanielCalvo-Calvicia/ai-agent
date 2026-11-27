from dataclasses import dataclass

from engine.infrastructure.inbound.session_runtime_link.routes.configuration_adapter import ConfigurationAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.model_call_adapter import ModelCallAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.platform_adapter import PlatformAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.tools_adapter import ToolsAdapter
from engine.infrastructure.inbound.session_runtime_link.routes.usage_adapter import UsageAdapter


# Used by: `session_runtime_link()`.
# Path: composition_root/containers/engine/session_runtime_link_container.py
# Used for: Declares the doors of the engine the session runtime calls (configuration, model call, tools, usage and platform) and holds each one; the doors
# themselves are in `routes/` and hold no logic (the same job as `rest_handler.go` of ...
@dataclass(frozen=True)
class SessionRuntimeLinkHandler:
    """Declares the doors of the engine the session runtime calls (configuration, model call, tools, usage and platform) and holds each one; the doors themselves are in `routes/`
    and hold no logic (the same job as `rest_handler.go` of `dynamics_microservice`)."""
    configuration: ConfigurationAdapter
    model_call: ModelCallAdapter
    tools: ToolsAdapter
    usage: UsageAdapter
    platform: PlatformAdapter
